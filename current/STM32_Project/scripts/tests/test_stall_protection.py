"""Execute production C protection functions as ARM instructions with mocked HAL.

Test-only dependency: unicorn. Set ARM_GCC_BIN if CubeIDE is elsewhere.
No COM port, ST-Link or real motor is opened by these tests.
"""
import os
from pathlib import Path
import re
import struct
import subprocess

import pytest
unicorn = pytest.importorskip('unicorn', reason='ARM behavior tests require the test-only unicorn package')
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB
from unicorn.arm_const import UC_ARM_REG_SP, UC_ARM_REG_LR, UC_ARM_REG_PC

PROJECT = Path(__file__).resolve().parents[2]
SOURCE = PROJECT / 'motor/Core/Src/main.c'
DEFAULT_BIN = Path('C:/ST/STM32CubeIDE_2.2.0/STM32CubeIDE/plugins/com.st.stm32cube.ide.mcu.externaltools.gnu-tools-for-stm32.14.3.rel1.win32_1.0.100.202602081740/tools/bin')


def function(text, name):
    start = text.index(f'void {name}(void) {{')
    end = text.index('{', start) + 1
    depth = 1
    while depth:
        depth += (text[end] == '{') - (text[end] == '}')
        end += 1
    return text[start:end]


@pytest.fixture(scope='session')
def compiled(tmp_path_factory):
    folder = tmp_path_factory.mktemp('stall-arm')
    text = SOURCE.read_text(encoding='utf-8')
    defines = '\n'.join(re.findall(r'^#define\s+\w+\s+[0-9][^\n]*', text, re.M))
    enums = '\n'.join(re.findall(r'typedef enum\s*\{[^}]*\}\s*(?:FaultCode_t|StallState_t|AI_State_t)\s*;', text))
    # The AI state type name is unused in the harness; only Safety_Reset's constant is needed.
    harness = '''#include <stdint.h>
#include <stdio.h>
''' + defines + '\n' + enums + '''
#define AI_STATE_NORMAL 0
#define USBD_BUSY 1
uint32_t test_tick, stops, transmissions, tx_length;
char transmitted[100];
uint32_t motor_start_tick, stall_retry_tick, retry_eval_tick, retry_stable_tick;
uint32_t stall_timer_start, lowv_timer_start, ocur_timer_start;
uint8_t critical_flag, motor_state, ina219_ok, stall_retry_count;
uint8_t ai_alarm_flag, data_logging_enabled, ml_state_stream_enabled, warning_flag;
int ai_state;
float rpm, current_mA, voltage_V, power_mW;
FaultCode_t current_fault;
StallState_t stall_state;
uint32_t HAL_GetTick(void) { return test_tick; }
void Motor_Stop(void) { stops++; }
uint8_t CDC_Transmit_FS(uint8_t *data, uint16_t len) {
  transmissions++;
  tx_length = len;
  for (unsigned i=0; i<len && i<99; i++) transmitted[i] = data[i];
  return 0;
}
''' + '\n'.join(function(text, name) for name in ('Check_Protection', 'Safety_Reset', 'Send_Data'))
    cfile = folder / 'protection.c'
    cfile.write_text(harness, encoding='utf-8')
    linker = folder / 'test.ld'
    linker.write_text('SECTIONS { . = 0x10000; .text : { *(.text*) *(.rodata*) } .data : { *(.data*) } .bss : { *(.bss*) *(COMMON) } end = .; }')
    binary = folder / 'protection.bin'
    elf = folder / 'protection.elf'
    bindir = Path(os.environ.get('ARM_GCC_BIN', DEFAULT_BIN))
    subprocess.run([str(bindir / 'arm-none-eabi-gcc.exe'), str(cfile), '-o', str(elf), '-mcpu=cortex-m3', '-mthumb', '-O0', '-nostartfiles', '--specs=nano.specs', '--specs=nosys.specs', '-T', str(linker), '-Wl,--entry=Check_Protection'], check=True, capture_output=True, text=True)
    subprocess.run([str(bindir / 'arm-none-eabi-objcopy.exe'), '-O', 'binary', str(elf), str(binary)], check=True)
    result = subprocess.run([str(bindir / 'arm-none-eabi-nm.exe'), '-S', str(elf)], check=True, capture_output=True, text=True)
    entries = [parts for line in result.stdout.splitlines() if len(parts := line.split()) == 4]
    symbols = {parts[3]: int(parts[0], 16) for parts in entries}
    sizes = {parts[3]: int(parts[1], 16) for parts in entries}
    return binary.read_bytes(), symbols, sizes


