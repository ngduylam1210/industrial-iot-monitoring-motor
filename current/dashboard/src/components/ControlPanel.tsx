import { useEffect, useState } from "react";
import {
  FlaskConical,
  LockKeyhole,
  Minus,
  Pause,
  Play,
  Plus,
  Power,
  RotateCcw,
  RotateCw,
  ShieldAlert,
  SlidersHorizontal,
} from "lucide-react";
import { useMotorControl } from "../hooks/useMotorControl";
import { motorTransport, useMotorStore } from "../store/motorStore";
import { MODE_LABELS, type MotorMode } from "../types/motor";
import { Button } from "./ui/button";
import { Tip } from "./ui/tooltip";

export function MotorActionButtons({ compact = false }: { compact?: boolean }) {
  const { motor, command, pending, canStart, canPause, canStop, canReset } =
    useMotorControl();
  return (
    <div className={compact ? "mobile-action-buttons" : "motor-action-buttons"}>
      <Tip
        label={
          motor.emergencyLatched
            ? "Khởi động đã khóa. Đặt lại hệ thống trước khi chạy tiếp."
            : "Khởi động hoặc tiếp tục động cơ với mức PWM đã đặt."
        }
      >
        <Button
          className="start-button"
          disabled={!canStart}
          loading={pending === "start"}
          onClick={() => void command({ type: "start" })}
        >
          {pending !== "start" && <Play size={16} fill="currentColor" />}
          <span>{motor.status === "paused" ? "Tiếp tục" : "Khởi động"}</span>
        </Button>
      </Tip>
      <Tip label="Tạm dừng, giữ mức PWM và cấu hình để có thể tiếp tục.">
        <Button
          variant="outline"
          disabled={!canPause}
          loading={pending === "pause"}
          onClick={() => void command({ type: "pause" })}
        >
          <Pause size={16} />
          <span>Tạm dừng</span>
        </Button>
      </Tip>
      <Tip label="Dừng khẩn ngay và khóa khởi động. Cần đặt lại trước khi chạy tiếp.">
        <Button
          variant="danger"
          className="emergency-button"
          disabled={!canStop}
          onClick={() => void command({ type: "stop" })}
        >
          <Power size={16} />
          <span>Dừng khẩn</span>
        </Button>
      </Tip>
      <Tip label="Xóa lỗi và khóa dừng; động cơ vẫn ở trạng thái dừng.">
        <Button
          variant="outline"
          disabled={!canReset}
          loading={pending === "reset"}
          onClick={() => void command({ type: "reset" })}
        >
          <RotateCcw size={16} />
          <span>Đặt lại</span>
        </Button>
      </Tip>
    </div>
  );
}

export function DutySlider({
  id,
  large = false,
}: {
  id: string;
  large?: boolean;
}) {
  const { motor, command, canAdjust } = useMotorControl();
  const [draft, setDraft] = useState(motor.targetDuty);
  useEffect(() => setDraft(motor.targetDuty), [motor.targetDuty]);
  const commit = () => {
    if (
      draft !== motor.targetDuty &&
      canAdjust &&
      !useMotorStore.getState().pending
    ) {
      void command({ type: "duty", value: draft }).then((ok) => {
        if (!ok) setDraft(useMotorStore.getState().motor.targetDuty);
      });
    }
  };
  return (
    <div className={large ? "duty-adjuster large" : "duty-adjuster"}>
      <div className="control-label">
        <label htmlFor={id}>PWM đặt trước</label>
        <strong>
          {draft}
          <small>%</small>
        </strong>
      </div>
      <div className="range-row">
        <Button
          variant="outline"
          size="icon"
          aria-label="Giảm PWM 5 phần trăm"
          disabled={!canAdjust || draft <= 0}
          onClick={() =>
            void command({
              type: "duty",
              value: Math.max(0, motor.targetDuty - 5),
            })
          }
        >
          <Minus size={15} />
        </Button>
        <input
          id={id}
          type="range"
          min="0"
          max="100"
          step="1"
          value={draft}
          disabled={!canAdjust}
          aria-label="Điều chỉnh PWM"
          aria-valuetext={`${draft} phần trăm`}
          style={{ "--range-progress": `${draft}%` } as React.CSSProperties}
          onChange={(event) => setDraft(Number(event.target.value))}
          onPointerUp={commit}
          onKeyUp={(event) => {
            if (
              [
                "ArrowLeft",
                "ArrowRight",
                "ArrowUp",
                "ArrowDown",
                "Home",
                "End",
                "PageUp",
                "PageDown",
              ].includes(event.key)
            )
              commit();
          }}
          onBlur={commit}
        />
        <Button
          variant="outline"
          size="icon"
          aria-label="Tăng PWM 5 phần trăm"
          disabled={!canAdjust || draft >= 100}
          onClick={() =>
            void command({
              type: "duty",
              value: Math.min(100, motor.targetDuty + 5),
            })
          }
        >
          <Plus size={15} />
        </Button>
      </div>
      <div className="range-scale">
        <span>0%</span>
        <span>50%</span>
        <span>100%</span>
      </div>
    </div>
  );
}

