"""
Script đọc và ghi dữ liệu từ STM32 USB Virtual COM Port ra file CSV.
Cài đặt pyserial trước khi chạy:
    pip install pyserial
"""
# ORG-001: locate the shared layout helper from any working directory.
from pathlib import Path as _LayoutPath
import sys as _layout_sys
_layout_root = next(p for p in _LayoutPath(__file__).resolve().parents
                    if (p / "project_state.yaml").is_file())
_layout_sys.path.insert(0, str(_layout_root / "current" / "tools"))
from project_layout import (data_directory as _data_directory,
                            model_directory as _model_directory,
                            raw_directory as _raw_directory,
                            resolve_data_path as _resolve_data,
                            resolve_model_path as _resolve_model)


import os
import sys
import time
import serial
import serial.tools.list_ports

# Đường dẫn thư mục lưu dữ liệu
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = str(_raw_directory() / "measurements")
os.makedirs(DATA_DIR, exist_ok=True)

def find_stm32_port():
    """Tự động tìm kiếm cổng COM của STM32 CDC."""
    ports = serial.tools.list_ports.comports()
    for port in ports:
        desc = (port.description or "").lower()
        hwid = (port.hwid or "").lower()
        if "stmicroelectronics" in desc or "virtual com" in desc or "0483:5740" in hwid:
            return port.device
    return None

def main():
    target_port = None
    if len(sys.argv) > 1:
        target_port = sys.argv[1]
    else:
        auto_port = find_stm32_port()
        if auto_port:
            print(f"[+] Tìm thấy thiết bị STM32 tại {auto_port}")
            target_port = auto_port
        else:
            print("[-] Không tự động dò được cổng STM32. Các cổng COM đang có:")
            for p in serial.tools.list_ports.comports():
                print(f"    - {p.device}: {p.description}")
            target_port = input("Nhập tên cổng COM (ví dụ COM3, COM5): ").strip().upper()

    print(f"[i] Đang kết nối tới {target_port}...")
    try:
        ser = serial.Serial(target_port, 115200, timeout=1.0)
        # Gửi lệnh START kích hoạt STM32 phát dữ liệu
        ser.write(b"START\n")
        ser.flush()
    except Exception as e:
        print(f"[!] Không thể mở {target_port}: {e}")
        return

    csv_filename = os.path.join(DATA_DIR, f"motor_log_{int(time.time())}.csv")
    print(f"[+] Mở kết nối thành công! Đang ghi dữ liệu vào '{csv_filename}'")
    print("    Định dạng: ms, mV, mA, mW, rpm")
    print("    [!] Lưu ý: STM32 chỉ phát dữ liệu khi động cơ đang chạy và đã ổn định (>2s).")
    print("    Nhấn Ctrl+C để dừng lại.\n")

    count = 0
    with open(csv_filename, "w", encoding="utf-8") as f:
        # Ghi header CSV
        f.write("ms,mV,mA,mW,rpm\n")
        f.flush()

        try:
            while True:
                line = ser.readline().decode(errors="ignore").strip()
                if not line:
                    continue
                parts = line.split(",")
                if len(parts) == 5:
                    f.write(line + "\n")
                    f.flush()
                    count += 1
                    # In cập nhật ra console
                    ms, mv, ma, mw, rpm = parts
                    print(f"[{count:04d}] Time: {ms:>7}ms | V: {float(mv)/1000:>5.2f}V | I: {ma:>5}mA | P: {mw:>5}mW | RPM: {rpm:>4}", end="\r")
                else:
                    if "[FAULT]" in line:
                        print(f"\n\n[🛑 CẢNH BÁO KHÓA DỪNG HẲN] {line}")
                        print("    -> Vẫn kẹt tải sau khi thử lại -> Motor đã bị khóa ngắt hẳn an toàn!")
                        print("    -> Nhấn nút PB12 trên kit STM32 để Reset khôi phục.\n")
                    elif "[WARN]" in line:
                        print(f"\n[⚠️ CẢNH BÁO KẸT TẢI] {line}")
                        print("    -> Động cơ tạm dừng 2 giây, sau đó sẽ tự động chạy lại để kiểm tra tải...\n")
                    elif "[INFO]" in line:
                        print(f"[ℹ️ TRẠNG THÁI] {line}")
                    else:
                        print(f"RAW: {line}")
        except KeyboardInterrupt:
            print(f"\n[+] Đã dừng thu thập. Tổng số dòng ghi nhận: {count}")
        finally:
            try:
                # Gửi lệnh STOP để tắt truyền dữ liệu trên STM32
                ser.write(b"STOP\n")
                ser.flush()
            except Exception:
                pass
            ser.close()

if __name__ == "__main__":
    main()
