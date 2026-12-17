import { useEffect, useState } from "react";
import { authRequest, permissionLabels, type Permission, type User } from "./Auth";
import { Button } from "../components/ui/button";
import { AccountMenu } from "./AccountMenu";
import { ThemeToggle } from "../components/ThemeToggle";

function UserEditor({ user, reload }: { user: User; reload: () => Promise<void> }) {
  const [permissions, setPermissions] = useState(user.permissions);
  const [active, setActive] = useState(user.active);
  const [password, setPassword] = useState("");
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
  return <form className="monitor-card auth-form" aria-label={`Tài khoản ${user.username}`} onSubmit={async (event) => {
    event.preventDefault(); setBusy(true); setMessage("");
    try { await authRequest("/api/admin/user", { username: user.username, permissions, active, ...(password ? { password } : {}) }); setPassword(""); setMessage("Đã lưu. Quyền mới có hiệu lực tại API ngay lập tức."); await reload(); }
    catch (reason) { setMessage(reason instanceof Error ? reason.message : "Không lưu được."); }
    finally { setBusy(false); }
  }}><h2>{user.username} <small>{user.is_admin ? "Admin" : "Người vận hành"}</small></h2>
    <label className="auth-check"><input type="checkbox" checked={active} onChange={(e) => setActive(e.target.checked)} />Tài khoản hoạt động</label>
    <fieldset disabled={user.is_admin || busy}><legend>Quyền tính năng {user.is_admin ? "· Admin có đầy đủ quyền" : ""}</legend>{Object.entries(permissionLabels).map(([key, label]) => <label className="auth-check" key={key}><input type="checkbox" checked={permissions.includes(key as Permission)} onChange={(event) => setPermissions(event.target.checked ? [...permissions, key as Permission] : permissions.filter((p) => p !== key))} />{label}</label>)}</fieldset>
    <label>Mật khẩu tạm mới (bỏ trống để giữ nguyên)<input type="password" value={password} autoComplete="new-password" minLength={12} maxLength={128} onChange={(e) => setPassword(e.target.value)} /></label>
    <Button type="submit" disabled={busy}>Lưu tài khoản</Button><p role="status">{message}</p>
  </form>;
}

export function AdminPanel() {
  const [audit, setAudit] = useState<{ events: { at: string; actor: string; action: string; result: string }[]; cloud: { enabled: boolean; queued?: number; dropped?: number; failures?: number; last_sync?: string | null } } | null>(null);
  const [users, setUsers] = useState<User[]>([]);
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
  const reload = async () => { const result = await authRequest("/api/admin/users"); setUsers(result.users); };
  useEffect(() => { void reload().catch((reason) => setMessage(String(reason))); }, []);
  return <main className="monitor admin-page"><div className="monitor-section-title"><div><span className="eyebrow">CHỈ ADMIN</span><h1>Tài khoản & quyền truy cập</h1></div><div className="admin-toolbar"><a className="monitor-outline" href="/iot-monitoring/">Về dashboard</a><ThemeToggle /><AccountMenu /></div></div>
    <p>Chỉ cấp quyền cần thiết. Quyền Chạy phải kèm quyền Dừng. Reset PC không xóa lỗi STM32. Ngưỡng bảo vệ, hiệu chuẩn và cấu hình phần cứng không có API thay đổi từ web.</p>
    <form className="monitor-card auth-form" onSubmit={async (event) => {
      event.preventDefault(); const form = event.currentTarget; const values = new FormData(form); setBusy(true); setMessage("");
      try { await authRequest("/api/admin/users", { username: values.get("username"), password: values.get("password"), is_admin: values.get("admin") === "on", permissions: ["telemetry"] }); form.reset(); await reload(); setMessage("Đã cấp tài khoản. Người dùng phải đổi mật khẩu tạm một lần khi đăng nhập; tự đổi về sau cần được cấp quyền."); }
      catch (reason) { setMessage(reason instanceof Error ? reason.message : "Không tạo được tài khoản."); }
      finally { setBusy(false); }
    }}><h2>Cấp tài khoản mới</h2><label>Tên đăng nhập mới<input name="username" required pattern="[a-zA-Z0-9_.\-]{3,40}" autoComplete="off" /></label>
      <label>Mật khẩu tạm<input name="password" type="password" autoComplete="new-password" required minLength={12} maxLength={128} /></label>
      <label className="auth-check"><input name="admin" type="checkbox" />Cấp vai trò Admin (toàn quyền)</label><Button disabled={busy}>Tạo tài khoản</Button><p role="status">{message}</p></form>
    <div className="admin-users">{users.map((user) => <UserEditor key={user.username} user={user} reload={reload} />)}</div>
    <section className="monitor-card"><h2>Nhật ký bảo mật & đồng bộ</h2><Button variant="secondary" onClick={async () => {
      try { setAudit(await authRequest("/api/admin/audit")); } catch (reason) { setMessage(String(reason)); }
    }}>Tải nhật ký và trạng thái cloud</Button>{audit && <><p>Supabase: {audit.cloud.enabled ? "đã bật" : "tắt / chưa cấu hình"} · Đợi: {audit.cloud.queued ?? 0} · Bỏ do đầy: {audit.cloud.dropped ?? 0} · Lỗi gửi: {audit.cloud.failures ?? 0} · Đồng bộ cuối: {audit.cloud.last_sync ?? "chưa có"}</p><ol>{audit.events.map((row, index) => <li key={index}>{row.at} · {row.actor} · {row.action} · {row.result}</li>)}</ol></>}</section>
  </main>;
}
