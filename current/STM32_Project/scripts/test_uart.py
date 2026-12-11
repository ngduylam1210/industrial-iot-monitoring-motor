import sys
import time
import serial
import serial.tools.list_ports

# Đảm bảo in tiếng Việt không bị lỗi charmap trên terminal Windows
if sys.stdout.encoding != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

# ============ LIỆT KÊ CỔNG COM ============
print("=== CÁC CỔNG COM CÓ SẴN TRÊN MÁY TÍNH ===")
ports = list(serial.tools.list_ports.comports())
if not ports:
    print("  [CẢNH BÁO] Không tìm thấy bất kỳ cổng COM nào!")
else:
    for p in ports:
        print(f"  {p.device}: {p.description}")

# ============ CẤU HÌNH KẾT NỐI ============
PORT = 'COM8'  # Cổng COM mặc định cần kết nối
BAUD = 115200

# Tự động gợi ý nếu người dùng chưa đổi cổng COM
available_devices = [p.device for p in ports]
if PORT not in available_devices:
    print(f"\n[!] CẢNH BÁO: Cổng '{PORT}' KHÔNG TỒN TẠI trong hệ thống!")
    print("    Danh sách các cổng đang có:", available_devices)
    print("    -> Vui lòng kiểm tra cáp USB nối từ Board STM32/CH32 vào PC.")
    print("    -> Nếu đã cắm, hãy kiểm tra Device Manager xem đã nhận Driver chưa.\n")

try:
    ser = serial.Serial(PORT, BAUD, timeout=1)
    print(f"\n=== ĐÃ KẾT NỐI {PORT} @ {BAUD} ===")
    print("Đang đọc dữ liệu Telemetry... (Nhấn Ctrl+C để dừng)\n")
    
    count = 0
    t_start = time.time()
    
    while True:
        line = ser.readline().decode('utf-8', errors='ignore').strip()
        if line:
            count += 1
            elapsed = time.time() - t_start
            
            # Phân tách 6 trường dữ liệu chuẩn: timestamp,rpm,current_mA,voltage_V,power_mW,pwm
            parts = line.split(',')
            if len(parts) == 6:
                ts, rpm, curr, volt, pwr, pwm = parts
                print(f"[{elapsed:5.1f}s | #{count:4d}] RPM: {float(rpm):6.1f} | I: {float(curr):6.1f}mA | V: {float(volt):5.2f}V | P: {float(pwr):6.1f}mW | PWM: {pwm}")
            else:
                # In dòng thô nếu chưa đủ 6 trường
                print(f"[{elapsed:5.1f}s | #{count:4d}] {line}")
    
except serial.SerialException as e:
    print(f"\nLỖI KẾT NỐI: {e}")
    print("\nChecklist kiểm tra:")
    print("  1. Board đã cắm cáp USB vào máy tính chưa? (Đèn LED trên board có sáng không?)")
    print("  2. Cáp USB có phải là cáp truyền dữ liệu (data) hay chỉ là cáp sạc?")
    print("  3. Đã nạp code phát UART / USB CDC vào STM32 chưa?")
    print("  4. Kiểm tra Device Manager -> Ports (COM & LPT) để lấy đúng tên cổng COM (ví dụ COM4, COM5...).")
    
except KeyboardInterrupt:
    print(f"\n=== DỪNG ĐỌC DỮ LIỆU ===")
    print(f"Tổng số mẫu nhận được: {count}")
    if count > 0:
        elapsed = time.time() - t_start
        print(f"Thời gian chạy: {elapsed:.2f} s")
        print(f"Tần số lấy mẫu thực tế: {count/elapsed:.2f} Hz (Mục tiêu: 10 Hz)")
finally:
    if 'ser' in locals() and ser.is_open:
        ser.close()