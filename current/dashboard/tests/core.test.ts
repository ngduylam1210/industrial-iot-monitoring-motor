import { describe, it } from "node:test";
import assert from "node:assert/strict";
import { MockMotorAPI } from "../src/mock/mockMotorAPI.ts";
import {
  isMotorState,
  isSensorReading,
} from "../src/services/webSocketMotorAPI.ts";
import {
  INITIAL_MOTOR,
  type SensorReading,
  type TransportHandlers,
} from "../src/types/motor.ts";

const quiet: TransportHandlers = {
  onReading() {},
  onState() {},
  onConnection() {},
  onEvent() {},
};

describe("Hợp đồng dữ liệu thiết bị", () => {
  const reading: SensorReading = {
    timestamp: 123456,
    sequence: 1,
    voltage: 12,
    current: 100,
    power: 1.2,
    rpm: 145,
    temperature: null,
    duty: 65,
    simulated: false,
  };
  it("chấp nhận thiếu cảm biến nhiệt độ bằng null", () =>
    assert.equal(isSensorReading(reading), true));
  it("giữ lỗi cảm biến bằng null, không biến thành số 0", () =>
    assert.equal(
      isSensorReading({ ...reading, current: null, power: null }),
      true,
    ));
  it("loại số không hữu hạn và trường bị thiếu", () => {
    assert.equal(isSensorReading({ ...reading, current: Infinity }), false);
    assert.equal(isSensorReading({ ...reading, voltage: NaN }), false);
    assert.equal(isSensorReading({ timestamp: 123, duty: 20 }), false);
  });
  it("loại PWM ngoài dải và số thứ tự không nguyên", () => {
    assert.equal(isSensorReading({ ...reading, duty: 101 }), false);
    assert.equal(isSensorReading({ ...reading, sequence: 1.5 }), false);
  });
  it("xác thực trạng thái và mức PWM trước khi cập nhật giao diện", () => {
    assert.equal(isMotorState(INITIAL_MOTOR), true);
    assert.equal(isMotorState({ ...INITIAL_MOTOR, status: "unknown" }), false);
    assert.equal(isMotorState({ ...INITIAL_MOTOR, targetDuty: -1 }), false);
  });
});

