import { useEffect, useId, useRef, useState } from "react";
import { ChevronDown, KeyRound, LogOut, Settings2, UserRound, X } from "lucide-react";
import { Button } from "../components/ui/button";
import { authRequest, PasswordForm, useAuth } from "./Auth";

export function AccountMenu() {
  const { user, can, refresh } = useAuth();
  const [open, setOpen] = useState(false);
  const [view, setView] = useState<"account" | "password">("account");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const dialog = useRef<HTMLDialogElement>(null);
  const id = useId();
  const allowPassword = !user?.must_change_password && (!!user?.is_admin || can("change_password"));

  useEffect(() => {
    const element = dialog.current;
    if (open && element && !element.open) element.showModal();
    if (!open && element?.open) element.close();
  }, [open]);

  useEffect(() => {
    if (view === "password" && !allowPassword) setView("account");
  }, [allowPassword, view]);

  useEffect(() => {
    if (!open) return;
    const target = dialog.current?.querySelector<HTMLElement>(view === "password" && allowPassword ? "input" : "button");
    target?.focus();
  }, [open, view, allowPassword]);

  return <div className="account-menu">
    <Button className="account-trigger" variant="secondary" aria-label="Tài khoản"
      aria-haspopup="dialog" aria-expanded={open} aria-controls={id}
      onClick={() => { setView("account"); setError(""); setOpen(true); }}>
      <UserRound size={18} /><span>{user?.username}</span><ChevronDown size={14} />
    </Button>
    <dialog ref={dialog} id={id} className="account-dialog" aria-labelledby={`${id}-title`}
      onClose={() => setOpen(false)} onClick={(event) => { if (event.target === event.currentTarget) setOpen(false); }}
      onKeyDown={(event) => {
        if (event.key !== "Tab") return;
        const targets = Array.from(event.currentTarget.querySelectorAll<HTMLElement>("button:not(:disabled), a[href], input:not(:disabled), [tabindex='0']"))
          .filter((element) => element.getBoundingClientRect().height > 0);
        const first = targets[0];
        const last = targets.at(-1);
        if (event.shiftKey && (document.activeElement === first || document.activeElement === event.currentTarget)) {
          event.preventDefault(); last?.focus();
        } else if (!event.shiftKey && document.activeElement === last) {
          event.preventDefault(); first?.focus();
        }
      }}>
      <div className="account-dialog-heading"><h2 id={`${id}-title`}>Tài khoản</h2>
        <Button variant="secondary" size="icon" aria-label="Đóng menu tài khoản" onClick={() => setOpen(false)}><X size={18} /></Button>
      </div>
      {view === "password" && allowPassword ? <PasswordForm onClose={() => setView("account")} /> : <>
        <div className="account-identity"><span className="account-symbol"><UserRound size={22} /></span>
          <div><strong>{user?.username}</strong><p>{user?.is_admin ? "Quản trị viên · toàn quyền" : "Người vận hành"}</p></div>
        </div>
        <div className="account-actions">
          <Button variant="secondary" disabled={!allowPassword} onClick={() => setView("password")}><KeyRound size={17} />Đổi mật khẩu</Button>
          {!allowPassword && <p className="account-hint">{user?.must_change_password ? "Hoàn tất đổi mật khẩu tạm ở màn hình hiện tại." : "Cần quyền tự đổi mật khẩu. Liên hệ Admin."}</p>}
          {user?.is_admin && !user.must_change_password && <a className="monitor-outline" href="?admin=1"><Settings2 size={17} />Quản lý tài khoản</a>}
          <Button variant="danger" disabled={busy} onClick={async () => {
            setBusy(true); setError("");
            try { await authRequest("/api/auth/logout", {}); await refresh(); }
            catch { setError("Chưa xác nhận đăng xuất. Kiểm tra kết nối và thử lại."); }
            finally { setBusy(false); }
          }}><LogOut size={17} />{busy ? "Đang đăng xuất…" : "Đăng xuất"}</Button>
        </div>
      </>}
      {error && <p role="alert">{error}</p>}
    </dialog>
  </div>;
}