export function ControlPanel() {
  const { motor, command, canConfigure, ready, pending } = useMotorControl();
  return (
    <section
      id="control"
      className="panel control-panel"
      aria-labelledby="control-title"
    >
      <div className="panel-heading">
        <div>
          <span className="eyebrow">VẬN HÀNH THIẾT BỊ</span>
          <h2 id="control-title">Bảng điều khiển</h2>
        </div>
        <span className="panel-icon">
          <SlidersHorizontal size={18} />
        </span>
      </div>
      <div className="segmented mode-selector" aria-label="Chế độ vận hành">
        {(Object.keys(MODE_LABELS) as MotorMode[]).map((mode) => (
          <Tip
            key={mode}
            label={
              motor.status === "running"
                ? "Tạm dừng động cơ trước khi đổi chế độ."
                : `Chọn chế độ ${MODE_LABELS[mode]}.`
            }
          >
            <button
              disabled={!canConfigure}
              className={motor.mode === mode ? "active" : ""}
              aria-pressed={motor.mode === mode}
              onClick={() => void command({ type: "mode", value: mode })}
            >
              {MODE_LABELS[mode]}
            </button>
          </Tip>
        ))}
      </div>
      <MotorActionButtons />
      <div className="control-separator" />
      <DutySlider id="control-duty" />
      <div className="direction-row">
        <span className="muted">Chiều quay</span>
        <div className="direction-options">
          <Tip label="Quay thuận chiều kim đồng hồ. Chỉ đổi khi đã dừng.">
            <button
              disabled={!canConfigure}
              className={motor.direction === "cw" ? "selected" : ""}
              aria-pressed={motor.direction === "cw"}
              onClick={() => void command({ type: "direction", value: "cw" })}
            >
              <RotateCw size={14} />
              Thuận <small>CW</small>
            </button>
          </Tip>
          <Tip label="Quay ngược chiều kim đồng hồ. Chỉ đổi khi đã dừng.">
            <button
              disabled={!canConfigure}
              className={motor.direction === "ccw" ? "selected" : ""}
              aria-pressed={motor.direction === "ccw"}
              onClick={() => void command({ type: "direction", value: "ccw" })}
            >
              <RotateCcw size={14} />
              Nghịch <small>CCW</small>
            </button>
          </Tip>
        </div>
      </div>
      {motor.mode === "test" && motorTransport.simulated && (
        <div className="test-controls">
          <span>
            <FlaskConical size={13} />
            Tạo lỗi mô phỏng
          </span>
          <div>
            <Button
              variant="outline"
              size="sm"
              disabled={!ready || !!pending || motor.status !== "running"}
              onClick={() =>
                void command({ type: "inject", value: "overcurrent" })
              }
            >
              Quá dòng
            </Button>
            <Button
              variant="outline"
              size="sm"
              disabled={!ready || !!pending || motor.status !== "running"}
              onClick={() =>
                void command({ type: "inject", value: "overtemperature" })
              }
            >
              Quá nhiệt
            </Button>
            <Button
              variant="outline"
              size="sm"
              disabled={!ready || !!pending || motor.status !== "running"}
              onClick={() => void command({ type: "inject", value: "sensor" })}
            >
              Mất cảm biến
            </Button>
          </div>
        </div>
      )}
      <div
        className={`control-note ${motor.emergencyLatched ? "tone-warning" : ""}`}
      >
        {motor.emergencyLatched ? (
          <LockKeyhole size={14} />
        ) : (
          <ShieldAlert size={14} />
        )}
        <span>
          {motor.emergencyLatched
            ? "Khởi động đã khóa. Nhấn Đặt lại để tiếp tục."
            : motor.mode === "auto"
              ? "Tự động điều tiết PWM quanh mức đặt trước."
              : "Dừng hoặc tạm dừng trước khi đổi chiều."}
        </span>
      </div>
    </section>
  );
}

export function MobileControls() {
  return (
    <div
      className="mobile-controls"
      aria-label="Điều khiển nhanh trên điện thoại"
    >
      <MotorActionButtons compact />
    </div>
  );
}
