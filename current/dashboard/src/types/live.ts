export interface LiveSample {
  ms: number;
  mV: number;
  mA: number;
  mW: number;
  rpm: number;
  received_at: string;
  session?: number;
  ml_enabled: boolean | null;
  alarm: string | null;
}
export interface LiveSnapshot {
  last_sample_at?: string | null;
  connection: "Connected" | "Reconnecting" | "Disconnected";
  port: string | null;
  detail: string;
  control_supported?: boolean;
  ml_control_supported?: boolean;
  ml_reason?: string | null;
  pwm?: number;
  output_pwm?: number;
  direction?: "cw" | "ccw";
  retry_state?: number;
  motor_running: boolean | null;
  fault: number | null;
  ml_enabled: boolean | null;
  quality: string;
  latest: LiveSample | null;
  history: LiveSample[];
  model: string;
  threshold: number;
  decision_function: number | null;
  consecutive: number;
  anomaly_seconds: number;
  confirmed: boolean;
  alarm: string | null;
  model_error: string | null;
}
export interface OperatorEvent {
  id: number;
  at: string;
  message: string;
  error: boolean;
}