class Firmware:
    def __init__(self, compiled):
        binary, self.symbols, self.sizes = compiled
        self.cpu = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
        self.cpu.mem_map(0x10000, 0x100000)
        self.cpu.mem_write(0x10000, binary)
        self.set('ina219_ok', 1, 'B')
        self.set('motor_state', 1, 'B')
        self.set('voltage_V', 12, 'f')
        self.set('current_mA', 1000, 'f')
        self.set('motor_start_tick', 100)

    def set(self, name, value, fmt='I'):
        if fmt == 'I' and self.sizes[name] == 1:
            fmt = 'B'
        self.cpu.mem_write(self.symbols[name], struct.pack('<' + fmt, value))

    def get(self, name, fmt='I'):
        if fmt == 'I' and self.sizes[name] == 1:
            fmt = 'B'
        return struct.unpack('<' + fmt, self.cpu.mem_read(self.symbols[name], struct.calcsize(fmt)))[0]

    def call(self, name, now):
        self.set('test_tick', now)
        self.cpu.reg_write(UC_ARM_REG_SP, 0x100000)
        self.cpu.reg_write(UC_ARM_REG_LR, 0xF0001)
        self.cpu.emu_start(self.symbols[name] | 1, 0xF0000, count=500000)
        assert self.cpu.reg_read(UC_ARM_REG_PC) == 0xF0000

    def check(self, now):
        self.call('Check_Protection', now)


@pytest.fixture
def fw(compiled):
    return Firmware(compiled)


def enter_wait(fw):
    fw.check(2000)
    fw.check(3999)
    assert fw.get('motor_state', 'B') == 1
    fw.check(4000)
    assert fw.get('stall_state') == 1 and fw.get('motor_state', 'B') == 0


def test_stall_needs_both_thresholds_and_continuous_two_seconds(fw):
    fw.set('current_mA', 999, 'f')
    fw.check(2000)
    fw.check(5000)
    assert fw.get('stall_state') == 0
    fw.set('current_mA', 1000, 'f')
    fw.set('rpm', -15, 'f')
    fw.check(5100)
    fw.check(8000)
    assert fw.get('stall_state') == 0
    fw.set('rpm', -14, 'f')
    fw.check(8100)
    fw.check(10099)
    assert fw.get('motor_state', 'B') == 1
    fw.check(10100)
    assert fw.get('stall_state') == 1


def test_transient_stall_recovery_restarts_confirmation(fw):
    fw.check(2000)
    fw.check(3900)
    fw.set('rpm', 50, 'f')
    fw.check(3950)
    fw.set('rpm', 0, 'f')
    fw.check(4000)
    fw.check(5999)
    assert fw.get('motor_state', 'B') == 1
    fw.check(6000)
    assert fw.get('motor_state', 'B') == 0


def test_startup_grace_and_tick_wrap(compiled):
    fw = Firmware(compiled)
    fw.check(1599)
    assert fw.get('stall_timer_start') == 0
    fw.check(1600)
    fw.check(3599)
    assert fw.get('motor_state', 'B') == 1
    fw.check(3600)
    assert fw.get('stall_state') == 1
    fw = Firmware(compiled)
    fw.set('motor_start_tick', 0xFFFFE000)
    fw.check(0xFFFFFF00)
    fw.check((0xFFFFFF00 + 1999) & 0xFFFFFFFF)
    assert fw.get('motor_state', 'B') == 1
    fw.check((0xFFFFFF00 + 2000) & 0xFFFFFFFF)
    assert fw.get('stall_state') == 1


