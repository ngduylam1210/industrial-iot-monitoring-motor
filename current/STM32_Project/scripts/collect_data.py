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
from datetime import datetime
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

def format_time(seconds):
    """Định dạng giây thành MM:SS."""
    m = int(seconds) // 60
    s = int(seconds) % 60
    return f"{m:02d}:{s:02d}"

def main():
    print("=" * 60)
    print("  HỆ THỐNG THU THẬP DỮ LIỆU ĐỘNG CƠ STM32 (10 Hz PIPELINE)")
    print("=" * 60)

    # 1. Tìm cổng COM
    target_port = sys.argv[1] if len(sys.argv) > 1 else find_stm32_port()
    
    if not target_port:
        print("[-] Không tìm thấy cổng STM32. Các cổng đang có:")
        for p in serial.tools.list_ports.comports():
            print(f"    - {p.device}: {p.description}")
        target_port = input("Nhập tên cổng COM (ví dụ COM8): ").strip().upper()

    # 2. Chọn kịch bản (Gán nhãn)
    print("\n--- CHỌN KỊCH BẢN THU THẬP ---")
    print("0. normal_no_load     (Không tải - Bình thường)")
    print("1. normal_light_load  (Tải nhẹ - Bình thường)")
    print("2. normal_medium_load (Tải vừa - Bình thường)")
    print("3. normal_heavy_load  (Tải nặng - Bình thường)")
    print("4. anomaly_stall      (Kẹt trục - Bất thường)")
    print("5. anomaly_overload   (Quá tải - Bất thường)")
    print("6. anomaly_misalign   (Lệch trục - Bất thường)")
    print("7. transition         (Chuyển tiếp tăng/giảm tải)")
    
    choice = input("Nhập số (0-7, mặc định 0): ").strip()
    if not choice:
        choice = '0'
    
    scenarios = {
        '0': ('normal_no_load', 0),
        '1': ('normal_light_load', 0),
        '2': ('normal_medium_load', 0),
        '3': ('normal_heavy_load', 0),
        '4': ('anomaly_stall', 1),
        '5': ('anomaly_overload', 1),
        '6': ('anomaly_misalign', 1),
        '7': ('transition', 0),
    }
    
    if choice not in scenarios:
        print("[!] Lựa chọn không hợp lệ.")
        return

    scenario_name, label = scenarios[choice]
    print(f"[+] Kịch bản: {scenario_name} (Nhãn ML: {label})")

    # 3. Chọn thời gian thu thập (Mặc định 900 giây = 15 phút)
    print("\n--- THỜI GIAN THU THẬP ---")
    dur_input = input("Nhập thời gian thu thập (giây, mặc định 900s = 15 phút): ").strip()
    try:
        duration_s = int(dur_input) if dur_input else 900
    except ValueError:
        print("[!] Thời gian không hợp lệ, sử dụng mặc định 900 giây.")
        duration_s = 900

    target_samples = duration_s * 10  # Tốc độ lấy mẫu 10 Hz
    print(f"[+] Thời gian: {duration_s} giây ({format_time(duration_s)}) | Dự kiến: ~{target_samples} mẫu")

    # 4. Kết nối cổng COM
    try:
        ser = serial.Serial(target_port, 115200, timeout=1.0)
        print(f"[+] Đã kết nối thành công {target_port}")
        # Gửi lệnh START kích hoạt STM32 phát dữ liệu
        ser.write(b"START\n")
        ser.flush()
    except Exception as e:
        print(f"[!] Không thể mở {target_port}: {e}")
        return

    # 5. Tạo file CSV riêng biệt với ngày giờ chi tiết
    time_str = datetime.now().strftime("%Y%m%d_%H%M%S")
    csv_filename = os.path.join(DATA_DIR, f"dataset_{scenario_name}_{time_str}.csv")
    print(f"[+] File CSV riêng biệt: {csv_filename}")
    print("    [!] Lưu ý: STM32 chỉ phát dữ liệu khi motor đang chạy và đã ổn định (>2s).")
    print("    Bật motor trên kit (PB12). Nhấn Ctrl+C nếu muốn dừng sớm.\n")

    count = 0
    start_time = None

    with open(csv_filename, "w", encoding="utf-8") as f:
        # Header CSV
        f.write("ms,mV,mA,mW,rpm,label,scenario\n")
        f.flush()

        try:
            while True:
                line = ser.readline().decode(errors="ignore").strip()
                if not line:
                    continue
                
                parts = line.split(",")
                if len(parts) == 5:
                    if start_time is None:
                        start_time = time.time()
                        print("[+] Nhận được dữ liệu đầu tiên! Bắt đầu đếm thời gian...\n")

                    # Ghi dữ liệu + nhãn
                    f.write(f"{line},{label},{scenario_name}\n")
                    f.flush()
                    count += 1
                    
                    elapsed = time.time() - start_time
                    percent = min(100.0, (elapsed / duration_s) * 100.0)
                    
                    ms, mv, ma, mw, rpm = parts
                    v_flt = float(mv) / 1000.0 if mv.isdigit() else 0.0
                    
                    status_line = (f"[{count:05d}/{target_samples}] "
                                   f"[{format_time(elapsed)}/{format_time(duration_s)}] "
                                   f"({percent:5.1f}%) | "
                                   f"V: {v_flt:5.2f}V | "
                                   f"I: {ma:>4}mA | "
                                   f"P: {mw:>5}mW | "
                                   f"RPM: {rpm:>4}")
                    print(status_line, end="\r")

                    # Kiểm tra kết thúc thời gian định trước
                    if elapsed >= duration_s:
                        print(f"\n\n[+] ĐÃ HOÀN THÀNH ĐỦ THỜI GIAN THU THẬP: {duration_s}s ({format_time(duration_s)})!")
                        break
                else:
                    if "[FAULT]" in line:
                        print(f"\n\n[CẢNH BÁO KHÓA DỪNG HẲN TỪ STM32] {line}")
                        print("    -> Vẫn kẹt tải sau khi thử lại -> Motor đã bị khóa ngắt hẳn an toàn!")
                        print("    -> Nhấn nút PB12 trên kit STM32 (hoặc gửi lệnh 'R') để Reset khôi phục.\n")
                    elif "[WARN]" in line:
                        print(f"\n[CẢNH BÁO KẸT TẢI] {line}")
                        print("    -> Động cơ tạm dừng 2 giây, sau đó sẽ tự động chạy lại để kiểm tra tải...\n")
                    elif "[INFO]" in line:
                        print(f"[TRẠNG THÁI] {line}")
                    else:
                        print(f"RAW: {line}")
        except KeyboardInterrupt:
            print(f"\n\n[!] Người dùng nhấn Ctrl+C để dừng thu thập sớm.")
        finally:
            try:
                # Gửi lệnh STOP để tắt truyền dữ liệu trên STM32
                ser.write(b"STOP\n")
                ser.flush()
            except Exception:
                pass
            ser.close()

    print("=" * 60)
    print(f"[+] KẾT QUẢ THU THẬP:")
    print(f"    - Kịch bản: {scenario_name} (Nhãn: {label})")
    print(f"    - Tổng số mẫu đã lưu: {count} dòng")
    print(f"    - Đường dẫn file: {csv_filename}")
    print("=" * 60)

if __name__ == "__main__":
    main()