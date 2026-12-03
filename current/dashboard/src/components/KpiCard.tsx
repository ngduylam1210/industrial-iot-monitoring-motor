import {
  ArrowDownRight,
  ArrowUpRight,
  Gauge,
  Minus,
  Thermometer,
  Waves,
  Zap,
  BatteryMedium,
  CircleGauge,
  type LucideIcon,
} from "lucide-react";
import { motorTransport, useMotorStore } from "../store/motorStore";
import { formatNumber } from "../lib/utils";
import type { SensorReading } from "../types/motor";
import { Tip } from "./ui/tooltip";

type Metric = "voltage" | "current" | "power" | "temperature" | "rpm" | "duty";
const metrics: {
  key: Metric;
  label: string;
  unit: string;
  digits: number;
  icon: LucideIcon;
  hint: string;
}[] = [
  {
    key: "voltage",
    label: "Điện áp",
    unit: "V",
    digits: 2,
    icon: BatteryMedium,
    hint: "Điện áp bus DC đo bởi INA219.",
  },
  {
    key: "current",
    label: "Dòng điện",
    unit: "mA",
    digits: 0,
    icon: Zap,
    hint: "Dòng điện qua shunt INA219, đơn vị miliampe.",
  },
  {
    key: "power",
    label: "Công suất",
    unit: "W",
    digits: 2,
    icon: Waves,
    hint: "Công suất điện: P = V × I. Giao diện sử dụng đơn vị watt.",
  },
  {
    key: "temperature",
    label: "Nhiệt độ",
    unit: "°C",
    digits: 1,
    icon: Thermometer,
    hint: "Nhiệt độ chỉ được mô phỏng. Phần cứng V1 chưa có cảm biến nhiệt độ.",
  },
  {
    key: "rpm",
    label: "Tốc độ quay",
    unit: "RPM",
    digits: 0,
    icon: Gauge,
    hint: "Tốc độ từ encoder AB. Giá trị âm biểu thị chiều quay nghịch.",
  },
  {
    key: "duty",
    label: "Chu kỳ PWM",
    unit: "%",
    digits: 0,
    icon: CircleGauge,
    hint: "Chu kỳ nhiệm vụ PWM đầu ra hiện tại; bằng 0 khi dừng.",
  },
];

function Sparkline({
  samples,
  metric,
  tone,
}: {
  samples: SensorReading[];
  metric: Metric;
  tone: string;
}) {
  const values = samples
    .slice(-10)
    .map((s) => s[metric])
    .filter((v): v is number => v !== null);
  if (values.length < 2)
    return <span className="sparkline-empty" aria-hidden="true" />;
  const min = Math.min(...values),
    max = Math.max(...values),
    span = Math.max(max - min, 0.01);
  const points = values
    .map(
      (value, i) =>
        `${(i * 92) / (values.length - 1)},${26 - ((value - min) / span) * 19}`,
    )
    .join(" ");
  return (
    <svg
      className={`sparkline tone-${tone}`}
      viewBox="0 0 94 32"
      aria-hidden="true"
    >
      <polyline
        points={points}
        fill="none"
        stroke="currentColor"
        strokeWidth="1.5"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}

export function KpiCard({ metric }: { metric: (typeof metrics)[number] }) {
  const reading = useMotorStore((s) => s.reading);
  const history = useMotorStore((s) => s.history);
  const stale = useMotorStore((s) => s.stale);
  const connection = useMotorStore((s) => s.connection);
  const thresholds = useMotorStore((s) => s.thresholds);
  const loading = !reading && connection === "connecting";
  const value = reading?.[metric.key] ?? null;
  const unavailable = stale || connection !== "connected" || value === null;
  const previous = history.at(-2)?.[metric.key] ?? null;
  const delta = value !== null && previous !== null ? value - previous : 0;
  let tone = "normal";
  if (!unavailable && value !== null) {
    if (metric.key === "current")
      tone =
        value >= thresholds.dangerCurrent
          ? "danger"
          : value >= thresholds.warningCurrent
            ? "warning"
            : "normal";
    if (metric.key === "temperature")
      tone =
        value >= thresholds.dangerTemperature
          ? "danger"
          : value >= thresholds.warningTemperature
            ? "warning"
            : "normal";
    if (metric.key === "voltage")
      tone = value < 8.5 ? "danger" : value < 9.2 ? "warning" : "normal";
  }
  const Icon = metric.icon;
  const DeltaIcon =
    Math.abs(delta) < 0.05 ? Minus : delta > 0 ? ArrowUpRight : ArrowDownRight;
  return (
    <article className={`kpi-card tone-${tone}`} aria-label={metric.label}>
      <div className="kpi-heading">
        <Tip label={metric.hint}>
          <span className="kpi-label" tabIndex={0}>
            <Icon size={16} strokeWidth={1.6} />
            {metric.label}
          </span>
        </Tip>
        <span className="kpi-corner">↗</span>
      </div>
      {loading ? (
        <div className="skeleton kpi-skeleton" />
      ) : (
        <div className={`kpi-value ${unavailable ? "unavailable" : ""}`}>
          <strong>
            {unavailable ? "—" : formatNumber(value!, metric.digits)}
          </strong>
          <span>{metric.unit}</span>
        </div>
      )}
      <div className="kpi-bottom">
        <span className="kpi-trend">
          {unavailable ? (
            <>
              <Minus size={12} />
              {loading ? "Đang nhận mẫu" : "Chưa có dữ liệu"}
            </>
          ) : (
            <>
              <DeltaIcon size={13} />
              {Math.abs(delta) < 0.05
                ? "Ổn định"
                : `${delta > 0 ? "+" : ""}${formatNumber(delta, metric.digits)} ${metric.unit}`}
            </>
          )}
        </span>
        {unavailable ? (
          <span className="sparkline-empty" />
        ) : (
          <Sparkline samples={history} metric={metric.key} tone={tone} />
        )}
      </div>
      {metric.key === "temperature" && (
        <span className="kpi-simulation">
          {motorTransport.simulated
            ? "Mô phỏng"
            : reading?.temperature == null
              ? "Chưa có cảm biến"
              : "Từ thiết bị"}
        </span>
      )}
    </article>
  );
}

export function KpiCards() {
  return (
    <section className="kpi-grid" aria-label="Sáu chỉ số giám sát">
      {metrics.map((metric) => (
        <KpiCard key={metric.key} metric={metric} />
      ))}
    </section>
  );
}