def test_three_exact_retry_windows_then_latched_stop_and_reset(fw):
    enter_wait(fw)
    wait_start = 4000
    for attempt in range(1, 4):
        fw.check(wait_start + 1999)
        assert fw.get('motor_state', 'B') == 0
        fw.check(wait_start + 2000)
        assert fw.get('stall_retry_count', 'B') == attempt
        assert fw.get('stall_state') == 2 and fw.get('motor_state', 'B') == 1
        fw.check(wait_start + 3499)
        assert fw.get('stall_state') == 2
        fw.check(wait_start + 3500)
        assert fw.get('motor_state', 'B') == 0
        assert fw.get('stall_state') == (3 if attempt == 3 else 1)
        wait_start += 3500
    fw.check(wait_start + 100000)
    assert fw.get('stall_retry_count', 'B') == 3
    assert fw.get('critical_flag', 'B') == 1
    fw.call('Safety_Reset', wait_start + 100100)
    assert fw.get('stall_state') == 0 and fw.get('critical_flag', 'B') == 0
    assert fw.get('motor_state', 'B') == 0


@pytest.mark.parametrize('stable_ms,recovered', [(499, False), (500, True)])
def test_retry_requires_final_stable_recovery(fw, stable_ms, recovered):
    enter_wait(fw)
    fw.check(6000)
    fw.set('rpm', 15, 'f')
    fw.set('current_mA', 999, 'f')
    fw.check(7500 - stable_ms)
    fw.check(7500)
    assert fw.get('stall_state') == (0 if recovered else 1)
    assert fw.get('motor_state', 'B') == int(recovered)


def test_ai_alarm_needs_normal_clear_and_uses_same_retry_machine(fw):
    fw.set('current_mA', 300, 'f')
    fw.set('rpm', 100, 'f')
    fw.set('ai_alarm_flag', 1, 'B')
    enter_wait(fw)
    fw.check(6000)
    fw.check(6500)
    assert fw.get('retry_stable_tick') == 0
    fw.set('ai_alarm_flag', 0, 'B')
    fw.check(7000)
    fw.check(7500)
    assert fw.get('stall_state') == 0


@pytest.mark.parametrize('field,value,fmt,delay,fault', [
    ('ina219_ok', 0, 'B', 0, 1),
    ('current_mA', 1300, 'f', 500, 2),
    ('voltage_V', 8.4, 'f', 800, 3),
])
@pytest.mark.parametrize('retry', [False, True])
def test_higher_priority_faults_stop_before_stall_timeout(fw, field, value, fmt, delay, fault, retry):
    if retry:
        enter_wait(fw)
        fw.check(6000)
    fw.set(field, value, fmt)
    fw.check(6100)
    if delay:
        fw.check(6100 + delay - 1)
        assert fw.get('critical_flag', 'B') == 0
        fw.check(6100 + delay)
    assert fw.get('critical_flag', 'B') == 1
    assert fw.get('motor_state', 'B') == 0
    assert fw.get('current_fault') == fault


@pytest.mark.parametrize('monitor,retrying,send', [(1, 1, True), (0, 1, False), (1, 0, False), (0, 0, False)])
def test_retry_telemetry_bypasses_startup_filter_only_for_q(fw, monitor, retrying, send):
    fw.set('data_logging_enabled', 1, 'B')
    fw.set('ml_state_stream_enabled', monitor, 'B')
    fw.set('stall_state', 2 if retrying else 0)
    fw.set('motor_start_tick', 6000)
    fw.call('Send_Data', 6100)
    assert bool(fw.get('transmissions')) == send
    if send:
        output = bytes(fw.cpu.mem_read(fw.symbols['transmitted'], fw.get('tx_length'))).decode()
        assert len(output.strip().split(',')) == 5


@pytest.mark.parametrize('running,critical', [(0, 0), (1, 1)])
def test_retry_telemetry_does_not_send_measurements_when_stopped_or_locked(fw, running, critical):
    fw.set('data_logging_enabled', 1, 'B')
    fw.set('ml_state_stream_enabled', 1, 'B')
    fw.set('stall_state', 2)
    fw.set('motor_state', running, 'B')
    fw.set('critical_flag', critical, 'B')
    fw.call('Send_Data', 6100)
    if running:
        output = bytes(fw.cpu.mem_read(fw.symbols['transmitted'], fw.get('tx_length'))).decode()
        assert output.startswith('[FAULT]')
    else:
        assert fw.get('transmissions') == 0
