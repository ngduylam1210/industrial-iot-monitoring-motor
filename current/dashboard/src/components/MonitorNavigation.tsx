import { useEffect, useState } from "react";
import { ChartNoAxesCombined, LayoutDashboard, List, ShieldCheck, SlidersHorizontal } from "lucide-react";

const items = [
  { id: "overview", label: "Tổng quan", Icon: LayoutDashboard },
  { id: "control", label: "Điều khiển", Icon: SlidersHorizontal },
  { id: "trends", label: "Tín hiệu", Icon: ChartNoAxesCombined },
  { id: "journal", label: "Nhật ký", Icon: List },
] as const;

export function MonitorNavigation() {
  const [active, setActive] = useState<string>("overview");

  useEffect(() => {
    let frame = 0;
    function update() {
      frame = 0;
      const marker = Math.min(window.innerHeight * 0.3, 180);
      let current: string = "overview";
      for (const { id } of items) {
        const section = document.getElementById(id);
        if (section && section.getBoundingClientRect().top <= marker) current = id;
      }
      setActive(current);
    }
    function schedule() {
      if (!frame) frame = requestAnimationFrame(update);
    }
    schedule();
    window.addEventListener("scroll", schedule, { passive: true });
    window.addEventListener("resize", schedule);
    return () => {
      cancelAnimationFrame(frame);
      window.removeEventListener("scroll", schedule);
      window.removeEventListener("resize", schedule);
    };
  }, []);

  return <aside className="monitor-sidebar">
    <span className="monitor-eyebrow">TRẠM LÀM VIỆC</span>
    <nav aria-label="Điều hướng giám sát">
      {items.map(({ id, label, Icon }) => <a key={id} href={`#${id}`}
        aria-current={active === id ? "location" : undefined}
        onClick={(event) => {
          event.preventDefault();
          const section = document.getElementById(id);
          if (!section) return;
          setActive(id);
          history.replaceState(null, "", `#${id}`);
          section.scrollIntoView({
            behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "instant" : "smooth",
            block: "start",
          });
        }}><Icon size={20} aria-hidden="true" /><span>{label}</span></a>)}
    </nav>
    <div className="monitor-sidebar-note"><ShieldCheck size={24} /><strong>Bảo vệ tại thiết bị</strong><p>STM32 giám sát cảm biến, dòng điện, điện áp và kẹt trục.</p><span>V1 · USB CDC</span></div>
  </aside>;
}
