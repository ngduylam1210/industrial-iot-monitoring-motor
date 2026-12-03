import {
  Bar,
  BarChart,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Zap } from "lucide-react";
import { useMotorStore } from "../store/motorStore";
import { formatNumber } from "../lib/utils";

export function CurrentThreshold() {
  const reading = useMotorStore((s) => s.reading);
  const thresholds = useMotorStore((s) => s.thresholds);
  const stale = useMotorStore((s) => s.stale);
  const current = stale ? null : (reading?.current ?? null);
  const values = [
    {
      name: "Đang đo",
      value: current ?? 0,
      color:
        current !== null && current >= thresholds.dangerCurrent
          ? "var(--danger)"
          : "var(--accent)",
    },
    {
      name: "Cảnh báo",
      value: thresholds.warningCurrent,
      color: "var(--warning)",
    },
    {
      name: "Giới hạn",
      value: thresholds.dangerCurrent,
      color: "var(--chart-power)",
    },
  ];
  return (
    <section
      className="current-threshold"
      aria-labelledby="current-threshold-title"
    >
      <div className="threshold-heading">
        <span id="current-threshold-title">
          <Zap size={13} />
          Dòng điện / ngưỡng
        </span>
        <strong>
          {current === null ? "—" : formatNumber(current, 0)} <small>mA</small>
        </strong>
      </div>
      <div
        className="bar-chart"
        role="img"
        aria-label={`Dòng đo ${current === null ? "chưa xác định" : Math.round(current)} mA; cảnh báo ${thresholds.warningCurrent} mA; giới hạn ${thresholds.dangerCurrent} mA`}
      >
        <ResponsiveContainer
          width="100%"
          height="100%"
          minWidth={0}
          initialDimension={{ width: 350, height: 104 }}
        >
          <BarChart
            data={values}
            layout="vertical"
            margin={{ left: -22, right: 12, top: 0, bottom: 0 }}
            barSize={7}
          >
            <XAxis
              type="number"
              hide
              domain={[
                0,
                Math.max(thresholds.dangerCurrent, current ?? 0) * 1.08,
              ]}
            />
            <YAxis
              type="category"
              dataKey="name"
              width={86}
              axisLine={false}
              tickLine={false}
              tick={{ fill: "var(--text-muted)", fontSize: 10 }}
            />
            <Tooltip
              cursor={{ fill: "var(--hover)" }}
              contentStyle={{
                background: "var(--tooltip-bg)",
                border: "1px solid var(--border)",
                borderRadius: 12,
                color: "var(--text)",
                fontSize: 11,
              }}
              formatter={(value) => [
                `${formatNumber(Number(value), 0)} mA`,
                "Dòng điện",
              ]}
            />
            <Bar
              dataKey="value"
              radius={[0, 5, 5, 0]}
              background={{ fill: "var(--hover)", radius: 5 }}
              isAnimationActive={false}
            >
              {values.map((row) => (
                <Cell key={row.name} fill={row.color} />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>
    </section>
  );
}
