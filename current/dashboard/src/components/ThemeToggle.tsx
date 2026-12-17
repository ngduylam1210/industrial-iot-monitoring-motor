import { createContext, useContext, useEffect, useState, type ReactNode } from "react";
import { Moon, Sun } from "lucide-react";
import { Button } from "./ui/button";

type Theme = "light" | "dark";
const ThemeContext = createContext<{ theme: Theme; toggle: () => void }>({ theme: "dark", toggle: () => {} });

export function ThemeProvider({ children }: { children: ReactNode }) {
  const [theme, setTheme] = useState<Theme>(() => document.documentElement.dataset.theme === "light" ? "light" : "dark");
  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    document.querySelector('meta[name="theme-color"]')?.setAttribute("content", theme === "light" ? "#f2f5f8" : "#11161d");
    try { localStorage.setItem("iot-monitoring-theme", theme); } catch { /* Storage may be unavailable. */ }
  }, [theme]);
  return <ThemeContext.Provider value={{ theme, toggle: () => setTheme((value) => value === "dark" ? "light" : "dark") }}>{children}</ThemeContext.Provider>;
}

export const useTheme = () => useContext(ThemeContext);

export function ThemeToggle() {
  const { theme, toggle } = useTheme();
  const label = theme === "dark" ? "Chuyển sang giao diện sáng" : "Chuyển sang giao diện tối";
  return <Button type="button" variant="secondary" size="icon" className="theme-toggle" aria-label={label} title={label} aria-pressed={theme === "light"} onClick={toggle}>
    {theme === "dark" ? <Sun size={20} /> : <Moon size={20} />}
  </Button>;
}
