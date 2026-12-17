> ORG-001, 2026-11-15: Hướng dẫn tham chiếu lịch sử. Firmware hiện ở
> `../STM32_Project/motor/`; CSV thực tế dùng `ms,mV,mA,mW,rpm` qua USB CDC.
> Tài liệu bên dưới còn ghi PA1 cho DIR, trong khi `.ioc`/`main.h` hiện cấu hình
> PB0; cần đối chiếu dây thật. Không dùng bảng cũ làm bằng chứng xác nhận phần cứng.

# Hướng Dẫn & Giao Thức Debug Hệ Thống (STM32 + ML)
> **Tài liệu tham chiếu chuẩn cho mọi phiên debug dự án Industrial Equipment Monitoring & Anomaly Detection**  
> *Được tải và kiểm tra trước khi tiến hành chẩn đoán lỗi phần cứng, firmware STM32 hoặc pipeline dữ liệu Machine Learning.*

---

## 1. Bối Cảnh Hệ Thống & Cấu Hình Phần Cứng

| Thành phần | Chi tiết kỹ thuật | Giao tiếp / Chân kết nối | Thông số kiểm định |
|---|---|---|---|
| **MCU** | STM32F103C8T6 (ARM Cortex-M3, 72 MHz) | SWD / USART1 | Clock APB1: 36 MHz, APB2: 72 MHz |
| **USB-UART Bridge** | CH32F103 onboard (USB CDC) | PA9 (TX), PA10 (RX) | Baudrate: `115200 bps`, 8N1 |
| **Động cơ DC** | GA25-370-1260-EN (12V DC) | Trục ra qua hộp số | Tỉ số truyền: `45:1` |
| **Encoder** | 2 kênh Hall A-B (tích hợp đuôi động cơ) | PA6 (TIM3_CH1), PA7 (TIM3_CH2) | 11 PPR motor -> Mode TI12 (x4) = **1980 xung/vòng trục ra** |
| **Driver Động cơ** | DRV8871 (H-Bridge dòng đỉnh 3.6A) | IN1: PA0 (TIM2_CH1 PWM)<br>IN2: PA1 (GPIO Output DIR) | PWM target: **20 kHz** (ARR=3599, PSC=0 @ 72MHz) |
| **Cảm biến dòng/áp** | INA219 (High-side Current/Power Monitor) | I2C1: PB6 (SCL), PB7 (SDA) | $R_{shunt} = 0.1\ \Omega$, $I_{max} \approx 1.3\text{A}$, Địa chỉ: `0x40` |
| **Màn hình** | LCD 16x2 + Module I2C PCF8574 | I2C1: PB6 (SCL), PB7 (SDA) | Địa chỉ I2C: `0x27` hoặc `0x3F` |
| **Nguồn cấp** | 12V DC công nghiệp | Cấp motor qua DRV8871 + INA219 | Logic 5V/3.3V cấp qua LDO trên board |

---

## 2. Định Dạng Chuẩn Dữ Liệu UART Telemetry (10 Hz / 100 ms)

Chuỗi dữ liệu được STM32 gửi lên PC qua USART1 định kỳ **100 ms (10 Hz)** theo định dạng chuẩn CSV phân cách bằng dấu phẩy:

```text
timestamp,rpm,current_mA,voltage_V,power_mW,pwm\r\n
```

### Ý nghĩa & Đơn vị trường dữ liệu:
1. `timestamp`: Thời gian hệ thống của STM32 từ lúc khởi động (`HAL_GetTick()`), đơn vị **mili-giây (ms)**.
2. `rpm`: Tốc độ quay của trục ra hộp số, đơn vị **vòng/phút (RPM)** (kiểu float/int, tính từ xung Encoder qua cửa sổ 100 ms).
3. `current_mA`: Dòng điện tiêu thụ đo bởi INA219, đơn vị **mili-ampe (mA)**.
4. `voltage_V`: Điện áp Bus DC cấp cho động cơ đo bởi INA219, đơn vị **Vôn (V)**.
5. `power_mW`: Công suất tiêu thụ tức thời, đơn vị **mili-oát (mW)** ($P = V \times I$).
6. `pwm`: Giá trị chu kỳ nhiệm vụ điều khiển động cơ hiện tại (`0..3599` tương ứng `0%..100%`).

*Ví dụ chuỗi hợp lệ:*
```text
12500,148.5,215.3,12.04,2592.2,3599
12600,149.0,218.0,12.02,2620.4,3599
```

---

## 3. Môi Trường Làm Việc

