import {
  INITIAL_MOTOR,
  type MotorCommand,
  type MotorState,
  type MotorTransport,
  type TransportHandlers,
} from "../types/motor.ts";

export class MockMotorAPI implements MotorTransport {
  readonly simulated = true;
  private handlers = new Set<TransportHandlers>();
  private timer: ReturnType<typeof setInterval> | null = null;
  private generation = 0;
  private connected = false;
  private state: MotorState = { ...INITIAL_MOTOR };
  private sequence = 0;
  private temperature = 29.2;
  private rpm = 0;
  private current = 0;

  subscribe(handlers: TransportHandlers) {
    this.handlers.add(handlers);
    return () => {
      this.handlers.delete(handlers);
    };
  }
  private publishState() {
    this.handlers.forEach((h) => h.onState({ ...this.state }));
  }

  async connect() {
    if (this.connected) return;
    const generation = ++this.generation;
    this.handlers.forEach((h) => h.onConnection("connecting"));
    await new Promise((resolve) => setTimeout(resolve, 850));
    if (generation !== this.generation) return;
    this.connected = true;
    this.handlers.forEach((h) => h.onConnection("connected"));
    this.publishState();
    this.tick();
    this.timer = setInterval(() => this.tick(), 300);
  }

  disconnect() {
    ++this.generation;
    this.connected = false;
    if (this.timer) clearInterval(this.timer);
    this.timer = null;
    this.state = {
      ...this.state,
      status: this.state.fault ? "fault" : "stopped",
      startedAt: null,
    };
    this.rpm = 0;
    this.current = 0;
    this.publishState();
    this.handlers.forEach((h) => h.onConnection("disconnected"));
  }

  async send(command: MotorCommand): Promise<MotorState> {
    if (!this.connected) throw new Error("Thiết bị chưa kết nối.");
    // Dừng khẩn vô hiệu hóa lệnh đang chờ, không chờ độ trễ mô phỏng.
    if (command.type === "stop") {
      ++this.generation;
      this.state = {
        ...this.state,
        status: "stopped",
        emergencyLatched: true,
        startedAt: null,
      };
      this.rpm = 0;
      this.current = 0;
      this.publishState();
      this.tick();
      return { ...this.state };
    }
    const generation = this.generation;
    await new Promise((resolve) => setTimeout(resolve, 170));
    if (!this.connected || generation !== this.generation)
      throw new Error("Lệnh đã hủy do dừng khẩn hoặc mất kết nối.");
    if (this.state.emergencyLatched && command.type !== "reset")
      throw new Error("Khởi động đã khóa; cần đặt lại hệ thống.");
    switch (command.type) {
      case "start":
        if (this.state.emergencyLatched || this.state.fault)
          throw new Error("Cần đặt lại hệ thống trước khi khởi động.");
        if (this.state.targetDuty === 0)
          throw new Error("Đặt PWM lớn hơn 0% để khởi động.");
        this.state.status = "running";
        this.state.startedAt = Date.now();
        break;
      case "pause":
        if (this.state.status !== "running")
          throw new Error("Chỉ tạm dừng khi động cơ đang chạy.");
        this.state.status = "paused";
        this.state.startedAt = null;
        break;
      case "reset":
        if (this.state.status === "running")
          throw new Error("Tạm dừng hoặc dừng động cơ trước khi đặt lại.");
        this.state = {
          ...INITIAL_MOTOR,
          mode: this.state.mode,
          direction: this.state.direction,
          targetDuty: this.state.targetDuty,
        };
        this.temperature = 29.2;
        this.current = 0;
        this.rpm = 0;
        break;
      case "duty":
        if (!Number.isFinite(command.value))
          throw new Error("Giá trị PWM không hợp lệ.");
        if (this.state.mode === "auto")
          throw new Error("Chuyển sang Thủ công để chỉnh PWM.");
        this.state.targetDuty = Math.max(
          0,
          Math.min(100, Math.round(command.value)),
        );
        break;
      case "direction":
        if (this.state.status === "running")
          throw new Error("Dừng hoặc tạm dừng trước khi đổi chiều.");
        this.state.direction = command.value;
        break;
      case "mode":
        if (this.state.status === "running")
          throw new Error("Dừng hoặc tạm dừng trước khi đổi chế độ.");
        this.state.mode = command.value;
        break;
      case "inject":
        if (this.state.mode !== "test" || this.state.status !== "running")
          throw new Error("Chạy động cơ ở chế độ Kiểm thử để tạo lỗi.");
        this.state.fault = command.value;
        this.state.status = "fault";
        this.state.emergencyLatched = true;
        this.state.startedAt = null;
        if (command.value === "overtemperature") this.temperature = 78;
        if (command.value === "overcurrent") this.current = 1450;
        break;
    }
    this.publishState();
    this.tick();
    return { ...this.state };
  }

  private tick() {
    if (!this.connected) return;
    const now = Date.now();
    const running = this.state.status === "running";
    const modulation =
      this.state.mode === "auto" ? Math.sin(now / 4000) * 8 : 0;
    const duty = running
      ? Math.max(0, Math.min(100, this.state.targetDuty + modulation))
      : 0;
    const targetRpm = (152 * duty) / 100;
    this.rpm += (targetRpm - this.rpm) * 0.34;
    const ripple = Math.sin(now / 1200) * 6 + (Math.random() - 0.5) * 5;
    if (this.state.fault !== "overcurrent")
      this.current = running
        ? Math.max(0, 54 + duty * 2.2 + ripple)
        : Math.max(0, this.current * 0.65);
    if (this.state.fault !== "overtemperature")
      this.temperature +=
        ((running ? 31 + duty * 0.12 : 29.2) - this.temperature) * 0.009;
    const voltage =
      12.08 - this.current * 0.00022 + Math.sin(now / 1900) * 0.025;
    const lost = this.state.fault === "sensor";
    const sequence = ++this.sequence;
    this.handlers.forEach((h) =>
      h.onReading({
        timestamp: now,
        sequence,
        voltage: lost ? null : +voltage.toFixed(3),
        current: lost ? null : +this.current.toFixed(1),
        power: lost ? null : +((voltage * this.current) / 1000).toFixed(3),
        temperature: +this.temperature.toFixed(1),
        rpm: Math.round(this.rpm) * (this.state.direction === "cw" ? 1 : -1),
        duty: Math.round(duty),
        simulated: true,
      }),
    );
  }
}
