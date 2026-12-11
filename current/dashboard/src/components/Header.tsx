import {
  Cable,
  CircleHelp,
  Cpu,
  Moon,
  Sun,
  Unplug,
  Wifi,
  WifiOff,
} from "lucide-react";
import { useMotorStore, motorTransport } from "../store/motorStore";
import { Button } from "./ui/button";
import { Tip } from "./ui/tooltip";

export function Header() {
  const connection = useMotorStore((s) => s.connection);
  const connect = useMotorStore((s) => s.connect);
  const disconnect = useMotorStore((s) => s.disconnect);
  const theme = useMotorStore((s) => s.theme);
  const toggleTheme = useMotorStore((s) => s.toggleTheme);
  const setSettingsOpen = useMotorStore((s) => s.setSettingsOpen);
  const connected = connection === "connected";
  return (
    <header className="header">
      <a
        className="brand"
        href="#dashboard"
        aria-label="Motor INA219 — về tổng quan"
      >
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
        {motorTransport.simulated ? "PHIÊN MÔ PHỎNG" : "THIẾT BỊ THỰC"}
        <span className="header-divider" />
        STM32F103
      </div>
      <div className="header-actions">
        <span
          className={`connection-badge ${connected ? "is-connected" : ""}`}
          role="status"
        >
          {connected ? <Wifi size={14} /> : <WifiOff size={14} />}
          <span>
            {connected
              ? "Đã kết nối"
              : connection === "connecting"
                ? "Đang kết nối"
                : "Chưa kết nối"}
          </span>
        </span>
        <Tip
          label={
            connected
              ? "Ngắt kết nối thiết bị mô phỏng hoặc WebSocket."
              : "Mở kết nối và nhận dữ liệu từ thiết bị."
          }
        >
          <Button
            variant="outline"
            size="sm"
            className="connection-button"
            loading={connection === "connecting"}
            onClick={() => (connected ? disconnect() : void connect())}
          >
            {connection !== "connecting" &&
              (connected ? <Unplug size={14} /> : <Cable size={14} />)}
            <span>{connected ? "Ngắt kết nối" : "Kết nối"}</span>
          </Button>
        </Tip>
        <Tip label="Chuyển sang giao diện kết nối phần cứng thực tế (STM32).">
          <Button
            variant="outline"
            size="sm"
            onClick={() => {
              const url = new URL(window.location.href);
              url.searchParams.delete("demo");
              window.location.href = url.toString();
            }}
          >
            Thiết bị thực
          </Button>
        </Tip>
        <Tip
          label={`Chuyển sang giao diện ${theme === "dark" ? "sáng" : "tối"}.`}
        >
          <Button
            variant="ghost"
            size="icon"
            aria-label={`Chuyển sang giao diện ${theme === "dark" ? "sáng" : "tối"}`}
            onClick={toggleTheme}
          >
            {theme === "dark" ? <Sun size={18} /> : <Moon size={18} />}
          </Button>
        </Tip>
        <Tip label="Thông tin kết nối và ngưỡng cảnh báo.">
          <Button
            variant="ghost"
            size="icon"
            className="help-button"
            aria-label="Thông tin hệ thống"
            onClick={() => setSettingsOpen(true)}
          >
            <CircleHelp size={18} />
          </Button>
        </Tip>
        <div className="avatar" aria-label="Người vận hành HP">
          HP
        </div>
      </div>
    </header>
  );
}