- **Hệ điều hành:** Windows 10 / Windows 11
- **Công cụ phát triển Firmware:** STM32CubeIDE (CubeMX tích hợp, GCC ARM Toolchain, ST-Link / USB CH32F103)
- **Công cụ Python & Machine Learning:**
  - Python version: `3.11`
  - Thư viện cốt lõi: `pyserial`, `pandas`, `numpy`, `matplotlib`, `scikit-learn`
  - Trình soạn thảo: VS Code

---

## 4. Mẫu Yêu Cầu Debug Tiêu Chuẩn (Template Cho Mỗi Lần Gặp Lỗi)

Khi gặp lỗi, copy khung mẫu sau để mô tả vấn đề:

```markdown
==================================================
BỐI CẢNH
==================================================
- Tên module lỗi: [UART / Motor PWM / Encoder / INA219 / LCD / Python Logger / Model ML]
- Trạng thái hiện tại: [Ví dụ: Động cơ quay nhưng RPM = 0 / Không mở được cổng COM3]

==================================================
MÔ TẢ LỖI CỤ THỂ
==================================================
- Hiện tượng chi tiết: [Mô tả chính xác hành vi, log lỗi hoặc ngoại lệ xuất hiện]
- Kết quả mong muốn: [...]
- Kết quả thực tế: [...]

==================================================
CODE HIỆN TẠI LIÊN QUAN
==================================================
[Dán đoạn code STM32 (C) hoặc Python đang chạy nghi vấn lỗi]

==================================================
KẾT QUẢ ĐẦU RA YÊU CẦU
==================================================
1. Phân tích nguyên nhân gốc rễ (Root cause)?
2. Giải pháp khắc phục từng bước?
3. Code debug / mã sửa hoàn chỉnh?
4. Checklist kiểm tra lại sau khi nạp / chạy?
```

---

## 5. Checklist Kiểm Tra & Debug Đa Tầng (Multi-Tier Debug Checklist)

### Tầng 1: Cổng COM & Kết Nối Vật Lý CH32F103
- [ ] Device Manager trên Windows nhận diện đúng thiết bị `Ports (COM & LPT)` (ví dụ: `USB-Enhanced-SERIAL CH343` hoặc `CH340/CH341` hoặc `USB Serial Device`). Không có dấu chấm than vàng.
- [ ] Không có ứng dụng khác đang chiếm cổng COM (như STM32CubeIDE Terminal, Arduino Serial Monitor, PuTTY, hoặc tiến trình Python cũ chưa tắt).
- [ ] Chân PA9 (STM32 TX) nối đúng với RX của chip nạp/chuyển đổi, PA10 (STM32 RX) nối đúng TX.
- [ ] Tốc độ Baudrate ở hai đầu đồng bộ: **115200 bps**, 8 data bits, no parity, 1 stop bit (8N1).

### Tầng 2: Tính Toàn Vẹn Của Dữ Liệu UART & File CSV
- [ ] Dữ liệu kết thúc bằng đúng ký tự xuống dòng `\r\n`.
- [ ] Dòng đầu tiên trong file CSV hoặc Python parser bỏ qua 1-2 dòng rác khởi động ban đầu.
- [ ] Tần số gửi từ STM32 ổn định ở 10 Hz (khoảng cách giữa 2 `timestamp` liên tiếp lệch không quá ±5 ms).
- [ ] Không bị tràn bộ đệm UART (Sử dụng ngắt hoặc DMA nếu buffer đầy).
- [ ] Không có giá trị NaN, số âm vô lý (`voltage < 0`, `current < 0` quá mức nhiễu), hoặc chuỗi bị khuyết cột.

### Tầng 3: Ngoại Vi STM32 (PWM, Encoder, INA219, LCD)
- [ ] **PWM (TIM2_CH1 - PA0):** Tần số đo thực tế đạt 20 kHz (nghe động cơ không bị rít âm thanh 1 kHz, duty thay đổi tuyến tính từ 0 đến 3599).
- [ ] **DRV8871 (PA1 DIR):** Chiều quay đúng theo logic (PA1 = 0 quay thuận, PA1 = 1 quay nghịch; khi dừng hẳn đặt PA0 PWM = 0 và PA1 = 0).
- [ ] **Encoder (TIM3_CH1 PA6, TIM3_CH2 PA7):** Kéo trở Pull-up (nội hoặc ngoại), xoay tay trục động cơ 1 vòng thì Counter TIM3 nhảy xấp xỉ ~1980 xung.
- [ ] **INA219 (I2C1 PB6/PB7):** Trở kéo I2C (Pull-up $4.7\text{k}\Omega$) có sẵn; hàm `HAL_I2C_IsDeviceReady` trả về `HAL_OK`; đọc điện áp Bus sát với nguồn cấp 12V (sai số < 2%).
- [ ] **Bảo vệ an toàn:** Cờ `critical_flag` kích hoạt ngắt an toàn khi dòng vượt 1.3A hoặc sụt áp dưới 9.5V.

