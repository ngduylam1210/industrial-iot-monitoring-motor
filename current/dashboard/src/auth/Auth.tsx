import { createContext, useCallback, useContext, useEffect, useRef, useState, type ReactNode } from "react";
import { Button } from "../components/ui/button";
import "../monitor.css";
import { ThemeToggle } from "../components/ThemeToggle";

export const permissionLabels = {
  telemetry: "Xem telemetry và biểu đồ", start: "Chạy động cơ", stop: "Dừng động cơ",
  pwm: "Thay đổi PWM", reset_pc: "Reset bộ đếm PC",
  export: "Xuất CSV trên giao diện",
  change_password: "Cho phép tự đổi mật khẩu",
  demo: "Quyền mô phỏng (màn hình đã ngừng sử dụng)",
};
export type Permission = keyof typeof permissionLabels;
export interface User { username: string; is_admin: boolean; active: boolean; must_change_password: boolean; permissions: Permission[] }
interface AuthState { user: User | null; loading: boolean; refresh: () => Promise<void>; can: (key: Permission) => boolean }
const Context = createContext<AuthState>({ user: null, loading: true, refresh: async () => {}, can: () => false });
export const useAuth = () => useContext(Context);

export async function authRequest(path: string, payload?: object) {
  const response = await fetch(path, { method: payload ? "POST" : "GET", cache: "no-store",
    headers: payload ? { "Content-Type": "application/json", "X-Motor-Agent": "1" } : undefined,
    body: payload ? JSON.stringify(payload) : undefined, signal: AbortSignal.timeout(5000) });
  if (response.status === 401) window.dispatchEvent(new Event("motor-auth-expired"));
  const result = await response.json();
  if (!response.ok) throw new Error(result.error || "Không thực hiện được yêu cầu.");
  if (path === "/api/auth/logout" || path === "/api/auth/password") window.dispatchEvent(new Event("motor-auth-expired"));
  return result;
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);
  const [online, setOnline] = useState(true);
  const generation = useRef(0);
  const refresh = useCallback(async () => {
    const request = ++generation.current;
    try {
      const result = await authRequest("/api/auth/session");
      if (!result.user || !Array.isArray(result.user.permissions)) throw new Error("Phiên không hợp lệ");
      if (request === generation.current) { setUser(result.user); setOnline(true); }
    } catch { if (request === generation.current) setOnline(false); }
    finally { if (request === generation.current) setLoading(false); }
  }, []);
  useEffect(() => {
    let timer: ReturnType<typeof setTimeout>;
    let alive = true;
    async function poll() { await refresh(); if (alive) timer = setTimeout(poll, 2000); }
    const expire = () => { generation.current++; setUser(null); setLoading(false); };
    window.addEventListener("motor-auth-expired", expire);
    void poll();
    return () => { alive = false; generation.current++; clearTimeout(timer); window.removeEventListener("motor-auth-expired", expire); };
  }, [refresh]);
  return <Context.Provider value={{ user, loading, refresh, can: (key) => online && !!user && !user.must_change_password && user.permissions.includes(key) }}>{!online && user && <div className="monitor" role="alert">Agent Offline · Không xác minh được phiên qua mạng. Điều khiển tạm khóa; đang tự kết nối lại.</div>}{children}</Context.Provider>;
}

export function Login() {
  const { refresh } = useAuth();
  const [error, setError] = useState("");
  const [waiting, setWaiting] = useState(false);
  return <div className="monitor"><div className="web-login"><form className="panel auth-form" onSubmit={async (event) => {
    event.preventDefault(); const values = new FormData(event.currentTarget); setWaiting(true); setError("");
    try { await authRequest("/api/auth/login", { username: values.get("username"), password: values.get("password") }); await refresh(); }
    catch (reason) { setError(reason instanceof Error ? reason.message : "Không kết nối được máy chủ."); }
    finally { setWaiting(false); }
  }}><div className="auth-theme-toolbar"><ThemeToggle /></div><h1>IoT Monitoring</h1><p>Đăng nhập bằng tài khoản do Admin cấp.</p>
    <label>Tên đăng nhập<input name="username" autoComplete="username" required maxLength={40} /></label>
    <label>Mật khẩu<input name="password" type="password" autoComplete="current-password" required maxLength={128} /></label>
    <Button type="submit" disabled={waiting}>{waiting ? "Đang đăng nhập…" : "Đăng nhập"}</Button>
    {error && <p role="alert">{error}</p>}<p>Không có đăng ký công khai. Liên hệ Admin để được cấp tài khoản.</p>
  </form></div></div>;
}

export function PasswordForm({ onClose }: { onClose?: () => void }) {
  const { refresh } = useAuth();
  const [error, setError] = useState("");
  const [waiting, setWaiting] = useState(false);
  return <form className="panel auth-form" onSubmit={async (event) => {
    event.preventDefault(); const values = new FormData(event.currentTarget);
    if (values.get("password") !== values.get("confirm")) { setError("Hai mật khẩu mới chưa khớp."); return; }
    setWaiting(true); setError("");
    try { await authRequest("/api/auth/password", { current_password: values.get("current"), password: values.get("password") }); await refresh(); onClose?.(); }
    catch (reason) { setError(reason instanceof Error ? reason.message : "Không đổi được mật khẩu."); }
    finally { setWaiting(false); }
  }}><h2>Đổi mật khẩu</h2><p>Mật khẩu mới từ 12–128 ký tự. Sau khi đổi, đăng nhập lại; mọi phiên cũ sẽ hết hiệu lực.</p>
    <label>Mật khẩu hiện tại<input type="password" name="current" autoComplete="current-password" required maxLength={128} /></label>
    <label>Mật khẩu mới<input type="password" name="password" autoComplete="new-password" required minLength={12} maxLength={128} /></label>
    <label>Nhập lại mật khẩu mới<input type="password" name="confirm" autoComplete="new-password" required minLength={12} maxLength={128} /></label>
    <Button type="submit" disabled={waiting}>Lưu mật khẩu mới</Button>{onClose && <Button type="button" variant="secondary" onClick={onClose}>Hủy</Button>}{error && <p role="alert">{error}</p>}
  </form>;
}

