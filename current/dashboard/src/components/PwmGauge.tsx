import { CircleGauge, Zap } from "lucide-react";
import { useMotorStore } from "../store/motorStore";
import { DutySlider } from "./ControlPanel";
import { formatNumber } from "../lib/utils";

export function PwmGauge() {
  const reading = useMotorStore((s) => s.reading);
  const stale = useMotorStore((s) => s.stale);
  const duty = stale ? 0 : (reading?.duty ?? 0);
  const radius = 65,
    circumference = 2 * Math.PI * radius,
    arc = circumference * 0.75;
  return (
    <section className="panel pwm-panel" aria-labelledby="pwm-title">
      <div className="panel-heading">
        <div>
          <span className="eyebrow">TÍN HIỆU ĐIỀU KHIỂN</span>
          <h2 id="pwm-title">Hiệu suất PWM</h2>
        </div>
        <span className="panel-icon">
          <CircleGauge size={18} />
        </span>
      </div>
      <div className="pwm-content">
        <div
          className="gauge"
          role="img"
          aria-label={
            stale ? "Chưa có dữ liệu PWM" : `PWM đầu ra ${duty} phần trăm`
          }
        >
          <svg viewBox="0 0 170 153" aria-hidden="true">
            <circle
              cx="85"
              cy="82"
              r={radius}
              className="gauge-track"
              fill="none"
              strokeWidth="14"
              strokeDasharray={`${arc} ${circumference}`}
              transform="rotate(135 85 82)"
              strokeLinecap="round"
            />
            <circle
              cx="85"
              cy="82"
              r={radius}
              className="gauge-fill"
              fill="none"
              strokeWidth="14"
              strokeDasharray={`${(arc * duty) / 100} ${circumference}`}
              transform="rotate(135 85 82)"
              strokeLinecap="round"
            />
            <text x="85" y="83" className="gauge-value" textAnchor="middle">
              {stale ? "—" : duty}
              <tspan className="gauge-percent">%</tspan>
            </text>
            <text x="85" y="106" className="gauge-label" textAnchor="middle">
              PWM ĐẦU RA
            </text>
            <text x="24" y="144" className="gauge-label">
              0
            </text>
            <text x="132" y="144" className="gauge-label">
              100
            </text>
          </svg>
        </div>
        <div className="pwm-info">
          <div className="pwm-frequency">
            <Zap size={16} />
            <strong>
              20 <small>kHz</small>
            </strong>
            <span>Tần số mục tiêu</span>
          </div>
          <div className="pwm-mini-stats">
            <span>Công suất hiện tại</span>
            <strong>
              {stale || reading?.power == null
                ? "—"
                : formatNumber(reading.power, 2)}{" "}
              <small>W</small>
            </strong>
          </div>
        </div>
      </div>
      <DutySlider id="gauge-duty" large />
    </section>
  );
}
