import {
  Activity,
  Check,
  CircleDot,
  ShieldCheck,
  ShieldAlert,
} from "lucide-react";
import { useMotorStore, motorTransport } from "../store/motorStore";
import { useClock } from "../hooks/useMotorData";
import { formatDuration, formatNumber, readingSeverity } from "../lib/utils";
import { MODE_LABELS, STATUS_LABELS } from "../types/motor";
import { CurrentThreshold } from "./CurrentThreshold";

export function StatusBadge() {
  const motor = useMotorStore((s) => s.motor);
  const connection = useMotorStore((s) => s.connection);
  const stale = useMotorStore((s) => s.stale);
  const confirmed = useMotorStore((s) => s.stateConfirmed);
  const unavailable = connection !== "connected" || !confirmed || stale;
  return (
    <span
      className={`motor-badge ${unavailable ? "unknown" : motor.status}`}
      role="status"
    >
      <span />
      {unavailable
        ? connection === "connecting"
          ? "ĐANG KẾT NỐI"
          : connection !== "connected"
            ? "CHƯA KẾT NỐI"
            : "MẤT DỮ LIỆU"
        : STATUS_LABELS[motor.status]}
    </span>
  );
}

export function MotorDrawing({
  running,
  reverse,
}: {
  running: boolean;
  reverse: boolean;
}) {
  return (
    <div className={`motor-drawing ${running ? "is-running" : ""}`}>
      <svg
        viewBox="0 0 270 170"
        fill="none"
        role="img"
        aria-label="Minh họa động cơ GA25-370 có encoder"
      >
        <defs>
          <linearGradient
            id="motor-body"
            x1="120"
            y1="40"
            x2="120"
            y2="145"
            gradientUnits="userSpaceOnUse"
          >
            <stop stopColor="var(--motor-top)" />
            <stop offset="0.48" stopColor="var(--motor-front)" />
            <stop offset="1" stopColor="var(--motor-bottom)" />
          </linearGradient>
          <linearGradient id="motor-shaft">
            <stop stopColor="var(--text-muted)" />
            <stop offset="0.5" stopColor="var(--accent)" />
            <stop offset="1" stopColor="var(--text-muted)" />
          </linearGradient>
        </defs>
        <ellipse
          cx="132"
          cy="149"
          rx="97"
          ry="9"
          fill="currentColor"
          opacity="0.055"
        />
        <path
          d="M58 58L147 34L207 62V117L119 143L58 112Z"
          fill="url(#motor-body)"
          stroke="var(--motor-line)"
          strokeWidth="1.2"
        />
        <path
          d="M58 58L119 86L207 62M119 86V143"
          stroke="var(--motor-line)"
          strokeWidth="1.2"
        />
        <path
          d="M207 69L219 65V113L207 117"
          fill="var(--motor-bottom)"
          stroke="var(--motor-line)"
        />
        <path
          d="M69 65L69 107M75 68L75 109M81 71L81 112M87 74L87 115"
          stroke="var(--motor-line)"
          opacity="0.5"
        />
        <ellipse
          cx="155"
          cy="100"
          rx="22"
          ry="26"
          transform="rotate(25 155 100)"
          fill="var(--motor-front)"
          stroke="var(--motor-line)"
        />
        <path
          d="M155 90L225 71C236 68 244 81 235 87L165 107Z"
          fill="url(#motor-shaft)"
          stroke="var(--motor-line)"
        />
        <ellipse
          cx="233"
          cy="79"
          rx="6"
          ry="8"
          transform="rotate(25 233 79)"
          fill="var(--motor-top)"
          stroke="var(--motor-line)"
        />
        <g
          className="shaft-indicator"
          style={{
            transformOrigin: "233px 79px",
            animationDirection: reverse ? "reverse" : "normal",
          }}
        >
          <path
            d="M231 74L235 83"
            stroke="var(--page-bg)"
            strokeWidth="2"
            strokeLinecap="round"
          />
        </g>
        <path
          d="M76 48L89 32L101 29M89 32L94 18"
          stroke="var(--motor-line)"
          strokeWidth="2"
          strokeLinecap="round"
        />
        <circle cx="94" cy="16" r="3" fill="var(--accent)" />
        <circle cx="70" cy="85" r="3" stroke="var(--motor-line)" />
        <path d="M130 44L151 38L178 50" stroke="var(--accent)" opacity="0.6" />
        <path
          d="M43 139H65M54 128V150M225 130H243M234 121V139"
          stroke="var(--motor-line)"
          opacity="0.25"
        />
      </svg>
    </div>
  );
}

