import { useEffect, useRef, useState } from "react";
import { Cable, Info, Settings2, X } from "lucide-react";
import { useMotorStore, motorTransport } from "../store/motorStore";
import { Button } from "./ui/button";

export function SettingsDialog() {
  const open = useMotorStore((s) => s.settingsOpen);
  const setOpen = useMotorStore((s) => s.setSettingsOpen);
  const thresholds = useMotorStore((s) => s.thresholds);
  const save = useMotorStore((s) => s.saveThresholds);
  const log = useMotorStore((s) => s.log);
  const dialog = useRef<HTMLDialogElement>(null);
  const [draft, setDraft] = useState(thresholds);
  const [error, setError] = useState("");
  useEffect(() => {
    if (open) {
      setDraft(thresholds);
      setError("");
      dialog.current?.showModal();
    } else dialog.current?.close();
  }, [open, thresholds]);
  const close = () => {
    setOpen(false);
    log("Đóng cài đặt.", "info", "control");
  };
  return (
    <dialog
      className="settings-dialog"
      ref={dialog}
      aria-labelledby="settings-title"
      onCancel={(event) => {
        event.preventDefault();
        close();
      }}
      onClick={(event) => {
        if (event.target === dialog.current) close();
      }}
    >
      <div className="dialog-content">
        <div className="panel-heading">
          <div>
            <span className="eyebrow">TÙY CHỈNH PHIÊN GIÁM SÁT</span>
            <h2 id="settings-title">Cài đặt hệ thống</h2>
          </div>
          <Button
            variant="ghost"
            size="icon"
            aria-label="Đóng cài đặt"
            onClick={close}
          >
            <X size={19} />
          </Button>
        </div>
        <div className="settings-connection">
          <Cable size={20} />
          <div>
            <strong>
              {motorTransport.simulated
                ? "WebSocket mô phỏng"
                : "WebSocket thiết bị"}
            </strong>
            <span>
              {motorTransport.simulated
                ? "Cập nhật mỗi 300 ms · Không điều khiển phần cứng"
                : "Kết nối theo địa chỉ cấu hình VITE_MOTOR_WS_URL"}
            </span>
          </div>
          <span className="soft-badge">
            {motorTransport.simulated ? "MÔ PHỎNG" : "THỰC"}
          </span>
        </div>
        <form
          onSubmit={(event) => {
            event.preventDefault();
            if (
              Object.values(draft).some((v) => !Number.isFinite(v) || v <= 0) ||
              draft.warningCurrent >= draft.dangerCurrent ||
              draft.warningTemperature >= draft.dangerTemperature
            ) {
              setError(
                "Các ngưỡng phải lớn hơn 0; ngưỡng cảnh báo phải nhỏ hơn ngưỡng nguy hiểm.",
              );
              return;
            }
            save(draft);
          }}
        >
          <h3>Ngưỡng cảnh báo hiển thị</h3>
          <p className="settings-description">
            Các giá trị này chỉ đổi màu KPI và cảnh báo trên dashboard.
          </p>
          <div className="settings-grid">
            {(
              [
                ["warningCurrent", "Dòng cảnh báo", "mA", 10000],
                ["dangerCurrent", "Dòng nguy hiểm", "mA", 10000],
                ["warningTemperature", "Nhiệt độ cảnh báo", "°C", 150],
                ["dangerTemperature", "Nhiệt độ nguy hiểm", "°C", 150],
              ] as const
            ).map(([key, label, unit, max]) => (
              <label key={key} className="settings-field">
                {label}
                <div>
                  <input
                    type="number"
                    min="1"
                    max={max}
                    step="1"
                    required
                    value={draft[key]}
                    onChange={(event) =>
                      setDraft((v) => ({
                        ...v,
                        [key]: Number(event.target.value),
                      }))
                    }
                  />
                  <span>{unit}</span>
                </div>
              </label>
            ))}
          </div>
          <div className="settings-notice">
            <Info size={17} />
            <p>
              Nhiệt độ hiện chỉ là dữ liệu mô phỏng. Các ngưỡng giao diện không
              thay thế bảo vệ trong firmware và không được ghi xuống STM32.
            </p>
          </div>
          {error && (
            <p className="form-error" role="alert">
              {error}
            </p>
          )}
          <div className="dialog-actions">
            <Button type="button" variant="outline" onClick={close}>
              Hủy
            </Button>
            <Button type="submit">
              <Settings2 size={15} />
              Lưu cài đặt
            </Button>
          </div>
        </form>
      </div>
    </dialog>
  );
}
