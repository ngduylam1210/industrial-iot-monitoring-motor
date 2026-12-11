import { create } from "zustand";
import {
  DEFAULT_THRESHOLDS,
  FAULT_LABELS,
  INITIAL_MOTOR,
  MODE_LABELS,
  STATUS_LABELS,
  type ConnectionStatus,
  type MotorCommand,
  type MotorEvent,
  type MotorState,
  type Navigation,
  type SensorReading,
  type Severity,
  type Thresholds,
} from "../types/motor";
import { MockMotorAPI } from "../mock/mockMotorAPI";
import { WebSocketMotorAPI } from "../services/webSocketMotorAPI";
import { readingSeverity } from "../lib/utils";

export const motorTransport =
  import.meta.env.VITE_MOTOR_TRANSPORT === "websocket"
    ? new WebSocketMotorAPI(
        import.meta.env.VITE_MOTOR_WS_URL || "ws://localhost:8080/motor",
      )
    : new MockMotorAPI();

interface DashboardStore {
  motor: MotorState;
  connection: ConnectionStatus;
  reading: SensorReading | null;
  history: SensorReading[];
  events: MotorEvent[];
  pending: MotorCommand["type"] | null;
  stateConfirmed: boolean;
  stale: boolean;
  lastReceivedAt: number;
  sessionStartedAt: number | null;
  thresholds: Thresholds;
  theme: "dark" | "light";
  sidebarCollapsed: boolean;
  navigation: Navigation;
  settingsOpen: boolean;
  error: string | null;
  log: (
    message: string,
    severity?: Severity,
    source?: MotorEvent["source"],
  ) => void;
  connect: () => Promise<void>;
  disconnect: () => void;
  command: (command: MotorCommand) => Promise<boolean>;
  initialize: () => () => void;
  toggleTheme: () => void;
  toggleSidebar: () => void;
  navigate: (navigation: Navigation) => void;
  setSettingsOpen: (open: boolean) => void;
  saveThresholds: (thresholds: Thresholds) => void;
  clearError: () => void;
}

function initialTheme(): "dark" | "light" {
  try {
    return localStorage.getItem("motor-theme") === "light" ? "light" : "dark";
  } catch {
    return "dark";
  }
}

let operation = 0;
let connectionAttempt = 0;
let lastSeverity = "normal";
let detach: (() => void) | null = null;
let watchdog: ReturnType<typeof setInterval> | null = null;

const commandLabel = (command: MotorCommand) => {
  switch (command.type) {
    case "start":
      return "Khởi động động cơ";
    case "pause":
      return "Tạm dừng động cơ";
    case "stop":
      return "DỪNG KHẨN — khóa khởi động đến khi đặt lại";
    case "reset":
      return "Đặt lại hệ thống";
    case "duty":
      return `Đặt PWM ${command.value}%`;
    case "direction":
      return `Đổi chiều ${command.value === "cw" ? "thuận (CW)" : "nghịch (CCW)"}`;
    case "mode":
      return `Chọn chế độ ${MODE_LABELS[command.value]}`;
    case "inject":
      return `Tạo lỗi mô phỏng: ${FAULT_LABELS[command.value]}`;
  }
};

