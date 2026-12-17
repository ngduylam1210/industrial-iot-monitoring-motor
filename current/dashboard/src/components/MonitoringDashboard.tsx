import { useMemo, useState } from "react";
import { Activity, ArrowDownToLine, BatteryMedium, ChartNoAxesCombined, CheckCircle2, CircleGauge, Cpu, Gauge, Radio, RotateCcw, ShieldCheck, Unplug, Zap } from "lucide-react";
import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { useLiveMonitor } from "../hooks/useLiveMonitor";
import { csvCell, downloadFile } from "../lib/utils";
import { LiveMotorControl, WebLogin } from "./LiveMotorControl";
import { MotorAnimation } from "./MotorAnimation";
import { MonitorNavigation } from "./MonitorNavigation";
import "../monitor.css";
import { useAuth } from "../auth/Auth";
import { AccountMenu } from "../auth/AccountMenu";
import { ThemeToggle, useTheme } from "./ThemeToggle";

const faultLabels = ["Không có lỗi", "Mất cảm biến INA219", "Quá dòng", "Điện áp thấp", "Kẹt động cơ"];
const retryLabels = ["Không thử lại", "Chờ thử lại", "Đang thử lại", "Đã khóa bảo vệ"];
const channels = [
  { key: "mV", label: "Điện áp", unit: "V", divisor: 1000, digits: 2, color: "var(--signal-voltage)", icon: BatteryMedium },
  { key: "mA", label: "Dòng điện", unit: "mA", divisor: 1, digits: 0, color: "var(--signal-current)", icon: Zap },
  { key: "mW", label: "Công suất", unit: "W", divisor: 1000, digits: 2, color: "var(--signal-power)", icon: Activity },
  { key: "rpm", label: "Tốc độ quay", unit: "RPM", divisor: 1, digits: 0, color: "var(--signal-rpm)", icon: Gauge },
] as const;
const num = (value: number | null | undefined, digits = 0) => value == null || !Number.isFinite(value) ? "—" : value.toLocaleString("vi-VN", { maximumFractionDigits: digits, minimumFractionDigits: digits });
const csv = (rows: unknown[][], filename: string) => downloadFile(rows.map((row) => row.map((cell) => typeof cell === "number" && Number.isFinite(cell) ? String(cell) : csvCell(String(cell ?? ""))).join(",")).join("\r\n"), filename);