export function MotorStatus() {
  const motor = useMotorStore((s) => s.motor);
  const reading = useMotorStore((s) => s.reading);
  const thresholds = useMotorStore((s) => s.thresholds);
  const stale = useMotorStore((s) => s.stale);
  const now = useClock();
  const severity = readingSeverity(reading, thresholds);
  const healthy = !stale && severity === "normal" && motor.status !== "fault";
  const rpm = stale || reading?.rpm === null ? null : (reading?.rpm ?? null);
  return (
    <section className="panel motor-panel" aria-labelledby="motor-title">
      <div className="panel-heading">
        <div>
          <span className="eyebrow">GIÁM SÁT TÌNH TRẠNG</span>
          <h2 id="motor-title">Động cơ & phát hiện bất thường</h2>
        </div>
        <span className="panel-icon">
          <Activity size={18} />
        </span>
      </div>
      <div className="motor-content">
        <div className="motor-visual">
          <MotorDrawing
            running={motor.status === "running" && !stale}
            reverse={motor.direction === "ccw"}
          />
          <div className="motor-model">
            <strong>GA25-370</strong>
            <span>12 V DC · Encoder AB</span>
          </div>
        </div>
        <div className="motor-detection">
          <StatusBadge />
          <div className="detection-reading">
            <strong>
              {rpm === null ? "—" : formatNumber(Math.abs(rpm), 0)}
            </strong>
            <span>
              vòng/phút
              <small>
                {motor.direction === "cw"
                  ? "Thuận chiều kim đồng hồ"
                  : "Ngược chiều kim đồng hồ"}
              </small>
            </span>
          </div>
          <div
            className={`health-indicator ${motor.status === "fault" ? "tone-danger" : severity === "warning" ? "tone-warning" : ""}`}
          >
            {healthy ? <ShieldCheck size={17} /> : <ShieldAlert size={17} />}
            <div>
              <strong>
                {stale
                  ? "Chờ dữ liệu thiết bị"
                  : motor.status === "fault"
                    ? "Đã khóa bảo vệ"
                    : healthy
                      ? "Trong vùng vận hành"
                      : "Cần kiểm tra thông số"}
              </strong>
              <span>
                {motorTransport.simulated
                  ? "Phát hiện theo ngưỡng · Mô phỏng"
                  : "Phát hiện theo ngưỡng · Thiết bị thực"}
              </span>
            </div>
          </div>
        </div>
      </div>
      <div className="motor-bottom-grid">
        <div className="motor-details">
          <div>
            <span>Thời gian chạy</span>
            <strong>
              {formatDuration(
                motor.startedAt && !stale ? now - motor.startedAt : 0,
              )}
            </strong>
          </div>
          <div>
            <span>Chế độ</span>
            <strong>{MODE_LABELS[motor.mode]}</strong>
          </div>
          <div>
            <span>Encoder thiết kế</span>
            <strong>
              1.980 <small>CPR</small>
            </strong>
          </div>
          <span
            className="round-check"
            aria-label={healthy ? "Thông số bình thường" : "Cần kiểm tra"}
          >
            {healthy ? <Check size={18} /> : <CircleDot size={18} />}
          </span>
        </div>
        <CurrentThreshold />
      </div>
    </section>
  );
}
