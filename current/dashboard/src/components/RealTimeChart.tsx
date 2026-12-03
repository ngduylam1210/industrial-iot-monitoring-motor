import { useMemo, useState } from "react";
import {
  Area,
  CartesianGrid,
  ComposedChart,
  Line,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Activity, ChartNoAxesCombined, Download, Radio } from "lucide-react";
import { motorTransport, useMotorStore } from "../store/motorStore";
import { useClock } from "../hooks/useMotorData";
import { csvCell, downloadFile, formatNumber, formatTime } from "../lib/utils";
import { Button } from "./ui/button";
import { Tip } from "./ui/tooltip";

const channels = [
  {
    key: "voltage",
    label: "Điện áp",
    unit: "V",
    color: "var(--chart-voltage)",
    axis: "voltage",
  },
  {
    key: "current",
    label: "Dòng điện",
    unit: "mA",
    color: "var(--chart-current)",
    axis: "current",
  },
  {
    key: "power",
    label: "Công suất",
    unit: "W",
    color: "var(--chart-power)",
    axis: "power",
  },
] as const;

export function RealTimeChart() {
  const history = useMotorStore((s) => s.history);
  const connection = useMotorStore((s) => s.connection);
  const stale = useMotorStore((s) => s.stale);
  const log = useMotorStore((s) => s.log);
  const now = useClock();
  const [windowSeconds, setWindowSeconds] = useState(30);
  const [visible, setVisible] = useState({
    voltage: true,
    current: true,
    power: true,
  });
  const chartData = useMemo(
    () => history.filter((r) => r.timestamp >= now - windowSeconds * 1000),
    [history, now, windowSeconds],
  );
  const live = connection === "connected" && !stale;
  const exportReadings = () => {
    const rows = [
      "timestamp_ms,sequence,voltage_V,current_mA,power_W,temperature_C,rpm,pwm_percent,simulated",
      ...history.map((r) =>
        [
          r.timestamp,
          r.sequence,
          r.voltage ?? "",
          r.current ?? "",
          r.power ?? "",
          r.temperature ?? "",
          r.rpm ?? "",
          r.duty,
          r.simulated,
        ]
          .map((v) => csvCell(String(v)))
          .join(","),
      ),
    ];
    downloadFile(rows.join("\r\n"), `motor-du-lieu-${Date.now()}.csv`);
    log("Xuất dữ liệu cửa sổ 60 giây thành CSV.", "info", "control");
  };
  return (
    <section
      id="charts"
      className="panel telemetry-panel"
      aria-labelledby="chart-title"
    >
      <div className="panel-heading">
        <div>
          <span className="eyebrow">DỮ LIỆU CẢM BIẾN</span>
          <h2 id="chart-title">
            Tín hiệu thời gian thực{" "}
            <span className={`live-dot ${live ? "live" : ""}`} />
          </h2>
        </div>
        <div className="chart-heading-actions">
          <div
            className="segmented period-selector"
            aria-label="Cửa sổ biểu đồ"
          >
            {[30, 60].map((seconds) => (
              <button
                key={seconds}
                className={windowSeconds === seconds ? "active" : ""}
                aria-pressed={windowSeconds === seconds}
                onClick={() => {
                  setWindowSeconds(seconds);
                  log(
                    `Đổi cửa sổ biểu đồ sang ${seconds} giây.`,
                    "info",
                    "control",
                  );
                }}
              >
                {seconds} giây
              </button>
            ))}
          </div>
          <Tip label="Xuất dữ liệu 60 giây gần nhất ra CSV.">
            <Button
              variant="ghost"
              size="icon"
              aria-label="Xuất dữ liệu cảm biến"
              disabled={!history.length}
              onClick={exportReadings}
            >
              <Download size={17} />
            </Button>
          </Tip>
        </div>
      </div>
      <div className="chart-toolbar">
        <div className="chart-legend">
          {channels.map((channel) => (
            <button
              key={channel.key}
              className={!visible[channel.key] ? "legend-hidden" : ""}
              aria-pressed={visible[channel.key]}
              onClick={() => {
                setVisible((v) => ({ ...v, [channel.key]: !v[channel.key] }));
                log(
                  `Bật / tắt đường ${channel.label.toLowerCase()}.`,
                  "info",
                  "control",
                );
              }}
            >
              <span style={{ background: channel.color }} />
              {channel.label}
              <small>{channel.unit}</small>
            </button>
          ))}
        </div>
        <span className="sample-label">
          <Radio size={12} />
          {motorTransport.simulated ? "300 ms / mẫu" : "Theo nhịp thiết bị"}
        </span>
      </div>
      <div
        className="chart-container"
        role="img"
        aria-label={`Biểu đồ điện áp, dòng điện và công suất trong ${windowSeconds} giây gần nhất; các kênh dùng thang đo độc lập.`}
      >
        {!history.length && connection === "connecting" ? (
          <div className="chart-skeleton skeleton" />
        ) : !history.length ? (
          <div className="chart-empty">
            <ChartNoAxesCombined size={35} strokeWidth={1} />
            <p>Kết nối thiết bị để nhận dữ liệu</p>
          </div>
        ) : (
          <ResponsiveContainer
            width="100%"
            height="100%"
            minWidth={0}
            initialDimension={{ width: 650, height: 235 }}
          >
            <ComposedChart
              data={chartData}
              margin={{ top: 12, right: 10, left: -22, bottom: 0 }}
              accessibilityLayer
            >
              <defs>
                <linearGradient id="voltage-fill" x1="0" y1="0" x2="0" y2="1">
                  <stop
                    offset="0%"
                    stopColor="var(--chart-voltage)"
                    stopOpacity={0.15}
                  />
                  <stop
                    offset="100%"
                    stopColor="var(--chart-voltage)"
                    stopOpacity={0}
                  />
                </linearGradient>
              </defs>
              <CartesianGrid
                stroke="var(--grid-line)"
                vertical={false}
                strokeDasharray="3 6"
              />
              <XAxis
                type="number"
                dataKey="timestamp"
                domain={[now - windowSeconds * 1000, now + 300]}
                allowDataOverflow
                tickFormatter={(value) => formatTime(Number(value))}
                tick={{ fill: "var(--text-muted)", fontSize: 10 }}
                axisLine={false}
                tickLine={false}
                minTickGap={55}
                tickCount={5}
                dy={10}
              />
              <YAxis
                yAxisId="voltage"
                domain={[0, 14]}
                tick={{ fill: "var(--text-muted)", fontSize: 10 }}
                tickCount={5}
                axisLine={false}
                tickLine={false}
              />
              <YAxis yAxisId="current" hide domain={[0, 1600]} />
              <YAxis yAxisId="power" hide domain={[0, 20]} />
              <Tooltip
                contentStyle={{
                  background: "var(--tooltip-bg)",
                  border: "1px solid var(--border)",
                  borderRadius: 14,
                  color: "var(--text)",
                  fontSize: 12,
                }}
                labelFormatter={(value) => formatTime(Number(value))}
                formatter={(value, name) => {
                  const channel = channels.find((c) => c.label === name);
                  return [
                    `${formatNumber(Number(value), channel?.key === "current" ? 0 : 2)} ${channel?.unit ?? ""}`,
                    name,
                  ];
                }}
              />
              {visible.voltage && (
                <Area
                  yAxisId="voltage"
                  type="monotone"
                  dataKey="voltage"
                  name="Điện áp"
                  stroke="var(--chart-voltage)"
                  strokeWidth={2}
                  fill="url(#voltage-fill)"
                  dot={false}
                  isAnimationActive={false}
                  connectNulls={false}
                />
              )}
              {visible.current && (
                <Line
                  yAxisId="current"
                  type="monotone"
                  dataKey="current"
                  name="Dòng điện"
                  stroke="var(--chart-current)"
                  strokeWidth={2}
                  dot={false}
                  isAnimationActive={false}
                  strokeDasharray="5 3"
                  connectNulls={false}
                />
              )}
              {visible.power && (
                <Line
                  yAxisId="power"
                  type="monotone"
                  dataKey="power"
                  name="Công suất"
                  stroke="var(--chart-power)"
                  strokeWidth={1.6}
                  dot={false}
                  isAnimationActive={false}
                  connectNulls={false}
                />
              )}
            </ComposedChart>
          </ResponsiveContainer>
        )}
      </div>
      <div className="chart-footer">
        <span>
          <Activity size={13} />
          {live ? "Đang nhận dữ liệu" : "Luồng dữ liệu tạm ngưng"}
        </span>
        <span>
          {chartData.length} mẫu<span className="dot-separator">·</span>Thang đo
          độc lập: V / mA / W
        </span>
      </div>
    </section>
  );
}
