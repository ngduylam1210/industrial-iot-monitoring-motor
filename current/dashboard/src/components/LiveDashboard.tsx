import { LiveMotorControl, WebLogin } from "./LiveMotorControl";
import { useEffect, useMemo, useRef, useState } from "react";
import {
  Activity,
  AlertTriangle,
  ArrowDownToLine,
  BatteryMedium,
  ChartNoAxesCombined,
  ChevronsLeft,
  ChevronsRight,
  CircleGauge,
  Cpu,
  Download,
  Gauge,
  LayoutDashboard,
  ListFilter,
  Moon,
  Radio,
  RotateCcw,
  Search,
  ShieldAlert,
  ShieldCheck,
  SlidersHorizontal,
  Sun,
  Waves,
  Wifi,
  WifiOff,
  Zap,
} from "lucide-react";
import {
  CartesianGrid,
  ComposedChart,
  Line,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { MotorDrawing } from "./MotorStatus";
import { Button } from "./ui/button";
import { Tip, TooltipProvider } from "./ui/tooltip";
import { csvCell, downloadFile, formatNumber } from "../lib/utils";
import { useMotorStore } from "../store/motorStore";

type Alarm = "NORMAL" | "ANOMALY" | "ML_OFF";

interface Sample {
  ms: number;
  mV: number;
  mA: number;
  mW: number;
  rpm: number;
  received_at: string;
  ml_enabled: boolean | null;
  alarm: Alarm | null;
}

interface LiveState {
  control_supported?: boolean;
  pwm?: number;
  output_pwm?: number;
  direction?: "cw" | "ccw";
  retry_state?: number;
  connection: "Connected" | "Reconnecting" | "Disconnected";
  port: string | null;
  detail: string;
  ml_enabled: boolean | null;
  motor_running: boolean | null;
  fault: number | null;
  latest: Sample | null;
  history: Sample[];
  quality: string;
  model: string;
  decision_function: number | null;
  threshold: number;
  consecutive: number;
  anomaly_seconds: number;
  confirmed: boolean;
  alarm: Alarm | null;
  model_error: string | null;
}

const faultLabels = ["", "Mất INA219", "Quá dòng", "Điện áp thấp", "Kẹt động cơ"];
const qualityLabels: Record<string, string> = {
  NO_DATA: "Chưa có mẫu. STM32 phát telemetry sau khi motor chạy ổn định.",
  STALE: "Đang chờ mẫu telemetry mới.",
  SENSOR_FAULT: "STM32 báo lỗi INA219. Mẫu này đã bị loại khỏi suy luận.",
  DEVICE_FAULT: "STM32 báo lỗi bảo vệ.",
  INVALID_VALUE: "Mẫu có giá trị không hợp lệ.",
  INVALID_FRAME: "Khung telemetry không hợp lệ.",
  INVALID_STATE: "Bản tin PB13 không hợp lệ. Đang chờ đồng bộ lại.",
  INCOMPLETE_DATA: "Khung telemetry bị thiếu.",
  PARSE_ERROR: "Không đọc được dữ liệu đo.",
  EMPTY_LINE: "Nhận được khung trống hoặc quá dài.",
};

const navItems = [
  { id: "dashboard", label: "Tổng quan", icon: LayoutDashboard },
  { id: "control", label: "Điều khiển & ML", icon: SlidersHorizontal },
  { id: "charts", label: "Biểu đồ", icon: ChartNoAxesCombined },
  { id: "logs", label: "Nhật ký", icon: ListFilter },
] as const;

const chartChannels = [
  { key: "voltage", label: "Điện áp", unit: "V", color: "var(--chart-voltage)", axis: "voltage" },
  { key: "current", label: "Dòng điện", unit: "mA", color: "var(--chart-current)", axis: "current" },
  { key: "power", label: "Công suất", unit: "W", color: "var(--chart-power)", axis: "power" },
  { key: "rpm", label: "Tốc độ quay", unit: "RPM", color: "var(--chart-rpm)", axis: "rpm" },
] as const;

function modeLabel(enabled: boolean | null | undefined) {
  return enabled == null ? "Chưa đồng bộ" : enabled ? "ML ON" : "ML OFF";
}

function decimal(value: number | undefined | null, digits = 0) {
  return value == null
    ? "—"
    : value.toLocaleString("vi-VN", {
        maximumFractionDigits: digits,
        minimumFractionDigits: digits,
      });
}

function LiveSparkline({ values, tone }: { values: number[]; tone: string }) {
  if (values.length < 2) return <span className="sparkline-empty" aria-hidden="true" />;
  const min = Math.min(...values);
  const max = Math.max(...values);
  const span = Math.max(max - min, 0.01);
  const points = values
    .map((v, i) => `${(i * 92) / (values.length - 1)},${26 - ((v - min) / span) * 19}`)
    .join(" ");
  return (
    <svg className={`sparkline tone-${tone}`} viewBox="0 0 94 32" aria-hidden="true">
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

export function LiveDashboard() {
  const [loginRequired, setLoginRequired] = useState(false);
  const [data, setData] = useState<LiveState | null>(null);
  const [resetResult, setResetResult] = useState<"idle" | "waiting" | "ok" | "error">("idle");
  const [windowSamples, setWindowSamples] = useState<300 | 600>(300);
  const [visible, setVisible] = useState({ voltage: true, current: true, power: true, rpm: false });
  const [query, setQuery] = useState("");
  const [alarmOnly, setAlarmOnly] = useState(false);
  const [activeNav, setActiveNav] = useState("dashboard");
  const requestGeneration = useRef(0);

  const theme = useMotorStore((s) => s.theme);
  const toggleTheme = useMotorStore((s) => s.toggleTheme);
  const collapsed = useMotorStore((s) => s.sidebarCollapsed);
  const toggleSidebar = useMotorStore((s) => s.toggleSidebar);

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
  }, [theme]);

  useEffect(() => {
    const request = new AbortController();
    let timer: ReturnType<typeof setTimeout>;
    async function poll() {
      const generation = requestGeneration.current;
      try {
        const response = await fetch("/api/motor/live", {
          signal: AbortSignal.any([request.signal, AbortSignal.timeout(2500)]),
        });
        if (response.status === 401) setLoginRequired(true);
        if (!response.ok) throw new Error("Agent unavailable");
        const snapshot: LiveState = await response.json();
        if (!request.signal.aborted && generation === requestGeneration.current) {
          setData(snapshot);
          setLoginRequired(false);
        }
      } catch {
        if (!request.signal.aborted && generation === requestGeneration.current) setData(null);
      } finally {
        if (!request.signal.aborted) timer = setTimeout(poll, 350);
      }
    }
    void poll();
    return () => {
      request.abort();
      clearTimeout(timer);
    };
  }, []);

  async function resetAlarm() {
    requestGeneration.current++;
    setResetResult("waiting");
    try {
      const response = await fetch("/api/motor/reset-alarm", {
        method: "POST",
        headers: { "X-Motor-Agent": "1" },
      });
      if (!response.ok) throw new Error("Reset failed");
      await response.json();
      setResetResult("ok");
    } catch {
      setResetResult("error");
    } finally {
      requestGeneration.current++;
    }
  }

  const connection = data?.connection ?? "Disconnected";
  const connected = connection === "Connected";
  const fault = faultLabels[data?.fault ?? 0];
  const sensorUnavailable =
    !connected ||
    !data?.latest ||
    data?.fault === 1 ||
    data?.quality === "SENSOR_FAULT" ||
    data?.quality === "NO_DATA";

  const history = data?.history ?? [];
  const chartData = useMemo(
    () =>
      history.slice(-windowSamples).map((s) => ({
        ms: s.ms,
        label: `${(s.ms / 1000).toFixed(1)}s`,
        voltage: s.mV / 1000,
        current: s.mA,
        power: s.mW / 1000,
        rpm: s.rpm,
      })),
    [history, windowSamples],
  );

  const filteredLogs = useMemo(() => {
    const rows = history.slice(-100).reverse();
    return rows.filter((row) => {
      if (alarmOnly && row.alarm !== "ANOMALY") return false;
      if (!query.trim()) return true;
      const text = `${row.ms} ${row.alarm ?? ""} ${modeLabel(row.ml_enabled)}`.toLowerCase();
      return text.includes(query.trim().toLowerCase());
    });
  }, [history, alarmOnly, query]);

  const statusNote =
    fault ||
    data?.model_error ||
    (data?.quality && data.quality !== "OK" ? qualityLabels[data.quality] ?? data.quality : "");

  const latest = data?.latest;
  const currentMa = sensorUnavailable ? null : (latest?.mA ?? null);
  const currentTone =
    currentMa == null ? "neutral" : currentMa >= 1300 ? "danger" : currentMa >= 900 ? "warning" : "neutral";

  const badgeClass = !connected
    ? "unknown"
    : fault
      ? "fault"
      : data?.motor_running
        ? "running"
        : "stopped";
  const badgeText = !connected
    ? connection === "Reconnecting"
      ? "ĐANG KẾT NỐI"
      : "CHƯA KẾT NỐI"
    : fault
      ? "LỖI"
      : data?.motor_running
        ? "ĐANG CHẠY"
        : "ĐÃ DỪNG";

  const currentPct = currentMa == null ? 0 : Math.min(100, Math.round((currentMa / 1300) * 100));
  const gaugeRadius = 65;
  const gaugeCirc = 2 * Math.PI * gaugeRadius;
  const gaugeArc = gaugeCirc * 0.75;

  const kpiCards = [
    {
      key: "voltage",
      label: "Điện áp",
      unit: "V",
      value: sensorUnavailable ? null : latest!.mV / 1000,
      digits: 2,
      Icon: BatteryMedium,
      tone: "neutral",
      spark: history.slice(-10).map((s) => s.mV / 1000),
      footer: latest ? `Raw · ${decimal(latest.mV)} mV` : "Chờ mẫu STM32",
    },
    {
      key: "current",
      label: "Dòng điện",
      unit: "mA",
      value: currentMa,
      digits: 0,
      Icon: Zap,
      tone: currentTone,
      spark: history.slice(-10).map((s) => s.mA),
      footer: "Giới hạn bảo vệ · 1.300 mA",
    },
    {
      key: "power",
      label: "Công suất",
      unit: "W",
      value: sensorUnavailable ? null : latest!.mW / 1000,
      digits: 2,
      Icon: Waves,
      tone: "neutral",
      spark: history.slice(-10).map((s) => s.mW / 1000),
      footer: latest ? `Raw · ${decimal(latest.mW)} mW` : "P = V × I",
    },
    {
      key: "rpm",
      label: "Tốc độ quay",
      unit: "RPM",
      value: sensorUnavailable ? null : latest!.rpm,
      digits: 0,
      Icon: Gauge,
      tone: "neutral",
      spark: history.slice(-10).map((s) => s.rpm),
      footer: latest ? `Tick · ${latest.ms} ms` : "Encoder AB · 1980 CPR",
    },
    {
      key: "ml",
      label: "Isolation Forest",
      unit: modeLabel(data?.ml_enabled),
      value: data?.decision_function ?? null,
      digits: 4,
      Icon: CircleGauge,
      tone: data?.alarm === "ANOMALY" ? "danger" : "neutral",
      spark: [],
      footer: `Ngưỡng · ${decimal(data?.threshold, 4)}`,
    },
  ];

  const exportCsv = () => {
    const rows = [
      "ms,mV,mA,mW,rpm,pb13,alarm,received_at",
      ...history.map((r) =>
        [r.ms, r.mV, r.mA, r.mW, r.rpm, modeLabel(r.ml_enabled), r.alarm ?? "", r.received_at]
          .map((v) => csvCell(String(v)))
          .join(","),
      ),
    ];
    downloadFile(rows.join("\r\n"), `motor-live-${Date.now()}.csv`);
  };

  if (loginRequired) return <WebLogin onLogin={() => setLoginRequired(false)} />;

  return (
    <TooltipProvider>
      <a className="skip-link" href="#main-content">
        Bỏ qua điều hướng, đến nội dung
      </a>
      <div className="page-atmosphere" aria-hidden="true" />
      <div className="app-shell">
        <header className="header">
          <a className="brand" href="#dashboard" aria-label="Motor INA219 — về tổng quan">
            <span className="brand-symbol">
              <Cpu size={24} strokeWidth={1.7} />
            </span>
            <span className="brand-word">
              motor<span className="brand-slash">/</span>
              <strong>INA219</strong>
              <small>TRẠM GIÁM SÁT THIẾT BỊ</small>
            </span>
          </a>
          <div className="header-device">
            <span className="tiny-dot" />
            THIẾT BỊ THỰC
            <span className="header-divider" />
            STM32F103 {data?.port ? `· ${data.port}` : ""}
          </div>
          <div className="header-actions">
            <span className={`connection-badge ${connected ? "is-connected" : ""}`} role="status">
              {connected ? <Wifi size={14} /> : <WifiOff size={14} />}
              <span>
                {connected ? `Đã kết nối · ${data?.port ?? "USB"}` : connection === "Reconnecting" ? "Đang kết nối lại" : "Chưa kết nối"}
              </span>
            </span>
            <span className={`connection-badge ${data?.ml_enabled ? "is-connected" : ""}`}>
              <Activity size={14} />
              <span>PB13 · {modeLabel(data?.ml_enabled)}</span>
            </span>
            <Button
              variant="outline"
              size="sm"
              onClick={() => {
                window.location.search = "?demo=1";
              }}
            >
              Mô phỏng
            </Button>
            <Tip label={`Chuyển sang giao diện ${theme === "dark" ? "sáng" : "tối"}.`}>
              <Button
                variant="ghost"
                size="icon"
                aria-label={`Chuyển sang giao diện ${theme === "dark" ? "sáng" : "tối"}`}
                onClick={toggleTheme}
              >
                {theme === "dark" ? <Sun size={18} /> : <Moon size={18} />}
              </Button>
            </Tip>
            <div className="avatar" aria-label="Người vận hành HP">
              HP
            </div>
          </div>
        </header>

        <div className="app-body">
          <aside className={`sidebar ${collapsed ? "collapsed" : "expanded"}`}>
            <div className="sidebar-top">
              <span className="sidebar-mark">
                <Activity size={21} />
              </span>
              {!collapsed && <span>Không gian làm việc</span>}
            </div>
            <nav aria-label="Điều hướng chính">
              {navItems.map(({ id, label, icon: Icon }) => (
                <Tip key={id} label={label}>
                  <button
                    className={`nav-item ${activeNav === id ? "selected" : ""}`}
                    aria-label={label}
                    onClick={() => {
                      setActiveNav(id);
                      document.getElementById(id)?.scrollIntoView({ behavior: "smooth", block: "start" });
                    }}
                  >
                    <Icon size={20} strokeWidth={1.6} />
                    {!collapsed && <span>{label}</span>}
                  </button>
                </Tip>
              ))}
            </nav>
            <div className="sidebar-bottom">
              <span className="sidebar-line" />
              <span className="vertical-label">PHÒNG THÍ NGHIỆM 01</span>
              <Tip label={collapsed ? "Mở rộng thanh điều hướng" : "Thu gọn thanh điều hướng"}>
                <Button variant="ghost" size="icon" aria-label="Chuyển đổi thanh điều hướng" onClick={toggleSidebar}>
                  {collapsed ? <ChevronsRight size={18} /> : <ChevronsLeft size={18} />}
                </Button>
              </Tip>
            </div>
          </aside>

          <main id="main-content">
            <section id="dashboard" className="page-intro">
              <div>
                <div className="breadcrumb">
                  <span>KHÔNG GIAN THIẾT BỊ</span>
                  <span>/</span>
                  <span>TRẠM 01 · {data?.port ?? "CHƯA CÓ CỔNG"}</span>
                </div>
                <h1>
                  Mọi chuyển động.
                  <br className="mobile-break" /> Một góc nhìn.
                </h1>
                <p>
                  {data?.detail ?? "Đang chờ motor agent trên PC"}
                  {data?.motor_running != null && (data.motor_running ? " · Motor đang chạy" : " · Motor đã dừng")}
                </p>
              </div>
              <div className="intro-right">
                <span className={`motor-badge ${badgeClass}`} role="status">
                  <span />
                  {badgeText}
                </span>
                <div className="device-tag">
                  <span />
                  GA25-370<span className="dot-separator">·</span>12 V DC
                </div>
              </div>
            </section>

            {(fault || data?.model_error || data?.alarm === "ANOMALY" || statusNote) && (
              <div
                className={`alert-banner ${fault || data?.model_error || data?.alarm === "ANOMALY" ? "danger" : "warning"}`}
                role={fault || data?.model_error || data?.alarm === "ANOMALY" ? "alert" : "status"}
              >
                {fault || data?.model_error || data?.alarm === "ANOMALY" ? <ShieldAlert size={20} /> : <AlertTriangle size={20} />}
                <div>
                  <strong>
                    {fault
                      ? `Cảnh báo thiết bị: ${fault}`
                      : data?.model_error
                        ? "Lỗi mô hình ML"
                        : data?.alarm === "ANOMALY"
                          ? data?.confirmed
                            ? "PHÁT HIỆN BẤT THƯỜNG (đã duy trì ≥ 2 giây)"
                            : "Phát hiện dấu hiệu bất thường (Isolation Forest)"
                          : "Trạng thái dữ liệu"}
                  </strong>
                  <span>{statusNote || `Số mẫu bất thường liên tục: ${data?.consecutive ?? 0} (${decimal(data?.anomaly_seconds, 2)} s)`}</span>
                </div>
                {data?.alarm === "ANOMALY" && <span className="alert-tag">ANOMALY</span>}
              </div>
            )}

            <div className="section-caption">
              <span>
                <Radio size={13} />
                TỔNG QUAN THỜI GIAN THỰC
              </span>
              <span>
                Dữ liệu thiết bị thực
                <span className="dot-separator">·</span>
                {new Date().toLocaleDateString("vi-VN", { day: "2-digit", month: "long", year: "numeric" })}
              </span>
            </div>

            <section className="kpi-grid" aria-label="Mẫu telemetry mới nhất">
              {kpiCards.map(({ key, label, unit, value, digits, Icon, tone, spark, footer }) => (
                <article className={`kpi-card tone-${tone}`} key={key} aria-label={label}>
                  <div className="kpi-top">
                    <span className="kpi-label">{label}</span>
                    <span className="kpi-icon">
                      <Icon size={16} />
                    </span>
                  </div>
                  <div className="kpi-value">
                    <strong>{value == null ? "—" : formatNumber(value, digits)}</strong>
                    <span>{unit}</span>
                  </div>
                  <div className="kpi-footer">
                    <span className="kpi-hint">{footer}</span>
                    <LiveSparkline values={spark} tone={tone} />
                  </div>
                </article>
              ))}
            </section>

            <div className="bento-grid">
              <section id="charts" className="panel telemetry-panel" aria-labelledby="chart-title">
                <div className="panel-heading">
                  <div>
                    <span className="eyebrow">DỮ LIỆU CẢM BIẾN</span>
                    <h2 id="chart-title">
                      Tín hiệu thời gian thực <span className={`live-dot ${connected && history.length > 0 ? "live" : ""}`} />
                    </h2>
                  </div>
                  <div className="chart-heading-actions">
                    <div className="segmented period-selector" aria-label="Cửa sổ mẫu">
                      {([300, 600] as const).map((count) => (
                        <button
                          key={count}
                          className={windowSamples === count ? "active" : ""}
                          onClick={() => setWindowSamples(count)}
                        >
                          {count / 10} giây
                        </button>
                      ))}
                    </div>
                    <Tip label="Xuất dữ liệu lịch sử ra CSV.">
                      <Button variant="ghost" size="icon" onClick={exportCsv} disabled={!history.length} aria-label="Xuất CSV">
                        <Download size={16} />
                      </Button>
                    </Tip>
                  </div>
                </div>
                <div className="chart-toolbar">
                  <div className="chart-legend">
                    {chartChannels.map(({ key, label, unit, color }) => (
                      <button
                        key={key}
                        type="button"
                        className={!visible[key] ? "legend-hidden" : ""}
                        aria-pressed={visible[key]}
                        onClick={() => setVisible((v) => ({ ...v, [key]: !v[key] }))}
                      >
                        <span style={{ background: color }} />
                        {label}
                        <small>{unit}</small>
                      </button>
                    ))}
                  </div>
                  <span className="sample-label">
                    <Radio size={12} />
                    100 ms / mẫu
                  </span>
                </div>
                <div className="chart-container" style={{ height: 290 }}>
                  {chartData.length < 2 ? (
                    <div className="chart-empty">
                      <ChartNoAxesCombined size={26} />
                      <p>Đang chờ mẫu telemetry từ STM32</p>
                    </div>
                  ) : (
                    <ResponsiveContainer width="100%" height="100%">
                      <ComposedChart data={chartData} margin={{ top: 10, right: 12, left: 0, bottom: 0 }}>
                        <CartesianGrid stroke="var(--grid-line)" vertical={false} />
                        <XAxis dataKey="label" minTickGap={40} tick={{ fill: "var(--text-muted)", fontSize: 11 }} />
                        <YAxis yAxisId="voltage" hide={!visible.voltage} domain={["auto", "auto"]} tick={{ fill: "var(--text-muted)", fontSize: 11 }} width={40} />
                        <YAxis yAxisId="current" orientation="right" hide={!visible.current} domain={["auto", "auto"]} tick={{ fill: "var(--text-muted)", fontSize: 11 }} width={48} />
                        <YAxis yAxisId="power" hide domain={["auto", "auto"]} />
                        <YAxis yAxisId="rpm" hide domain={["auto", "auto"]} />
                        <Tooltip
                          contentStyle={{
                            background: "var(--surface-elevated)",
                            border: "1px solid var(--border-subtle)",
                            borderRadius: "10px",
                            color: "var(--text-primary)",
                          }}
                        />
                        {chartChannels.map(
                          ({ key, label, unit, color, axis }) =>
                            visible[key] && (
                              <Line
                                key={key}
                                yAxisId={axis}
                                type="monotone"
                                dataKey={key}
                                name={`${label} (${unit})`}
                                stroke={color}
                                strokeWidth={2}
                                dot={false}
                                isAnimationActive={false}
                              />
                            ),
                        )}
                      </ComposedChart>
                    </ResponsiveContainer>
                  )}
                </div>
              </section>

              <LiveMotorControl data={data} />
              <section id="ml-control" className="panel control-panel" aria-labelledby="ml-panel-title">
                <div className="panel-heading">
                  <div>
                    <span className="eyebrow">PHÁT HIỆN BẤT THƯỜNG</span>
                    <h2 id="ml-panel-title">Isolation Forest & PB13</h2>
                  </div>
                  <span className={`motor-badge ${data?.alarm === "ANOMALY" ? "fault" : data?.ml_enabled ? "running" : "stopped"}`}>
                    <span />
                    {data?.alarm ?? "—"}
                  </span>
                </div>

                <div className="status-list" style={{ marginTop: 8 }}>
                  <div>
                    <span>Model đang chạy</span>
                    <strong>{data?.model ?? "—"}</strong>
                  </div>
                  <div>
                    <span>Nút PB13 (STM32)</span>
                    <strong>{modeLabel(data?.ml_enabled)}</strong>
                  </div>
                  <div>
                    <span>decision_function</span>
                    <strong>{decimal(data?.decision_function, 6)}</strong>
                  </div>
                  <div>
                    <span>Ngưỡng phân loại</span>
                    <strong>{decimal(data?.threshold, 6)}</strong>
                  </div>
                  <div>
                    <span>Mẫu bất thường liên tục</span>
                    <strong>{data?.consecutive ?? "—"}</strong>
                  </div>
                  <div>
                    <span>Thời gian bất thường</span>
                    <strong>{decimal(data?.anomaly_seconds, 2)} s</strong>
                  </div>
                </div>

                <div style={{ marginTop: 16, display: "flex", flexDirection: "column", gap: 10 }}>
                  <Button
                    variant="outline"
                    onClick={() => void resetAlarm()}
                    disabled={!connected || resetResult === "waiting"}
                  >
                    <RotateCcw size={15} />
                    <span>Reset cảnh báo PC</span>
                  </Button>
                  <p className="control-note" role="status" style={{ margin: 0, fontSize: 12, color: "var(--text-muted)" }}>
                    {data?.confirmed
                      ? "Cảnh báo đã duy trì đủ 2 giây."
                      : resetResult === "ok"
                        ? "Đã reset bộ đếm trên PC."
                        : resetResult === "error"
                          ? "Không thể reset. Kiểm tra motor agent."
                          : "PB13 trên STM32 bật/tắt ML; nút Reset chỉ xóa bộ đếm trên PC."}
                  </p>
                </div>
              </section>

              <section className="panel motor-panel" aria-labelledby="motor-status-title">
                <div className="panel-heading">
                  <div>
                    <span className="eyebrow">TRẠNG THÁI THIẾT BỊ</span>
                    <h2 id="motor-status-title">Động cơ GA25-370</h2>
                  </div>
                  <span className="panel-icon">
                    <Activity size={18} />
                  </span>
                </div>
                <MotorDrawing running={Boolean(connected && data?.motor_running)} reverse={data?.direction === "ccw"} />
                <div className="status-list">
                  <div>
                    <span>Kết nối USB CDC</span>
                    <strong>{connected ? `Sẵn sàng (${data?.port})` : connection}</strong>
                  </div>
                  <div>
                    <span>Chất lượng khung</span>
                    <strong>{data?.quality ?? "—"}</strong>
                  </div>
                  <div>
                    <span>Bảo vệ phần cứng</span>
                    <strong>{fault || "Bình thường"}</strong>
                  </div>
                </div>
              </section>

              <section className="panel pwm-panel" aria-labelledby="load-gauge-title">
                <div className="panel-heading">
                  <div>
                    <span className="eyebrow">GIÁM SÁT TẢI</span>
                    <h2 id="load-gauge-title">Mức dòng điện</h2>
                  </div>
                  <span className="panel-icon">
                    <CircleGauge size={18} />
                  </span>
                </div>
                <div className="pwm-content">
                  <div className="gauge" role="img" aria-label={`Dòng điện đạt ${currentPct}% ngưỡng giới hạn`}>
                    <svg viewBox="0 0 170 153" aria-hidden="true">
                      <circle
                        cx="85"
                        cy="82"
                        r={gaugeRadius}
                        className="gauge-track"
                        fill="none"
                        strokeWidth="14"
                        strokeDasharray={`${gaugeArc} ${gaugeCirc}`}
                        transform="rotate(135 85 82)"
                        strokeLinecap="round"
                      />
                      <circle
                        cx="85"
                        cy="82"
                        r={gaugeRadius}
                        className="gauge-fill"
                        fill="none"
                        strokeWidth="14"
                        strokeDasharray={`${(gaugeArc * currentPct) / 100} ${gaugeCirc}`}
                        transform="rotate(135 85 82)"
                        strokeLinecap="round"
                      />
                      <text x="85" y="83" className="gauge-value" textAnchor="middle">
                        {currentMa == null ? "—" : currentPct}
                        <tspan className="gauge-percent">%</tspan>
                      </text>
                      <text x="85" y="106" className="gauge-label" textAnchor="middle">
                        NGƯỠNG 1.3A
                      </text>
                      <text x="24" y="144" className="gauge-label">0</text>
                      <text x="128" y="144" className="gauge-label">1300</text>
                    </svg>
                  </div>
                  <div className="pwm-info">
                    <div className="pwm-frequency">
                      <Zap size={16} />
                      <strong>
                        {currentMa == null ? "—" : decimal(currentMa)} <small>mA</small>
                      </strong>
                      <span>Dòng INA219</span>
                    </div>
                    <div className="pwm-mini-stats">
                      <span>Công suất hiện tại</span>
                      <strong>
                        {sensorUnavailable ? "—" : formatNumber(latest!.mW / 1000, 2)} <small>W</small>
                      </strong>
                    </div>
                  </div>
                </div>
              </section>
            </div>

            <section id="logs" className="panel event-panel" aria-labelledby="event-title">
              <div className="panel-heading">
                <div>
                  <span className="eyebrow">LỊCH SỬ TELEMETRY</span>
                  <h2 id="event-title">
                    Log telemetry gần nhất <span className="count-badge">{history.length}</span>
                  </h2>
                </div>
                <div className="event-actions">
                  <label className="search-field">
                    <Search size={14} />
                    <input
                      aria-label="Tìm trong log telemetry"
                      placeholder="Tìm tick, cảnh báo…"
                      value={query}
                      onChange={(e) => setQuery(e.target.value)}
                    />
                  </label>
                  <Button
                    variant={alarmOnly ? "default" : "outline"}
                    size="sm"
                    onClick={() => setAlarmOnly((v) => !v)}
                  >
                    Chỉ bất thường
                  </Button>
                  <Button variant="outline" size="sm" onClick={exportCsv} disabled={!history.length}>
                    <ArrowDownToLine size={14} />
                    <span>Xuất CSV</span>
                  </Button>
                </div>
              </div>
              <div className="live-table-wrap" tabIndex={0} style={{ overflowX: "auto" }}>
                <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 13 }}>
                  <thead>
                    <tr style={{ textAlign: "left", borderBottom: "1px solid var(--border-subtle)", color: "var(--text-muted)" }}>
                      <th style={{ padding: "10px 8px" }}>Tick (ms)</th>
                      <th style={{ padding: "10px 8px" }}>Điện áp (V)</th>
                      <th style={{ padding: "10px 8px" }}>Dòng điện (mA)</th>
                      <th style={{ padding: "10px 8px" }}>Công suất (W)</th>
                      <th style={{ padding: "10px 8px" }}>Tốc độ (RPM)</th>
                      <th style={{ padding: "10px 8px" }}>PB13</th>
                      <th style={{ padding: "10px 8px" }}>Cảnh báo</th>
                    </tr>
                  </thead>
                  <tbody>
                    {filteredLogs.slice(0, 15).map((row) => (
                      <tr key={`${row.received_at}-${row.ms}`} style={{ borderBottom: "1px solid var(--border-subtle)" }}>
                        <td style={{ padding: "9px 8px", fontVariantNumeric: "tabular-nums" }}>{row.ms}</td>
                        <td style={{ padding: "9px 8px", fontVariantNumeric: "tabular-nums" }}>{decimal(row.mV / 1000, 2)}</td>
                        <td style={{ padding: "9px 8px", fontVariantNumeric: "tabular-nums" }}>{decimal(row.mA)}</td>
                        <td style={{ padding: "9px 8px", fontVariantNumeric: "tabular-nums" }}>{decimal(row.mW / 1000, 2)}</td>
                        <td style={{ padding: "9px 8px", fontVariantNumeric: "tabular-nums" }}>{decimal(row.rpm)}</td>
                        <td style={{ padding: "9px 8px" }}>{modeLabel(row.ml_enabled)}</td>
                        <td style={{ padding: "9px 8px" }}>
                          <span className={`motor-badge ${row.alarm === "ANOMALY" ? "fault" : row.alarm === "NORMAL" ? "running" : "stopped"}`}>
                            <span />
                            {row.alarm ?? "—"}
                          </span>
                        </td>
                      </tr>
                    ))}
                    {!filteredLogs.length && (
                      <tr>
                        <td colSpan={7} style={{ padding: 18, textAlign: "center", color: "var(--text-muted)" }}>
                          Chưa có bản ghi telemetry phù hợp
                        </td>
                      </tr>
                    )}
                  </tbody>
                </table>
              </div>
            </section>

            <footer className="page-footer">
              <span>
                <ShieldCheck size={14} />
                Giám sát thiết bị thực · Bảo vệ phần cứng do firmware STM32 đảm nhiệm
              </span>
              <span>
                Motor INA219 <strong>v1.0</strong>
              </span>
            </footer>
          </main>
        </div>
      </div>
    </TooltipProvider>
  );
}