export const useMotorStore = create<DashboardStore>((set, get) => ({
  motor: { ...INITIAL_MOTOR },
  connection: "disconnected",
  reading: null,
  history: [],
  events: [],
  pending: null,
  stateConfirmed: false,
  stale: true,
  lastReceivedAt: 0,
  sessionStartedAt: null,
  thresholds: { ...DEFAULT_THRESHOLDS },
  theme: initialTheme(),
  sidebarCollapsed: true,
  navigation: "dashboard",
  settingsOpen: false,
  error: null,

  log(message, severity = "info", source = "system") {
    const event: MotorEvent = {
      id: crypto.randomUUID(),
      timestamp: Date.now(),
      severity,
      source,
      message,
    };
    set((state) => ({ events: [event, ...state.events].slice(0, 500) }));
  },
  async connect() {
    if (get().connection !== "disconnected") return;
    const attempt = ++connectionAttempt;
    get().log("Yêu cầu kết nối thiết bị.");
    set({ error: null, connection: "connecting" });
    try {
      await motorTransport.connect();
    } catch (error) {
      if (attempt !== connectionAttempt) return;
      const message =
        error instanceof Error ? error.message : "Kết nối thất bại.";
      set({ error: message, connection: "disconnected" });
      get().log(message, "danger");
    }
  },
  disconnect() {
    ++connectionAttempt;
    ++operation;
    get().log("Yêu cầu ngắt kết nối thiết bị.", "warning", "control");
    motorTransport.disconnect();
    set({
      connection: "disconnected",
      stale: true,
      stateConfirmed: false,
      pending: null,
      error: null,
    });
  },
  async command(command) {
    get().log(
      `Yêu cầu: ${commandLabel(command)}.`,
      command.type === "stop" ? "danger" : "info",
      "control",
    );
    if (get().connection !== "connected") {
      get().log("Lệnh bị từ chối: thiết bị chưa kết nối.", "warning");
      return false;
    }
    if (
      command.type !== "stop" &&
      (get().pending || get().stale || !get().stateConfirmed)
    ) {
      get().log(
        "Lệnh bị từ chối: đang chờ phản hồi hoặc dữ liệu chưa sẵn sàng.",
        "warning",
      );
      return false;
    }
    const currentOperation = ++operation;
    set({ pending: command.type, error: null });
    try {
      await motorTransport.send(command);
      if (currentOperation !== operation) return false;
      get().log(
        `Đã xác nhận: ${commandLabel(command)}.`,
        command.type === "stop" || command.type === "inject"
          ? "warning"
          : "success",
        "control",
      );
      return true;
    } catch (error) {
      if (currentOperation !== operation) return false;
      const message =
        error instanceof Error ? error.message : "Không thể thực hiện lệnh.";
      set({ error: message });
      get().log(message, "danger", "control");
      return false;
    } finally {
      if (currentOperation === operation) set({ pending: null });
    }
  },
  initialize() {
    if (detach) return () => {};
    detach = motorTransport.subscribe({
      onReading(reading) {
        const state = get();
        if (state.reading && reading.sequence > state.reading.sequence + 1)
          state.log(
            `Thiếu ${reading.sequence - state.reading.sequence - 1} mẫu trong luồng dữ liệu.`,
            "warning",
            "sensor",
          );
        const severity = readingSeverity(reading, state.thresholds);
        if (severity !== lastSeverity) {
          if (severity === "danger")
            state.log(
              "Phát hiện lỗi cảm biến hoặc vượt ngưỡng nguy hiểm.",
              "danger",
              "sensor",
            );
          else if (severity === "warning")
            state.log("Thông số vượt ngưỡng cảnh báo.", "warning", "sensor");
          else if (lastSeverity !== "normal")
            state.log("Thông số trở về vùng bình thường.", "success", "sensor");
          lastSeverity = severity;
        }
        if (state.stale && state.lastReceivedAt)
          state.log("Đã nhận lại luồng dữ liệu.", "success");
        set({
          reading,
          stale: false,
          lastReceivedAt: Date.now(),
          history: [...state.history, reading]
            .filter((r) => r.timestamp >= reading.timestamp - 60_000)
            .slice(-240),
        });
      },
      onState(motor) {
        const previous = get().motor;
        if (previous.status !== motor.status)
          get().log(
            `Trạng thái động cơ: ${STATUS_LABELS[motor.status]}.`,
            motor.status === "fault" ? "danger" : "info",
          );
        set({ motor, stateConfirmed: true });
      },
      onConnection(connection) {
        const previous = get().connection;
        if (connection === previous && connection !== "connected") return;
        set({
          connection,
          ...(connection === "connected"
            ? { sessionStartedAt: Date.now(), error: null }
            : { stale: true, stateConfirmed: false, pending: null }),
        });
        if (connection === "connected")
          get().log(
            `Đã kết nối ${motorTransport.simulated ? "WebSocket mô phỏng" : "WebSocket thiết bị"}.`,
            "success",
          );
        if (connection === "disconnected") {
          ++operation;
          get().log(
            "Đã ngắt kết nối. Dữ liệu hiện tại không còn khả dụng.",
            "warning",
          );
        }
      },
      onEvent: (message, severity) => get().log(message, severity),
    });
    watchdog = setInterval(() => {
      const state = get();
      if (
        state.connection === "connected" &&
        state.lastReceivedAt &&
        Date.now() - state.lastReceivedAt > 2500 &&
        !state.stale
      ) {
        set({ stale: true });
        state.log(
          "Quá 2,5 giây không nhận mẫu: dữ liệu đã cũ.",
          "danger",
          "sensor",
        );
      }
    }, 500);
    void get().connect();
    return () => {
      ++connectionAttempt;
      if (watchdog) clearInterval(watchdog);
      watchdog = null;
      motorTransport.disconnect();
      detach?.();
      detach = null;
    };
  },
  toggleTheme() {
    const theme = get().theme === "dark" ? "light" : "dark";
    document.documentElement.dataset.theme = theme;
    try {
      localStorage.setItem("motor-theme", theme);
    } catch {
      /* Giao diện vẫn đổi khi trình duyệt chặn lưu cục bộ. */
    }
    set({ theme });
    get().log(
      `Chuyển sang giao diện ${theme === "dark" ? "tối" : "sáng"}.`,
      "info",
      "control",
    );
  },
  toggleSidebar() {
    set((s) => ({ sidebarCollapsed: !s.sidebarCollapsed }));
    get().log("Thu gọn / mở rộng thanh điều hướng.", "info", "control");
  },
  navigate(navigation) {
    set({
      navigation,
      ...(navigation === "settings" ? { settingsOpen: true } : {}),
    });
    get().log(
      `Mở ${{ dashboard: "Tổng quan", control: "Điều khiển", logs: "Nhật ký", charts: "Biểu đồ", settings: "Cài đặt" }[navigation]}.`,
      "info",
      "control",
    );
    if (navigation !== "settings")
      document
        .getElementById(navigation)
        ?.scrollIntoView({ behavior: "smooth", block: "start" });
  },
  setSettingsOpen(settingsOpen) {
    set({ settingsOpen });
    if (settingsOpen) get().log("Mở cài đặt hệ thống.", "info", "control");
  },
  saveThresholds(thresholds) {
    set({ thresholds, settingsOpen: false });
    get().log(
      "Đã cập nhật ngưỡng cảnh báo hiển thị; không thay đổi firmware.",
      "success",
      "control",
    );
  },
  clearError() {
    set({ error: null });
    get().log("Đã đóng thông báo lỗi.", "info", "control");
  },
}));
