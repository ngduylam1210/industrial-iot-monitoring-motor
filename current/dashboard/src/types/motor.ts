export type MotorStatus = "running" | "paused" | "stopped" | "fault";
export type ConnectionStatus = "disconnected" | "connecting" | "connected";
export type MotorMode = "manual" | "auto" | "test";
export type MotorDirection = "cw" | "ccw";
export type Severity = "info" | "success" | "warning" | "danger";
export type FaultKind = "overcurrent" | "overtemperature" | "sensor";
export type Navigation =
  | "dashboard"
  | "control"
  | "logs"
  | "charts"
  | "settings";

export interface SensorReading {
  timestamp: number;
  sequence: number;
  voltage: number | null;
  current: number | null;
  power: number | null;
  temperature: number | null;
  rpm: number | null;
  duty: number;
  simulated: boolean;
}

export interface MotorState {
  status: MotorStatus;
  mode: MotorMode;
  direction: MotorDirection;
  targetDuty: number;
  emergencyLatched: boolean;
  fault: FaultKind | null;
  startedAt: number | null;
}

export type MotorCommand =
  | { type: "start" | "pause" | "stop" | "reset" }
  | { type: "duty"; value: number }
  | { type: "direction"; value: MotorDirection }
  | { type: "mode"; value: MotorMode }
  | { type: "inject"; value: FaultKind };

export interface MotorEvent {
  id: string;
  timestamp: number;
  severity: Severity;
  source: "system" | "control" | "sensor";
  message: string;
}

export interface Thresholds {
  warningCurrent: number;
  dangerCurrent: number;
  warningTemperature: number;
  dangerTemperature: number;
}

export interface TransportHandlers {
  onReading: (reading: SensorReading) => void;
  onState: (state: MotorState) => void;
  onConnection: (status: ConnectionStatus) => void;
  onEvent: (message: string, severity: Severity) => void;
}

/** Giao diện dùng chung: thành phần React không phụ thuộc vào kiểu kết nối. */
export interface MotorTransport {
  readonly simulated: boolean;
  subscribe(handlers: TransportHandlers): () => void;
  connect(): Promise<void>;
  disconnect(): void;
  send(command: MotorCommand): Promise<MotorState>;
}

export const INITIAL_MOTOR: MotorState = {
  status: "stopped",
  mode: "manual",
  direction: "cw",
  targetDuty: 65,
  emergencyLatched: false,
  fault: null,
  startedAt: null,
};

/** Các ngưỡng dành cho bản mô phỏng; không ghi xuống firmware. */
export const DEFAULT_THRESHOLDS: Thresholds = {
  warningCurrent: 900,
  dangerCurrent: 1300,
  warningTemperature: 60,
  dangerTemperature: 75,
};

export const STATUS_LABELS: Record<MotorStatus, string> = {
  running: "ĐANG CHẠY",
  stopped: "ĐÃ DỪNG",
  paused: "TẠM DỪNG",
  fault: "LỖI",
};
export const MODE_LABELS: Record<MotorMode, string> = {
  manual: "Thủ công",
  auto: "Tự động",
  test: "Kiểm thử",
};
export const FAULT_LABELS: Record<FaultKind, string> = {
  overcurrent: "Quá dòng",
  overtemperature: "Quá nhiệt",
  sensor: "Mất cảm biến",
};
