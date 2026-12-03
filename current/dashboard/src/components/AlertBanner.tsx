import { AlertTriangle, LockKeyhole, ShieldAlert, X } from "lucide-react";
import { useMotorStore } from "../store/motorStore";
import { FAULT_LABELS } from "../types/motor";
import { readingSeverity } from "../lib/utils";
import { Button } from "./ui/button";

export function AlertBanner() {
  const motor = useMotorStore((s) => s.motor);
  const reading = useMotorStore((s) => s.reading);
  const thresholds = useMotorStore((s) => s.thresholds);
  const connection = useMotorStore((s) => s.connection);
  const stale = useMotorStore((s) => s.stale);
  const error = useMotorStore((s) => s.error);
  const clearError = useMotorStore((s) => s.clearError);
  const severity = readingSeverity(reading, thresholds);
  if (error)
    return (
      <div className="alert-banner danger" role="alert">
        <ShieldAlert size={20} />
        <div>
          <strong>Không thể hoàn tất thao tác</strong>
          <span>{error}</span>
        </div>
        <Button
          variant="ghost"
          size="icon"
          aria-label="Đóng thông báo lỗi"
          onClick={clearError}
        >
          <X size={16} />
        </Button>
      </div>
    );
  if (motor.fault && connection === "connected")
    return (
      <div className="alert-banner danger" role="alert">
        <ShieldAlert size={21} />
        <div>
          <strong>{FAULT_LABELS[motor.fault]} — động cơ đã khóa bảo vệ</strong>
          <span>
            Kiểm tra nguyên nhân, sau đó nhấn Đặt lại. Hệ thống không tự khởi
            động lại.
          </span>
        </div>
        <span className="alert-tag">LỖI THIẾT BỊ</span>
      </div>
    );
  if (motor.emergencyLatched && connection === "connected")
    return (
      <div className="alert-banner warning" role="alert">
        <LockKeyhole size={20} />
        <div>
          <strong>Dừng khẩn đang được giữ</strong>
          <span>Động cơ đã dừng. Nhấn Đặt lại trước khi khởi động.</span>
        </div>
        <span className="alert-tag">ĐÃ KHÓA</span>
      </div>
    );
  if (connection === "disconnected" || (stale && reading))
    return (
      <div className="alert-banner warning" role="alert">
        <AlertTriangle size={20} />
        <div>
          <strong>
            {connection === "disconnected"
              ? "Thiết bị đã ngắt kết nối"
              : "Không nhận được dữ liệu mới"}
          </strong>
          <span>
            Các số đo hiện tại không khả dụng. Kết nối lại để tiếp tục giám sát.
          </span>
        </div>
      </div>
    );
  if (!stale && severity !== "normal")
    return (
      <div className={`alert-banner ${severity}`} role="alert">
        <AlertTriangle size={20} />
        <div>
          <strong>
            {severity === "danger"
              ? "Thông số vượt ngưỡng nguy hiểm hoặc mất cảm biến"
              : "Thông số vượt ngưỡng cảnh báo"}
          </strong>
          <span>
            Kiểm tra dòng điện, nhiệt độ và trạng thái cảm biến trong các bảng
            đo.
          </span>
        </div>
      </div>
    );
  return null;
}
