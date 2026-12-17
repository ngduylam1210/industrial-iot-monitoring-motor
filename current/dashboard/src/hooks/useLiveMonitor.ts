import { useCallback, useEffect, useRef, useState } from "react";
import type { LiveSnapshot, OperatorEvent } from "../types/live";

export function useLiveMonitor() {
  const [data, setData] = useState<LiveSnapshot | null>(null);
  const [loginRequired, setLoginRequired] = useState(false);
  const [error, setError] = useState("");
  const [lastSampleAt, setLastSampleAt] = useState<string | null>(null);
  const [events, setEvents] = useState<OperatorEvent[]>([]);
  const [loginVersion, setLoginVersion] = useState(0);
  const sequence = useRef(0);
  const addEvent = useCallback((message: string, error = false) => {
    const event = { id: ++sequence.current, at: new Date().toISOString(), message, error };
    setEvents((rows) => [event, ...rows].slice(0, 200));
  }, []);

  useEffect(() => {
    const lifecycle = new AbortController();
    let timer: ReturnType<typeof setTimeout>;
    let previousStatus = "";
    async function poll() {
      try {
        const response = await fetch("/api/motor/live", {
          cache: "no-store",
          signal: AbortSignal.any([lifecycle.signal, AbortSignal.timeout(2500)]),
        });
        if (response.status === 401) {
          if (!lifecycle.signal.aborted) { setLoginRequired(true); setData(null); }
          return;
        }
        if (!response.ok) throw new Error("Không liên lạc được motor agent. Kiểm tra tiến trình trên PC.");
        const snapshot: LiveSnapshot = await response.json();
        if (!["Connected", "Reconnecting", "Disconnected"].includes(snapshot.connection) ||
          !Array.isArray(snapshot.history) || typeof snapshot.quality !== "string") {
          throw new Error("Phản hồi agent không hợp lệ. Đã khóa điều khiển.");
        }
        if (lifecycle.signal.aborted) return;
        setData(snapshot); setError(""); setLoginRequired(false);
        const timestamp = snapshot.last_sample_at ?? snapshot.history.at(-1)?.received_at;
        if (timestamp) setLastSampleAt(timestamp);
        const status = `${snapshot.connection}/${snapshot.motor_running}/${snapshot.fault}/${snapshot.retry_state}/${snapshot.ml_enabled}/${snapshot.quality}/${snapshot.alarm}/${snapshot.confirmed}`;
        if (status !== previousStatus) {
          addEvent(`${snapshot.connection === "Connected" ? "USB đã đồng bộ" : "USB chưa kết nối"} · ${snapshot.port ?? "chưa có cổng"} · động cơ: ${snapshot.motor_running == null ? "chưa xác định" : snapshot.motor_running ? "chạy" : "dừng"} · chất lượng: ${snapshot.quality} · lỗi: ${snapshot.fault ?? "—"} · retry: ${snapshot.retry_state ?? "—"} · ML: ${snapshot.ml_enabled == null ? "—" : snapshot.ml_enabled ? "ON" : "OFF"} · ${snapshot.alarm ?? "chưa chấm điểm"}${snapshot.confirmed ? " (đã xác nhận)" : ""}`, !!snapshot.fault || snapshot.alarm === "ANOMALY");
          previousStatus = status;
        }
      } catch (reason) {
        if (lifecycle.signal.aborted) return;
        setData(null);
        setError(reason instanceof Error && reason.name === "Error" ? reason.message : "Mất phản hồi từ agent. Trạng thái phần cứng chưa xác định.");
        if (previousStatus !== "offline") addEvent("Mất kết nối agent; điều khiển đã khóa, không suy đoán động cơ đã dừng.", true);
        previousStatus = "offline";
      } finally {
        if (!lifecycle.signal.aborted) timer = setTimeout(poll, 350);
      }
    }
    void poll();
    return () => { lifecycle.abort(); clearTimeout(timer); };
  }, [addEvent, loginVersion]);

  return { data, error, events, addEvent, loginRequired, lastSampleAt,
    onLogin: () => { setLoginRequired(false); setLoginVersion((v) => v + 1); } };
}