describe(
  "Vận hành và ưu tiên dừng khẩn của bộ mô phỏng",
  { concurrency: true },
  () => {
    it("không tự chạy sau khi kết nối; hai người đăng ký nhận cùng số thứ tự mẫu", async () => {
      const api = new MockMotorAPI();
      const first: SensorReading[] = [],
        second: SensorReading[] = [];
      let state = INITIAL_MOTOR;
      api.subscribe({
        ...quiet,
        onReading: (r) => first.push(r),
        onState: (s) => {
          state = s;
        },
      });
      api.subscribe({ ...quiet, onReading: (r) => second.push(r) });
      try {
        await api.connect();
        assert.equal(state.status, "stopped");
        assert.equal(first[0].duty, 0);
        assert.equal(first[0].sequence, second[0].sequence);
      } finally {
        api.disconnect();
      }
    });
    it("khởi động, tạm dừng và tiếp tục đúng trạng thái", async () => {
      const api = new MockMotorAPI();
      api.subscribe(quiet);
      try {
        await api.connect();
        assert.equal((await api.send({ type: "start" })).status, "running");
        assert.equal((await api.send({ type: "pause" })).status, "paused");
        assert.equal((await api.send({ type: "start" })).status, "running");
      } finally {
        api.disconnect();
      }
    });
    it("dừng khẩn hủy khởi động đang chờ, khóa chạy lại đến khi đặt lại", async () => {
      const api = new MockMotorAPI();
      api.subscribe(quiet);
      try {
        await api.connect();
        const start = api.send({ type: "start" });
        const rejection = assert.rejects(start, /hủy/);
        const stop = await api.send({ type: "stop" });
        assert.equal(stop.status, "stopped");
        assert.equal(stop.emergencyLatched, true);
        await rejection;
        await assert.rejects(api.send({ type: "start" }), /đặt lại/);
        assert.equal(
          (await api.send({ type: "reset" })).emergencyLatched,
          false,
        );
        assert.equal((await api.send({ type: "start" })).status, "running");
      } finally {
        api.disconnect();
      }
    });
    it("ngắt kết nối trong khi chờ lệnh không gây khởi động muộn", async () => {
      const api = new MockMotorAPI();
      let status = "";
      api.subscribe({
        ...quiet,
        onState: (state) => {
          status = state.status;
        },
      });
      await api.connect();
      const command = api.send({ type: "start" });
      const rejected = assert.rejects(command, /hủy/);
      api.disconnect();
      await rejected;
      assert.equal(status, "stopped");
    });
    it("hủy kết nối đang mở không tạo bộ đếm mẫu chạy nền", async () => {
      const api = new MockMotorAPI();
      let samples = 0;
      api.subscribe({ ...quiet, onReading: () => samples++ });
      const connecting = api.connect();
      api.disconnect();
      await connecting;
      assert.equal(samples, 0);
    });
    it("không cho đổi chiều khi đang chạy", async () => {
      const api = new MockMotorAPI();
      api.subscribe(quiet);
      try {
        await api.connect();
        await api.send({ type: "start" });
        await assert.rejects(
          api.send({ type: "direction", value: "ccw" }),
          /Dừng/,
        );
        await api.send({ type: "pause" });
        assert.equal(
          (await api.send({ type: "direction", value: "ccw" })).direction,
          "ccw",
        );
      } finally {
        api.disconnect();
      }
    });
    it("giới hạn PWM và từ chối khởi động ở 0%", async () => {
      const api = new MockMotorAPI();
      api.subscribe(quiet);
      try {
        await api.connect();
        assert.equal(
          (await api.send({ type: "duty", value: 200 })).targetDuty,
          100,
        );
        assert.equal(
          (await api.send({ type: "duty", value: -2 })).targetDuty,
          0,
        );
        await assert.rejects(
          api.send({ type: "duty", value: NaN }),
          /không hợp lệ/,
        );
        await assert.rejects(api.send({ type: "start" }), /lớn hơn 0/);
      } finally {
        api.disconnect();
      }
    });
    it("chế độ tự động khóa chỉnh PWM thủ công", async () => {
      const api = new MockMotorAPI();
      api.subscribe(quiet);
      try {
        await api.connect();
        await api.send({ type: "mode", value: "auto" });
        await assert.rejects(api.send({ type: "duty", value: 70 }), /Thủ công/);
      } finally {
        api.disconnect();
      }
    });
    it("lỗi mô phỏng khóa động cơ; đặt lại không tự khởi động", async () => {
      const api = new MockMotorAPI();
      let last: SensorReading | null = null;
      api.subscribe({
        ...quiet,
        onReading: (r) => {
          last = r;
        },
      });
      try {
        await api.connect();
        await api.send({ type: "mode", value: "test" });
        await api.send({ type: "start" });
        const fault = await api.send({ type: "inject", value: "sensor" });
        assert.equal(fault.status, "fault");
        assert.equal(fault.emergencyLatched, true);
        assert.equal((last as SensorReading | null)?.current, null);
        assert.equal((last as SensorReading | null)?.voltage, null);
        const reset = await api.send({ type: "reset" });
        assert.equal(reset.status, "stopped");
        assert.equal(reset.fault, null);
      } finally {
        api.disconnect();
      }
    });
    it("tạo lỗi chỉ được phép ở chế độ kiểm thử đang chạy", async () => {
      const api = new MockMotorAPI();
      api.subscribe(quiet);
      try {
        await api.connect();
        await assert.rejects(
          api.send({ type: "inject", value: "overcurrent" }),
          /Kiểm thử/,
        );
      } finally {
        api.disconnect();
      }
    });
  },
);
