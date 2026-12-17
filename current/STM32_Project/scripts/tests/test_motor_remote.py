"""Run production remote control and PWM functions as ARM code with fake HAL.

Requires test-only unicorn; no USB, ST-Link or real motor is opened.
"""
from pathlib import Path
import os
import re
import subprocess

import pytest
pytest.importorskip("unicorn")
from test_stall_protection import Firmware, DEFAULT_BIN, SOURCE


@pytest.fixture(scope="module")
def compiled_remote():
    folder = SOURCE.parents[4] / "dashboard/.verification/remote-arm"
    folder.mkdir(parents=True, exist_ok=True)
    source = SOURCE.read_text(encoding="utf-8")
    defines = "\n".join(re.findall(r"^#define\s+\w+\s+[0-9][^\n]*", source, re.M))
    enums = "\n".join(re.findall(r"typedef enum\s*\{[^}]*\}\s*(?:FaultCode_t|StallState_t)\s*;", source))
    start = source.index("void Motor_Control(uint8_t dir, uint16_t duty) {")
    end = source.index("\n}\n", start) + 2
    harness = "#include <stdint.h>\n#include <stdio.h>\n" + defines + "\n" + enums + """
#define USBD_OK 0
#define TIM_CHANNEL_1 0
#define GPIO_PIN_RESET 0
#define GPIO_PIN_SET 1
#define motor_dir_GPIO_Port 0
#define motor_dir_Pin 0
#define htim2 0
#define __HAL_TIM_SET_COMPARE(timer, channel, value) test_compare = (value)
uint32_t test_tick, stops, test_compare, test_pin, motor_start_tick, stall_timer_start;
uint8_t ina219_ok, motor_state, motor_dir = 1, critical_flag, ai_alarm_flag, ml_enable;
float rpm, current_mA, voltage_V;
FaultCode_t current_fault;
StallState_t stall_state;
uint32_t HAL_GetTick(void) { return test_tick; }
uint32_t __get_PRIMASK(void) { return 0; }
void __disable_irq(void) {}
void __set_PRIMASK(uint32_t value) {}
void Motor_Stop(void) { stops++; test_compare = 0; test_pin = 0; }
void HAL_GPIO_WritePin(int port, int pin, int value) { test_pin = value; }
uint8_t CDC_Transmit_FS(uint8_t *data, uint16_t len) { return 0; }
"""
    harness += (SOURCE.parent.parent / "Inc/motor_remote.inc").read_text(encoding="utf-8")
    harness += "\n" + source[start:end] + """
void test_forward(void) { Motor_Control(1, 900); }
void test_reverse(void) { Motor_Control(0, 900); }
void test_full_reverse(void) { Motor_Control(0, PWM_DUTY_100); }
void test_half_forward(void) { Motor_Control(1, 1800); }
void test_half_reverse(void) { Motor_Control(0, 1800); }
void test_three_quarters_forward(void) { Motor_Control(1, 2700); }
void test_three_quarters_reverse(void) { Motor_Control(0, 2700); }
void test_full_forward(void) { Motor_Control(1, PWM_DUTY_100); }
void test_overrange(void) { Motor_Control(1, 65535); }
void test_zero_reverse(void) { Motor_Control(0, 0); }
"""
    cfile, linker = folder / "remote.c", folder / "remote.ld"
    cfile.write_text(harness, encoding="utf-8")
    linker.write_text("SECTIONS { . = 0x10000; .text : { *(.text*) *(.rodata*) } .data : { *(.data*) } .bss : { *(.bss*) *(COMMON) } end = .; }")
    binary, elf = folder / "remote.bin", folder / "remote.elf"
    bindir = Path(os.environ.get("ARM_GCC_BIN", DEFAULT_BIN))
    subprocess.run([str(bindir / "arm-none-eabi-gcc.exe"), str(cfile), "-o", str(elf),
        "-mcpu=cortex-m3", "-mthumb", "-O0", "-nostartfiles", "--specs=nano.specs", "--specs=nosys.specs",
        "-T", str(linker), "-Wl,--entry=Motor_Remote_Poll"], check=True, capture_output=True)
    subprocess.run([str(bindir / "arm-none-eabi-objcopy.exe"), "-O", "binary", str(elf), str(binary)], check=True)
    result = subprocess.run([str(bindir / "arm-none-eabi-nm.exe"), "-S", str(elf)], check=True, capture_output=True, text=True)
    entries = [parts for line in result.stdout.splitlines() if len(parts := line.split()) == 4]
    return binary.read_bytes(), {p[3]: int(p[0], 16) for p in entries}, {p[3]: int(p[1], 16) for p in entries}


