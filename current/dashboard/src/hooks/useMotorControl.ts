import { useMotorStore } from "../store/motorStore";

export function useMotorControl() {
  const motor = useMotorStore((s) => s.motor);
  const connection = useMotorStore((s) => s.connection);
  const pending = useMotorStore((s) => s.pending);
  const stale = useMotorStore((s) => s.stale);
  const stateConfirmed = useMotorStore((s) => s.stateConfirmed);
  const command = useMotorStore((s) => s.command);
  const ready = connection === "connected" && !stale && stateConfirmed;
  return {
    motor,
    connection,
    pending,
    command,
    ready,
    canStart:
      ready &&
      !pending &&
      motor.status !== "running" &&
      !motor.emergencyLatched &&
      !motor.fault &&
      motor.targetDuty > 0,
    canPause: ready && !pending && motor.status === "running",
    // Cho phép dừng khẩn trong lúc lệnh khởi động còn chờ ACK.
    canStop:
      connection === "connected" &&
      (motor.status === "running" ||
        motor.status === "paused" ||
        pending === "start"),
    canReset: ready && !pending && motor.status !== "running",
    canAdjust:
      ready && !pending && motor.mode !== "auto" && !motor.emergencyLatched,
    canConfigure:
      ready &&
      !pending &&
      motor.status !== "running" &&
      !motor.emergencyLatched,
  };
}
