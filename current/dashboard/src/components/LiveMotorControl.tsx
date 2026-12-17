import { useRef, useState } from "react";
import { Play, Square, ShieldCheck } from "lucide-react";
import { Button } from "./ui/button";
import { Login, useAuth } from "../auth/Auth";

interface ControlState {
  connection: string;
  control_supported?: boolean;
  motor_running: boolean | null;
  fault: number | null;
  pwm?: number;
  output_pwm?: number;
  direction?: "cw" | "ccw";
  retry_state?: number;
}

export function LiveMotorControl({ data, onEvent }: {
  data: ControlState | null;
  onEvent?: (message: string, error?: boolean) => void;
}) {
  const { can } = useAuth();
  const [pending, setPending] = useState<string | null>(null);
  const [message, setMessage] = useState("");
  const [failed, setFailed] = useState(false);
  const requestId = useRef(0);
  const sending = useRef<string | null>(null);
  const ready = data?.connection === "Connected" && data.control_supported === true;
  const locked = !ready || data?.fault !== 0 || data?.retry_state !== 0;
  const motorStatus = data?.connection !== "Connected" || data.motor_running == null
    ? "unknown" : data.motor_running ? "running" : "stopped";

  async function send(type: "run" | "halt" | "pwm", value?: number) {
    const permission = type === "run" ? "start" : type === "halt" ? "stop" : "pwm";
    if (!can(permission)) { setFailed(true); setMessage("Cần quyền truy cập. Liên hệ Admin."); return; }
    if (sending.current && (type !== "halt" || sending.current === "halt")) return;
    sending.current = type;
    const currentRequest = ++requestId.current;
    const label = type === "pwm" ? `PWM ${value}%` : type === "run" ? "Chạy động cơ" : "Dừng động cơ";
    setPending(type); setFailed(false); setMessage(`Pending · Đang chờ ACK · ${label}…`);
    onEvent?.(`Gửi yêu cầu: ${label}`);
    try {
      const response = await fetch("/api/motor/command", {
        method: "POST",
        headers: { "Content-Type": "application/json", "X-Motor-Agent": "1" },
        body: JSON.stringify({ type, value }), signal: AbortSignal.timeout(4500),
      });
      const result = await response.json();
      if (response.status === 401) window.dispatchEvent(new Event("motor-auth-expired"));
      if (!response.ok || result.accepted !== true) throw new Error(`${response.status === 504 ? "Timeout" : "Denied"} · ${result.error || "Chưa có xác nhận hợp lệ từ STM32."}`);
      const text = `ACK #${result.id} · ${label}: STM32 đã chấp nhận. Theo dõi trạng thái và RPM để xác nhận kết quả.`;
      onEvent?.(text);
      if (currentRequest === requestId.current) setMessage(text);
    } catch (reason) {
      const text = reason instanceof Error && reason.name !== "TimeoutError" && reason.name !== "TypeError"
        ? reason.message : "Timeout / mất phản hồi; kết quả chưa xác định. Kiểm tra thiết bị, không tự gửi lại lệnh chạy.";
      onEvent?.(`${label}: ${text}`, true);
      if (currentRequest === requestId.current) { setMessage(text); setFailed(true); }
    } finally {
      if (currentRequest === requestId.current) { sending.current = null; setPending(null); }
    }
  }

  return <section id="control" className="panel remote-control" aria-labelledby="remote-title">
    <div className="panel-heading">
      <div><span className="eyebrow">VẬN HÀNH THIẾT BỊ</span><h2 id="remote-title">Điều khiển PWM</h2></div>
      <span className={`monitor-chip ${ready ? "good" : ""}`}><ShieldCheck size={13} />{ready ? "USB sẵn sàng" : "Chưa sẵn sàng"}</span>
    </div>
    <p className="remote-motor-state" data-state={motorStatus} role="status">
      <span aria-hidden="true" />Động cơ · {motorStatus === "running" ? "ĐANG CHẠY" : motorStatus === "stopped" ? "ĐÃ DỪNG" : "CHƯA XÁC ĐỊNH"}
    </p>
    <div className="remote-readback">
      <div><span>Mức đặt</span><strong>{ready ? `${data?.pwm}%` : "—"}</strong></div>
      <div><span>Đầu ra STM32</span><strong>{ready ? `${data?.output_pwm}%` : "—"}</strong></div>
      <div><span>Chiều xác nhận</span><strong>{ready ? data?.direction === "cw" ? "Thuận" : data?.direction === "ccw" ? "Nghịch" : "—" : "—"}</strong></div>
    </div>
    <p className="remote-label">01 · Chọn mức PWM</p>
    <div className="remote-buttons remote-presets" role="group" aria-label="Mức PWM">
      {[0, 75, 100].map((value) => <Button key={value}
        variant={ready && data?.pwm === value ? "default" : "secondary"}
        aria-label={`PWM ${value}%`} aria-pressed={ready && data?.pwm === value}
        disabled={locked || pending !== null || !can("pwm")} onClick={() => void send("pwm", value)}>{value}%</Button>)}
    </div>
    <div className="remote-buttons remote-run">
      <Button aria-pressed={ready && data?.motor_running === true} aria-busy={pending === "run"}
        disabled={locked || pending !== null || data?.motor_running !== false || !data?.pwm || !can("start")}
        onClick={() => void send("run")}><Play size={16} /> Chạy động cơ</Button>
      <Button variant="danger" aria-pressed={ready && data?.motor_running === false} aria-busy={pending === "halt"}
        disabled={!ready || pending === "halt" || !can("stop")}
        onClick={() => void send("halt")}><Square size={16} /> Dừng động cơ</Button>
    </div>
    <p className="control-note">Chỉ quay thuận, chọn PWM 0%, 75% hoặc 100%. PWM 0% dừng, chọn mức mới không tự chạy. Lỗi bảo vệ cần reset bằng PB12 tại thiết bị.</p>
    {!ready && <p className="control-note">Chờ kết nối USB và firmware hỗ trợ ACK. Firmware cũ chỉ giám sát.</p>}
    {(!can("start") || !can("stop") || !can("pwm")) && <p className="control-note">Một số thao tác đã khóa theo quyền tài khoản. Cần quyền truy cập — liên hệ Admin.</p>}
    <p className={`command-feedback ${failed ? "failed" : ""}`} role="status" aria-live="polite">{message || "Sẵn sàng nhận thao tác khi thiết bị được đồng bộ."}</p>
  </section>;
}

export function WebLogin(_props: { onLogin: () => void }) { return <Login />; }