@pytest.fixture
def remote(compiled_remote):
    firmware = Firmware(compiled_remote)
    firmware.set("motor_state", 0)
    firmware.set("remote_last_seen", 3000)
    return firmware


def command(remote, operation, value=0, now=3000):
    remote.set("remote_op", operation)
    remote.set("remote_value", value)
    remote.set("remote_id", 123)
    remote.call("Motor_Remote_Poll", now)


def test_run_and_usb_watchdog(remote):
    command(remote, 1)
    assert remote.get("motor_state") == 1 and remote.get("remote_ack_ok") == 1
    remote.call("Motor_Remote_Poll", 6500)
    assert remote.get("motor_state") == 1
    remote.call("Motor_Remote_Poll", 6501)
    assert remote.get("motor_state") == 0 and remote.get("stops") == 1


@pytest.mark.parametrize("fault", ["critical_flag", "ai_alarm_flag"])
def test_run_never_clears_protection(remote, fault):
    remote.set(fault, 1)
    command(remote, 1)
    assert remote.get("motor_state") == 0 and remote.get("remote_ack_ok") == 0
    assert remote.get(fault) == 1


def test_halt_cancels_retry_without_resetting_fault(remote):
    remote.set("stall_state", 1)
    remote.set("current_fault", 4)
    remote.set("critical_flag", 1)
    command(remote, 2)
    assert remote.get("stall_state") == 3 and remote.get("current_fault") == 4
    assert remote.get("critical_flag") == 1 and remote.get("remote_ack_ok") == 1


@pytest.mark.parametrize("op,value", [(4, 0), (4, 1), (5, 0), (5, 1)] +
    [(3, value) for value in range(101) if value not in (0, 75, 100)])
def test_retired_remote_commands_are_rejected(remote, op, value):
    command(remote, op, value)
    assert remote.get("remote_ack_ok") == 0
    assert remote.get("motor_state") == 0 and remote.get("motor_dir") == 1
    assert remote.get("remote_pwm") == 100 and remote.get("ml_enable") == 0


def test_zero_pwm_stops_and_blocks_run(remote):
    command(remote, 1)
    command(remote, 3, 0, 3100)
    assert remote.get("motor_state") == 0
    command(remote, 1, now=3200)
    assert remote.get("remote_ack_ok") == 0 and remote.get("motor_state") == 0


def test_reverse_request_coasts_and_zero_coasts(remote):
    remote.call("test_forward", 3000)
    assert remote.get("test_compare") == 900 and remote.get("test_pin") == 0
    remote.call("test_reverse", 3100)
    assert remote.get("test_compare") == 0 and remote.get("test_pin") == 0
    remote.call("test_full_reverse", 3200)
    assert remote.get("test_compare") == 0 and remote.get("test_pin") == 0
    remote.call("test_zero_reverse", 3300)
    assert remote.get("test_compare") == 0 and remote.get("test_pin") == 0


@pytest.mark.parametrize("entry,compare,pin", [
    ("test_half_forward", 1800, 0), ("test_half_reverse", 0, 0),
    ("test_three_quarters_forward", 2700, 0), ("test_three_quarters_reverse", 0, 0),
    ("test_full_forward", 3600, 0), ("test_overrange", 3600, 0),
])
def test_presets_at_both_driver_inputs(remote, entry, compare, pin):
    remote.call(entry, 3000)
    assert remote.get("test_compare") == compare
    assert remote.get("test_pin") == pin


def test_retired_ml_command_preserves_latched_fault(remote):
    remote.set("critical_flag", 1)
    remote.set("current_fault", 4)
    remote.set("ai_alarm_flag", 1)
    command(remote, 5, 1)
    assert remote.get("remote_ack_ok") == 0 and remote.get("ml_enable") == 0
    assert remote.get("critical_flag") == 1 and remote.get("current_fault") == 4
    assert remote.get("ai_alarm_flag") == 1 and remote.get("motor_state") == 0