### Tầng 4: Xử Lý Dữ Liệu & Mô Hình Machine Learning (PC)
- [ ] Cửa sổ trượt (Sliding Window): Đúng kích thước 5 giây (50 mẫu ở 10 Hz), bước trượt (stride) 1 giây (10 mẫu).
- [ ] Trích xuất đặc trưng (Feature Extraction): Mean, Std, Min, Max, Peak-to-Peak, RMS cho các kênh RPM, Current, Voltage, Power.
- [ ] Chuẩn hóa dữ liệu (Scaling): Áp dụng `StandardScaler` vừa vặn chỉ trên tập dữ liệu vận hành bình thường (Normal/Baseline).
- [ ] Mô hình phát hiện bất thường: `IsolationForest` (ví dụ `n_estimators=300`, `contamination='auto'` hoặc đặt threshold từ percentile điểm anomaly trên tập validation).

---

## 6. Bộ Code Debug Mẫu Nhanh

### 6.1. Script Python: Kiểm tra cổng COM & Đọc dữ liệu Telemetry hiển thị Console
```python
import serial
import time

PORT = 'COM3'  # Thay đổi đúng cổng COM trên máy bạn
BAUD = 115200

def test_serial():
    try:
        ser = serial.Serial(PORT, BAUD, timeout=1.0)
        print(f"Đã mở thành công cổng {PORT} tại {BAUD} bps. Đang đợi dữ liệu...")
        time.sleep(1.0)  # Đợi khởi tạo kết nối
        ser.reset_input_buffer()

        while True:
            line = ser.readline().decode('utf-8', errors='ignore').strip()
            if line:
                parts = line.split(',')
                if len(parts) == 6:
                    ts, rpm, curr, volt, pwr, pwm = parts
                    print(f"[{ts} ms] RPM: {float(rpm):6.1f} | I: {float(curr):6.1f} mA | V: {float(volt):5.2f} V | P: {float(pwr):6.1f} mW | PWM: {pwm}")
                else:
                    print(f"Dòng không đủ 6 trường: {line}")
    except serial.SerialException as e:
        print(f"Lỗi cổng COM: {e}")
    except KeyboardInterrupt:
        print("\nĐã dừng kiểm tra.")
    finally:
        if 'ser' in locals() and ser.is_open:
            ser.close()

if __name__ == '__main__':
    test_serial()
```

### 6.2. Snippet STM32 C: Gửi chuỗi Telemetry chuẩn 10 Hz qua USART1
```c
/* Khai báo biến đệm và timer gửi telemetry */
static uint32_t last_telemetry_tick = 0;
char uart_tx_buf[96];

/* Đặt bên trong vòng lặp while(1) của main.c */
if (HAL_GetTick() - last_telemetry_tick >= 100)
{
    last_telemetry_tick = HAL_GetTick();

    /* Định dạng đúng chuẩn: timestamp,rpm,current_mA,voltage_V,power_mW,pwm */
    int len = snprintf(uart_tx_buf, sizeof(uart_tx_buf),
                       "%lu,%.1f,%.1f,%.2f,%.1f,%u\r\n",
                       HAL_GetTick(),
                       rpm,
                       current_mA,
                       voltage_V,
                       power_mW,
                       (motor_state == 0 || critical_flag) ? 0 : 
                       ((warning_flag) ? PWM_DUTY_50 : PWM_DUTY_100));

    if (len > 0)
    {
        HAL_UART_Transmit(&huart1, (uint8_t*)uart_tx_buf, (uint16_t)len, 50);
    }
}
```

## P0-009 ? current PWM audit, 2026-12-15

Current source drives IN1 on PA0 and IN2 on PB0, not historical PA1 prose
above. Verify wiring before changing pins. ARR=3599 means 3600 ticks: CCR
900/1800/2700/3600 for forward 25/50/75/100%; reverse complements PA0.
Small arithmetic correction is not proof that low-duty/reverse no-motion
is fixed. PB13 toggles ML on the PC; default OFF. See
[bench requirements](../../engineering/P0-009-PWM-AUDIT.md).
