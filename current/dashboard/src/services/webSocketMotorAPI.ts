import type {
  MotorCommand,
  MotorState,
  MotorTransport,
  SensorReading,
  TransportHandlers,
} from "../types/motor.ts";

/** Bộ chuyển tiếp tùy chọn. Backend phải xác nhận lệnh; gửi thành công chưa phải ACK. */
export class WebSocketMotorAPI implements MotorTransport {
  readonly simulated = false;
  private socket: WebSocket | null = null;
  private handlers = new Set<TransportHandlers>();
  private pending = new Map<
    string,
    {
      resolve: (state: MotorState) => void;
      reject: (error: Error) => void;
      timer: ReturnType<typeof setTimeout>;
    }
  >();
  private url: string;
  constructor(url: string) {
    this.url = url;
  }
  subscribe(handlers: TransportHandlers) {
    this.handlers.add(handlers);
    return () => {
      this.handlers.delete(handlers);
    };
  }
  connect(): Promise<void> {
    if (this.socket?.readyState === WebSocket.OPEN) return Promise.resolve();
    this.handlers.forEach((h) => h.onConnection("connecting"));
    return new Promise((resolve, reject) => {
      const socket = new WebSocket(this.url);
      this.socket = socket;
      const timeout = setTimeout(() => {
        socket.close();
        reject(new Error("Kết nối quá thời gian chờ."));
      }, 8000);
      socket.onopen = () => {
        clearTimeout(timeout);
        this.handlers.forEach((h) => h.onConnection("connected"));
        resolve();
      };
      socket.onerror = () => {
        clearTimeout(timeout);
        reject(new Error("Không thể kết nối WebSocket."));
      };
      socket.onclose = () => {
        clearTimeout(timeout);
        if (this.socket !== socket) {
          reject(new Error("Kết nối đã hủy."));
          return;
        }
        this.rejectPending(
          "Mất kết nối; trạng thái động cơ thực tế chưa xác định.",
        );
        this.handlers.forEach((h) => h.onConnection("disconnected"));
        reject(new Error("Kết nối đã đóng."));
      };
      socket.onmessage = (event) => {
        try {
          const message = JSON.parse(String(event.data));
          if (message.type === "reading") {
            if (!isSensorReading(message.payload))
              throw new Error("Gói đo không đúng cấu trúc.");
            this.handlers.forEach((h) =>
              h.onReading({ ...message.payload, simulated: false }),
            );
          } else if (message.type === "state") {
            if (!isMotorState(message.payload))
              throw new Error("Gói trạng thái không hợp lệ.");
            this.handlers.forEach((h) => h.onState(message.payload));
          } else if (message.type === "ack") {
            const pending = this.pending.get(message.id);
            if (!pending) return;
            clearTimeout(pending.timer);
            this.pending.delete(message.id);
            if (message.ok && isMotorState(message.state)) {
              this.handlers.forEach((h) => h.onState(message.state));
              pending.resolve(message.state);
            } else
              pending.reject(
                new Error(message.error || "Thiết bị từ chối lệnh."),
              );
          }
        } catch {
          this.handlers.forEach((h) =>
            h.onEvent(
              "Đã loại gói tin WebSocket lỗi; không thay bằng số 0.",
              "warning",
            ),
          );
        }
      };
    });
  }
  send(command: MotorCommand): Promise<MotorState> {
    if (this.socket?.readyState !== WebSocket.OPEN)
      return Promise.reject(new Error("Thiết bị chưa kết nối."));
    if (command.type === "inject")
      return Promise.reject(new Error("Tạo lỗi chỉ dành cho bộ mô phỏng."));
    const id = crypto.randomUUID();
    return new Promise((resolve, reject) => {
      const timer = setTimeout(() => {
        this.pending.delete(id);
        reject(
          new Error("Không nhận được ACK. Trạng thái lệnh chưa xác định."),
        );
      }, 3000);
      this.pending.set(id, { resolve, reject, timer });
      try {
        this.socket!.send(JSON.stringify({ type: "command", id, command }));
      } catch {
        clearTimeout(timer);
        this.pending.delete(id);
        reject(new Error("Không thể gửi lệnh; socket đã đóng."));
      }
    });
  }
  private rejectPending(message: string) {
    this.pending.forEach((p) => {
      clearTimeout(p.timer);
      p.reject(new Error(message));
    });
    this.pending.clear();
  }
  disconnect() {
    this.rejectPending("Đã ngắt kết nối.");
    const socket = this.socket;
    this.socket = null;
    socket?.close();
    this.handlers.forEach((h) => h.onConnection("disconnected"));
  }
}

export function isSensorReading(value: unknown): value is SensorReading {
  if (!value || typeof value !== "object") return false;
  const v = value as Record<string, unknown>;
  return (
    typeof v.timestamp === "number" &&
    Number.isFinite(v.timestamp) &&
    v.timestamp >= 0 &&
    typeof v.sequence === "number" &&
    Number.isInteger(v.sequence) &&
    v.sequence >= 0 &&
    typeof v.duty === "number" &&
    Number.isFinite(v.duty) &&
    v.duty >= 0 &&
    v.duty <= 100 &&
    ["voltage", "current", "power", "rpm", "temperature"].every(
      (key) =>
        v[key] === null ||
        (typeof v[key] === "number" && Number.isFinite(v[key])),
    )
  );
}

export function isMotorState(value: unknown): value is MotorState {
  if (!value || typeof value !== "object") return false;
  const v = value as Record<string, unknown>;
  return (
    ["running", "paused", "stopped", "fault"].includes(String(v.status)) &&
    ["manual", "auto", "test"].includes(String(v.mode)) &&
    ["cw", "ccw"].includes(String(v.direction)) &&
    typeof v.targetDuty === "number" &&
    Number.isFinite(v.targetDuty) &&
    v.targetDuty >= 0 &&
    v.targetDuty <= 100 &&
    typeof v.emergencyLatched === "boolean" &&
    (v.fault === null ||
      ["overcurrent", "overtemperature", "sensor"].includes(String(v.fault))) &&
    (v.startedAt === null ||
      (typeof v.startedAt === "number" && Number.isFinite(v.startedAt)))
  );
}
