import {
  Activity,
  ChartNoAxesCombined,
  ChevronsLeft,
  ChevronsRight,
  LayoutDashboard,
  ListFilter,
  Settings2,
  SlidersHorizontal,
} from "lucide-react";
import { useMotorStore } from "../store/motorStore";
import type { Navigation } from "../types/motor";
import { Tip } from "./ui/tooltip";
import { Button } from "./ui/button";

const items = [
  { id: "dashboard", label: "Tổng quan", icon: LayoutDashboard },
  { id: "control", label: "Điều khiển", icon: SlidersHorizontal },
  { id: "logs", label: "Nhật ký", icon: ListFilter },
  { id: "charts", label: "Biểu đồ", icon: ChartNoAxesCombined },
  { id: "settings", label: "Cài đặt", icon: Settings2 },
] as const;

export function Sidebar() {
  const collapsed = useMotorStore((s) => s.sidebarCollapsed);
  const selected = useMotorStore((s) => s.navigation);
  const navigate = useMotorStore((s) => s.navigate);
  const toggle = useMotorStore((s) => s.toggleSidebar);
  return (
    <aside className={`sidebar ${collapsed ? "collapsed" : "expanded"}`}>
      <div className="sidebar-top">
        <span className="sidebar-mark">
          <Activity size={21} />
        </span>
        {!collapsed && <span>Không gian làm việc</span>}
      </div>
      <nav aria-label="Điều hướng chính">
        {items.map(({ id, label, icon: Icon }) => (
          <Tip key={id} label={label}>
            <button
              className={`nav-item ${selected === id ? "selected" : ""}`}
              aria-label={label}
              aria-current={selected === id ? "page" : undefined}
              onClick={() => navigate(id as Navigation)}
            >
              <Icon size={20} strokeWidth={1.6} />
              {!collapsed && <span>{label}</span>}
            </button>
          </Tip>
        ))}
      </nav>
      <div className="sidebar-bottom">
        <span className="sidebar-line" />
        <span className="vertical-label">PHÒNG THÍ NGHIỆM 01</span>
        <Tip
          label={
            collapsed ? "Mở rộng thanh điều hướng" : "Thu gọn thanh điều hướng"
          }
        >
          <Button
            variant="ghost"
            size="icon"
            aria-label={
              collapsed
                ? "Mở rộng thanh điều hướng"
                : "Thu gọn thanh điều hướng"
            }
            aria-expanded={!collapsed}
            onClick={toggle}
          >
            {collapsed ? (
              <ChevronsRight size={18} />
            ) : (
              <ChevronsLeft size={18} />
            )}
          </Button>
        </Tip>
      </div>
    </aside>
  );
}
