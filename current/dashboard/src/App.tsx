import { MonitoringDashboard } from "./components/MonitoringDashboard";
import { AuthProvider, Login, PasswordForm, useAuth } from "./auth/Auth";
import { AdminPanel } from "./auth/AdminPanel";
import { AccountMenu } from "./auth/AccountMenu";
import { ThemeProvider, ThemeToggle } from "./components/ThemeToggle";

export default function App() {
  return <ThemeProvider><AuthProvider><ClosedApplication /></AuthProvider></ThemeProvider>;
}

function ClosedApplication() {
  const { user, loading } = useAuth();
  if (loading) return <div className="monitor web-login" role="status">Đang kiểm tra phiên đăng nhập…</div>;
  if (!user) return <Login />;
  if (user.must_change_password) return <div className="monitor web-login"><div className="mandatory-password"><div className="mandatory-account"><ThemeToggle /><AccountMenu /></div><PasswordForm /></div></div>;
  const admin = new URLSearchParams(window.location.search).has("admin");
  const denied = admin ? !user.is_admin : !user.permissions.includes("telemetry");
  return <>{denied
    ? <div className="monitor web-login"><div className="panel"><AccountMenu /><h1>Cần quyền truy cập</h1><p>Liên hệ Admin để được cấp quyền tính năng này.</p><a className="monitor-outline" href="/iot-monitoring/">Về dashboard</a></div></div>
    : admin ? <AdminPanel /> : <MonitoringDashboard />}</>;
}