export function MonitoringDashboard() {
  const { theme } = useTheme();
  const { can } = useAuth();
  const { data, error, events, addEvent, loginRequired, onLogin, lastSampleAt } = useLiveMonitor();
  const [period, setPeriod] = useState(30);
  const [tab, setTab] = useState("events");
  const [filter, setFilter] = useState("");
  const [resetting, setResetting] = useState(false);
  const connected = data?.connection === "Connected";
  const latest = connected && data?.quality === "OK" && data.fault !== 1 ? data.latest : null;
  const history = data?.history ?? [];
  const chartRows = useMemo(() => {
    const end = history.at(-1);
    if (!end) return [];
    return history.filter((row) => row.session === end.session &&
      ((end.ms - row.ms) >>> 0) <= period * 1000).map((row) => ({
        ...row, seconds: -(((end.ms - row.ms) >>> 0) / 1000),
      }));
  }, [history, period]);
  const stateText = !connected || data?.motor_running == null ? "Chưa xác định" : data?.fault ? "Lỗi bảo vệ" : data.motor_running ? "Đang chạy" : "Đã dừng";
  const ml = !connected || data?.ml_enabled == null ? "Chưa đồng bộ" : data.ml_enabled ? "ML ON" : "ML OFF";
  const healthy = connected && data?.fault === 0;
  const alert = error || (data?.fault ? faultLabels[data.fault] ?? `Lỗi ${data.fault}` : "") || data?.model_error ||
    (data?.alarm === "ANOMALY" ? data.confirmed ? "Bất thường liên tục ≥ 2 giây — PC yêu cầu bảo vệ STM32." : "Đang ghi nhận dấu hiệu bất thường từ mô hình." : "");
  const rows = history.slice().reverse().filter((row) => `${row.ms} ${row.rpm} ${row.alarm ?? ""}`.toLowerCase().includes(filter.toLowerCase()));
  const filteredEvents = events.filter((event) => event.message.toLowerCase().includes(filter.toLowerCase()));

  async function resetPC() {
    if (!can("reset_pc")) return;
    setResetting(true);
    try {
      const response = await fetch("/api/motor/reset-alarm", { method: "POST", headers: { "X-Motor-Agent": "1" }, signal: AbortSignal.timeout(2500) });
      if (!response.ok) throw new Error("Không reset được bộ đếm PC.");
      addEvent("Đã reset bộ đếm trên PC. Lỗi bảo vệ STM32 giữ nguyên; không phát lệnh chạy.");
    } catch { addEvent("Reset PC chưa được xác nhận. Kiểm tra kết nối agent.", true); }
    finally { setResetting(false); }
  }
  const exportTelemetry = () => csv([
    ["received_at", "session", "ms", "mV", "mA", "mW", "rpm", "ml_enabled", "alarm"],
    ...history.map((r) => [r.received_at, r.session, r.ms, r.mV, r.mA, r.mW, r.rpm, r.ml_enabled, r.alarm]),
  ], `motor-telemetry-${Date.now()}.csv`);

  return <div className="monitor" data-monitor-theme={theme}>
    {loginRequired ? <WebLogin onLogin={onLogin} /> : <>
    <a className="skip-link" href="#monitor-main">Đến nội dung chính</a>
    <header className="monitor-header">
      <a className="monitor-brand" href="#overview"><span><Cpu size={23} /></span><b>IoT Monitoring</b></a>
      <div className="monitor-header-right"><span className={`monitor-chip ${connected ? "good" : ""}`} role="status"><span className="monitor-dot" />{connected ? `USB · ${data?.port ?? "đã kết nối"}` : "USB chưa kết nối"}</span>
      <ThemeToggle /><AccountMenu /></div>
    </header>
    <div className="monitor-layout">
      <MonitorNavigation />
      <main id="monitor-main">
        <section id="overview" className="monitor-overview-compact" aria-label="Trạng thái kết nối thiết bị">
          <p role="status">{error ? "Agent Offline / mất kết nối PC" : connected ? data?.quality === "STALE" ? "Stale / mẫu đã cũ" : "Connected / agent trực tuyến" : "Disconnected / USB chưa kết nối"} · Mẫu cuối: {lastSampleAt ?? "chưa nhận"}</p><div className="monitor-intro-status"><span className={`monitor-chip ${healthy ? "good" : ""}`}>{connected ? <Radio size={14} /> : <Unplug size={14} />}{stateText}</span><small>{data?.detail ?? "Đang chờ motor agent trên PC"}{data?.port ? ` · ${data.port}` : ""}</small></div>
        </section>
        {alert && <div className="monitor-alert" role="alert"><ShieldCheck size={20} /><div><strong>Cần chú ý</strong><p>{alert}</p></div></div>}
        <div className="monitor-section-title"><h2>Sức khỏe thiết bị</h2><span><span className="monitor-dot" />{latest ? "Dữ liệu mới từ STM32" : "Chờ dữ liệu hợp lệ"} · 100 ms / mẫu</span></div>
        <section className="monitor-kpis" aria-label="Mẫu telemetry mới nhất">{channels.map(({ key, label, unit, divisor, digits, icon: Icon, color }) => <article key={key} aria-label={label}>
          <div className="monitor-kpi-top"><span>{label}</span><Icon size={18} style={{ color }} /></div>
          <div className="monitor-value"><strong>{num(latest?.[key] == null ? null : latest[key] / divisor, digits)}</strong><span>{unit}</span></div>
          <small>{key === "rpm" ? "Encoder AB · tốc độ có dấu" : "INA219 · phép đo thiết bị"}</small>
          
        </article>)}</section>
        <div className="monitor-workspace">
          <section className="monitor-device" aria-labelledby="device-title"><div className="monitor-device-label"><span className="monitor-eyebrow">THIẾT BỊ ĐANG THEO DÕI</span><span>01</span></div><div className="monitor-motor"><MotorAnimation running={connected && data?.control_supported === true ? data.motor_running : null} reverse={data?.direction === "ccw"} /></div><div><span className="monitor-eyebrow">ĐỘNG CƠ DC CÓ ENCODER</span><h2 id="device-title">GA25-370</h2><p>STM32F103C8T6 · DRV8871 · 12 V</p></div>
            <dl><div><dt>Trạng thái</dt><dd>{stateText}</dd></div><div><dt>Bảo vệ</dt><dd>{!connected || data?.fault == null ? "Chưa đồng bộ" : data.fault ? faultLabels[data.fault] : "Không báo lỗi"}</dd></div><div><dt>Thử lại</dt><dd>{connected && data?.retry_state != null ? retryLabels[data.retry_state] : "—"}</dd></div></dl>
            <p className="monitor-footnote">Trạng thái từ firmware; ACK xác nhận nhận lệnh. RPM xác nhận chuyển động.</p>
          </section>
          <LiveMotorControl data={data} onEvent={addEvent} />
        </div>
        <section id="trends" className="monitor-card" aria-labelledby="trends-title"><div className="monitor-section-title"><div><span className="monitor-eyebrow">THEO DÕI BIẾN THIÊN</span><h2 id="trends-title">Tín hiệu thời gian thực</h2></div><div className="monitor-segments" role="group" aria-label="Khoảng thời gian">{[30, 60].map((seconds) => <button key={seconds} aria-pressed={period === seconds} onClick={() => setPeriod(seconds)}>{seconds} giây</button>)}</div></div>
          <div className="monitor-charts">{channels.map(({ key, label, color, unit, divisor, digits }) => <div className="monitor-chart" key={key}><div><h3><i style={{ background: color }} />{label}</h3><span>{unit}</span></div>{chartRows.length < 2 ? <div className="monitor-chart-empty"><ChartNoAxesCombined size={24} /><p>Chờ mẫu telemetry</p></div> : <ResponsiveContainer width="100%" height={160} minWidth={0}><LineChart data={chartRows.map((r) => ({ seconds: r.seconds, value: r[key] / divisor }))} margin={{ top: 12, right: 10, left: -18, bottom: 0 }}>
            <CartesianGrid vertical={false} stroke="var(--border)" /><XAxis dataKey="seconds" type="number" domain={[-period, 0]} tickFormatter={(v) => `${v}s`} tick={{ fill: "var(--text-muted)", fontSize: 10 }} axisLine={false} tickLine={false} minTickGap={28} /><YAxis width={58} domain={["auto", "auto"]} tick={{ fill: "var(--text-muted)", fontSize: 10 }} axisLine={false} tickLine={false} tickFormatter={(v) => num(v, digits)} /><Tooltip contentStyle={{ background: "var(--panel)", border: "1px solid var(--border)", borderRadius: 12, color: "var(--text)" }} labelFormatter={(v) => `${v} giây so với mẫu cuối`} formatter={(v) => [num(Number(v), digits) + ` ${unit}`, label]} /><Line dataKey="value" stroke={color} strokeWidth={2} dot={false} isAnimationActive={false} connectNulls={false} />
          </LineChart></ResponsiveContainer>}</div>)}</div><p className="monitor-footnote">{history.length} mẫu trong bộ đệm phiên hiện tại. Trục thời gian tương đối theo tick STM32; lịch sử được giữ để đối chiếu khi mất kết nối.</p>
        </section>
        <section className="monitor-ml monitor-card" aria-labelledby="ml-title"><div className="monitor-section-title"><div><span className="monitor-eyebrow">PHÂN TÍCH TRÊN PC</span><h2 id="ml-title"><CircleGauge size={20} />Isolation Forest</h2></div><span className="monitor-chip">STM32 · {ml}</span></div><div className="monitor-ml-values"><div><span>Điểm mô hình</span><strong>{num(connected ? data?.decision_function : null, 4)}</strong></div><div><span>Ngưỡng đã đăng ký</span><strong>{num(data?.threshold, 4)}</strong></div><div><span>Bất thường liên tục</span><strong>{num(connected ? data?.anomaly_seconds : null, 1)} <small>giây</small></strong></div><div><span>Kết luận</span><strong className={connected && data?.alarm === "ANOMALY" ? "ml-anomaly" : undefined}>{!connected ? "—" : data?.alarm === "NORMAL" ? "Bình thường" : data?.alarm === "ANOMALY" ? "Bất thường" : data?.ml_enabled === false ? "ML đang tắt" : "Chờ chấm điểm"}</strong></div></div><div className="monitor-ml-footer"><p>Bật/tắt ML bằng PB13 trên bo. Reset PC chỉ xóa bộ đếm, không xóa lỗi STM32.<small>Model: {data?.model ?? "Chưa đồng bộ"}</small></p><button className="monitor-outline" disabled={!connected || resetting || !can("reset_pc")} title={!can("reset_pc") ? "Cần quyền truy cập — liên hệ Admin" : undefined} onClick={() => void resetPC()}><RotateCcw size={15} />{resetting ? "Đang reset…" : "Reset cảnh báo PC"}</button></div></section>
        <section id="journal" className="monitor-card monitor-journal" aria-labelledby="journal-title"><div className="monitor-section-title"><div><span className="monitor-eyebrow">DẤU VẾT VẬN HÀNH</span><h2 id="journal-title">Nhật ký phiên</h2></div><button className="monitor-outline" onClick={() => tab === "samples" ? exportTelemetry() : csv([["time", "error", "message"], ...events.map((e) => [e.at, e.error, e.message])], `motor-events-${Date.now()}.csv`)} disabled={!can("export") || (tab === "samples" ? !history.length : !events.length)} title={!can("export") ? "Cần quyền xuất CSV — liên hệ Admin" : undefined}><ArrowDownToLine size={15} />Xuất CSV</button></div>
          <div className="monitor-journal-tools"><div className="monitor-segments"><button aria-pressed={tab === "events"} onClick={() => setTab("events")}>Sự kiện · {events.length}</button><button aria-pressed={tab === "samples"} onClick={() => setTab("samples")}>Mẫu đo · {history.length}</button></div><input type="search" aria-label="Tìm nhật ký" placeholder="Tìm trong nhật ký…" value={filter} onChange={(e) => setFilter(e.target.value)} /></div>
          {tab === "events" ? <ol className="monitor-events">{filteredEvents.slice(0, 40).map((event) => <li key={event.id}><span className={event.error ? "event-error" : ""}><CheckCircle2 size={16} /></span><time dateTime={event.at}>{new Date(event.at).toLocaleTimeString("vi-VN")}</time><p>{event.message}</p></li>)}{!filteredEvents.length && <li>Chưa có sự kiện phù hợp.</li>}</ol> : <div className="monitor-table"><table><thead><tr>{["Tick (ms)", "Điện áp (mV)", "Dòng (mA)", "Công suất (mW)", "RPM", "ML"].map((label) => <th key={label}>{label}</th>)}</tr></thead><tbody>{rows.slice(0, 100).map((r, index) => <tr key={`${r.ms}-${index}`} className={r.alarm === "ANOMALY" ? "is-anomaly" : undefined}><td>{r.ms}</td><td>{num(r.mV)}</td><td>{num(r.mA)}</td><td>{num(r.mW)}</td><td>{num(r.rpm)}</td><td>{r.alarm ?? "—"}</td></tr>)}</tbody></table>{!rows.length && <p>Chưa có mẫu phù hợp.</p>}</div>}
          <p className="monitor-footnote">Tối đa 200 sự kiện trên trình duyệt; tải lại trang sẽ bắt đầu nhật ký mới. Agent lưu telemetry riêng trên PC.</p>
        </section>
        <details className="monitor-setup monitor-card"><summary>Kết nối & quy trình vận hành</summary><ol><li>Chạy motor agent trên PC nối USB với STM32. Đóng collector khác đang giữ COM.</li><li>Chờ USB đồng bộ; chọn PWM 75% hoặc 100%, sau đó nhấn Chạy động cơ.</li><li>Nhấn Dừng và kiểm tra trạng thái/RPM. PWM 0% dừng động cơ; chỉ quay thuận.</li><li>Lỗi cảm biến không phải số đo 0. Kiểm tra phần cứng và reset lỗi bằng PB12 tại bo.</li></ol><p>Đóng trình duyệt không tự dừng động cơ khi agent vẫn gửi Q. Mất Q hơn 3,5 giây sẽ dừng phiên chạy từ web theo firmware hiện có.</p></details>
        <footer className="monitor-footer"><span><ShieldCheck size={15} />Phần cứng thật · Bảo vệ do STM32 đảm nhiệm</span><span>V1 · Kiểm chứng bàn thử còn chờ</span></footer>
      </main>
    </div></>}
  </div>;
}
