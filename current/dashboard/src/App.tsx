import { Radio, ShieldCheck } from "lucide-react";
import { Header } from "./components/Header";
import { Sidebar } from "./components/Sidebar";
import { KpiCards } from "./components/KpiCard";
import { ControlPanel, MobileControls } from "./components/ControlPanel";
import { RealTimeChart } from "./components/RealTimeChart";
import { MotorStatus, StatusBadge } from "./components/MotorStatus";
import { PwmGauge } from "./components/PwmGauge";
import { EventLog } from "./components/EventLog";
import { AlertBanner } from "./components/AlertBanner";
import { SettingsDialog } from "./components/SettingsDialog";
import { TooltipProvider } from "./components/ui/tooltip";
import { useMotorData, useClock } from "./hooks/useMotorData";
import { useMotorStore, motorTransport } from "./store/motorStore";
import { formatDuration } from "./lib/utils";
import { LiveDashboard } from "./components/LiveDashboard";

export default function App() {
  return new URLSearchParams(window.location.search).get("demo") === "1"
    ? <DemoDashboard />
    : <LiveDashboard />;
}

function DemoDashboard() {
  useMotorData();
  const now = useClock();
  const sessionStartedAt = useMotorStore((s) => s.sessionStartedAt);
  const connection = useMotorStore((s) => s.connection);
  const simulated = motorTransport.simulated;
  return (
    <TooltipProvider>
      <a className="skip-link" href="#main-content">
        Bỏ qua điều hướng, đến nội dung
      </a>
      <div className="page-atmosphere" aria-hidden="true" />
      <div className="app-shell">
        <Header />
        <div className="app-body">
          <Sidebar />
          <main id="main-content">
            <section id="dashboard" className="page-intro">
              <div>
                <div className="breadcrumb">
                  <span>KHÔNG GIAN THIẾT BỊ</span>
                  <span>/</span>
                  <span>TRẠM 01</span>
                </div>
                <h1>
                  Mọi chuyển động.
                  <br className="mobile-break" /> Một góc nhìn.
                </h1>
                <p>Giám sát động cơ, theo dõi tín hiệu và chủ động vận hành.</p>
              </div>
              <div className="intro-right">
                <StatusBadge />
                <div className="device-tag">
                  <span />
                  GA25-370<span className="dot-separator">·</span>12 V DC
                </div>
              </div>
            </section>
            <AlertBanner />
            <div className="section-caption">
              <span>
                <Radio size={13} />
                TỔNG QUAN THỜI GIAN THỰC
              </span>
              <span>
                {simulated ? "Dữ liệu mô phỏng" : "Dữ liệu thiết bị"}
                <span className="dot-separator">·</span>
                {new Date(now).toLocaleDateString("vi-VN", {
                  day: "2-digit",
                  month: "long",
                  year: "numeric",
                })}
              </span>
            </div>
            <KpiCards />
            <div className="bento-grid">
              <RealTimeChart />
              <ControlPanel />
              <MotorStatus />
              <PwmGauge />
            </div>
            <EventLog />
            <footer className="page-footer">
              <span>
                <ShieldCheck size={14} />
                {simulated
                  ? "Môi trường mô phỏng · Chưa kết nối phần cứng"
                  : "Giám sát thiết bị · Bảo vệ do firmware đảm nhiệm"}
              </span>
              <span>
                Phiên{" "}
                {formatDuration(
                  sessionStartedAt && connection === "connected"
                    ? now - sessionStartedAt
                    : 0,
                )}
                <span className="dot-separator">·</span>Motor INA219{" "}
                <strong>v1.0</strong>
              </span>
            </footer>
          </main>
        </div>
      </div>
      <MobileControls />
      <SettingsDialog />
    </TooltipProvider>
  );
}
