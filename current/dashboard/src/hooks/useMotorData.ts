import { useEffect, useState } from "react";
import { useMotorStore } from "../store/motorStore";

export function useMotorData() {
  const initialize = useMotorStore((s) => s.initialize);
  useEffect(() => initialize(), [initialize]);
}

export function useClock() {
  const [now, setNow] = useState(Date.now());
  useEffect(() => {
    const interval = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(interval);
  }, []);
  return now;
}
