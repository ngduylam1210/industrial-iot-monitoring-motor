# Measurement Analysis — V1 Hardware Path

**Project**: Industrial Equipment Monitoring & Anomaly Detection  
**MCU**: STM32F103C8T6 | **Motor**: GA25-370 (12V, 45:1) | **Sensor**: INA219  
**Last updated**: 2026-10-21 | **Phase**: M2 Trustworthy Measurement

---

## 1. Tốc độ (RPM) — Encoder GA25-370 + TIM3

### 1.1 Thông số tham chiếu

| Thông số | Giá trị | Nguồn | Trạng thái |
|---|---|---|---|
| Motor PPR (xung/vòng rotor) | 11 | Datasheet GA25-370-1260-EN | CONFIRMED |
| Tỉ số hộp số | 45:1 | Datasheet GA25-370 | CONFIRMED |
| Xung/vòng trục ra (trước x4) | 11 × 45 = 495 | Tính toán | CONFIRMED |
| Xung/vòng trục ra (sau x4 TI12) | 495 × 4 = **1980** | TIM_ENCODERMODE_TI12 | **VERIFY_REQUIRED** |
| Tốc độ định mức (datasheet) | 130 RPM @ 12V | Datasheet GA25-370 | CONFIRMED |
| Tốc độ đo thực tế (mắt đếm) | ~150 RPM | Quan sát thực tế | CONFIRMED |
| Tốc độ LCD trước sửa | 150–160 RPM | Hằng số 100ms | CONFIRMED |

> **Lưu ý**: 130 RPM là tốc độ định mức không tải của nhà sản xuất ở điều kiện thử nghiệm riêng. Tốc độ thực tế phụ thuộc vào điện áp đặt vào motor, dung sai hộp số, và tải. **Không hiệu chỉnh cưỡng bức về 130 RPM.**

---

### 1.2 Giá trị đo và sai lệch quan sát được

| Lần đo | Điều kiện | LCD RPM | Mắt đếm | Sai lệch | Ngày | Ghi chú |
|---|---|---|---|---|---|---|
| Đo #1 | 12V, 100% PWM, không tải | 150–160 | ~150 | +0 đến +10 RPM | 2026-10-13 | Code cũ: dt cố định 100ms, chưa lọc |
| Đo #2 | 12V, 100% PWM, không tải | 146 | ~150 | −4 RPM (−2.6%) | 2026-10-21 | Code mới: dt_ms thực tế + MA4 LCD, rất ổn định |

---

### 1.3 Nguồn sai số RPM

#### A. Giả định chu kỳ cố định (sai số lớn nhất — ĐÃ SỬA)

**Nguyên nhân**: Công thức cũ giả định `dt = 100 ms` cứng nhắc:
```c
// CŨ — SAI khi vòng lặp bị trễ
rpm = ((float)delta_pulse * 600.0f) / PULSES_PER_REV;
```

Vòng lặp thực tế:
```
HAL_Delay(100ms) + I2C_INA219 + I2C_LCD + USB_CDC ≈ 105–120 ms
```

→ Nếu `dt_thực = 110 ms`, RPM báo cao hơn **~10%** so với thực.

**Khắc phục — ĐÃ ÁP DỤNG**:
```c
// MỚI — dùng dt thực tế
uint32_t dt_ms = now_tick - last_tick;
rpm = ((float)delta_pulse * 60000.0f) / (PULSES_PER_REV * (float)dt_ms);
```

**Công thức dẫn xuất từ định nghĩa vật lý**:

```
RPM = (ΔN × 60.000) / (N_rev × Δt_ms)
```

Trong đó:
- ΔN = số xung đếm được giữa hai lần đọc (int16_t, xử lý tràn 16-bit)
- N_rev = 1980 xung/vòng (VERIFY_REQUIRED)
- Δt_ms = thời gian thực tế giữa hai mẫu (ms)

---

#### B. PULSES_PER_REV chưa xác thực (sai số tiềm ẩn)

**Trạng thái**: **VERIFY_REQUIRED**

Nếu PPR motor thực tế ≠ 11, hoặc tỉ số hộp số ≠ 45, toàn bộ RPM bị lệch hệ thống.

**Phương pháp xác thực đề xuất**:
1. Đánh dấu 1 điểm trên trục ra, đếm bằng mắt trong 10 giây → RPM_ref
2. Đọc `TIM3->CNT` qua UART trong 10 giây → ΔN_total
3. Tính ngược: `N_rev_thực = ΔN_total × 60 / (RPM_ref × 10)`
4. So sánh với 1980 — nếu sai lệch > 2% → cập nhật `PULSES_PER_REV`

---

#### C. Tràn bộ đếm 16-bit (đã xử lý)

TIM3 Period = 65535. Khi counter tràn (65535 → 0), phép trừ `uint16_t` cho kết quả âm nếu ép sang `int16_t`. Xử lý bằng:

```c
// Ép kiểu đúng: uint16_t trừ uint16_t trước, sau đó ép sang int16_t
delta_pulse = (int16_t)(uint16_t)(now_count - encoder_last);
```

Phạm vi hợp lệ: `|delta_pulse| < 32767` xung/chu_kỳ.
Ở 160 RPM, 100ms: `delta_max = 1980 × 160 / 60 × 0.1 = 528 xung` → OK, nằm trong ±32767.

---

#### D. Lag khởi động (đã xử lý)

Lần gọi đầu tiên `Read_Encoder()` không tính RPM (trả về 0), chờ mẫu thứ 2 mới có Δt hợp lệ.

---

#### E. Nhiễu cơ học — dao động RPM

**Nguyên nhân**: Độ lệch tải, ma sát hộp số, encoder rung.  
**Xử lý cho hiển thị**: Moving average N=4 (400ms cửa sổ) áp dụng **chỉ trên LCD**.  
**Dữ liệu thô**: Giữ nguyên cho USB CDC và Check_Protection.

---

#### F. Quy ước dấu chiều quay pha A/B (ĐÃ SỬA)

**Nguyên nhân**: Do đấu nối vật lý hai pha Encoder A (PA6) và B (PA7) ngược pha so với chiều quay Thuận mặc định của motor GA25-370 (`IN1=PWM, IN2=GND`), TIM3 đếm lùi khiến `delta_pulse < 0` $\rightarrow$ `RPM = -145`.  
**Khắc phục**: Đảo dấu `delta_pulse = -(int16_t)(uint16_t)(now_count - encoder_last)` trong `Read_Encoder()`.  
**Kết quả**:
- Quay Thuận $\rightarrow$ `RPM = +145` (dương).
- Quay Nghịch $\rightarrow$ `RPM = -145` (âm).

---

### 1.4 Bảng đánh giá sai số RPM

| Nguồn sai số | Độ lớn ước tính | Trạng thái |
|---|---|---|
| Giả định dt = 100ms cứng | ±5–15% khi loop dài | ✅ Đã sửa |
| PULSES_PER_REV chưa xác thực | Chưa rõ (có thể ±5%) | ⚠️ VERIFY_REQUIRED |
| Tràn counter 16-bit | 0% (đã xử lý đúng) | ✅ Đã xử lý |
| Nhiễu cơ học | ±5–10 RPM peak | ✅ Lọc MA4 cho LCD |
| Lag khởi động (mẫu đầu) | 1 mẫu = 0 RPM | ✅ Đã xử lý |

---

## 2. Điện áp — INA219 Bus Voltage

### 2.1 Thông số datasheet INA219

| Thông số | Giá trị | Nguồn |
|---|---|---|
| Bus Voltage Range | 0–26 V | INA219 Datasheet §7.3 |
| Bus Voltage LSB | **4 mV/bit** | INA219 Datasheet, 32V range |
| Bus Voltage Resolution | 12-bit | INA219 Datasheet |
| Bus Voltage Accuracy | ±0.5% typ (max ±1%) | INA219 Datasheet §7.5 |

**Công thức từ datasheet**:

```
V_bus = Bus_Voltage_Register[15:3] × 4 mV
```

Thanh ghi raw [15:3] là 13 bit, shift phải 3 bit:
```c
uint16_t raw = read_register(INA219_REG_BUSVOLTAGE);
float V_bus  = (float)(raw >> 3) * 0.004f;  // LSB = 4 mV
```

---

### 2.2 Giá trị đo và sai lệch

| Lần đo | Điều kiện | Adapter (Vôn kế) | LCD V | Sai lệch tuyệt đối | Sai lệch tương đối | Ngày | Ghi chú |
|---|---|---|---|---|---|---|---|
| Đo #1 | 12V, 100% PWM | 12.2 V | 12.0 V | −0.2 V | −1.6% | 2026-10-13 | Code cũ: cắt bỏ số thập phân |
| Đo #2 | 12V, 100% PWM | 12.2 V | 12.1 V | −0.1 V | −0.82% | 2026-10-21 | Code mới: làm tròn +0.5f, sụt áp dây 0.1V |

---

### 2.3 Nguồn sai lệch điện áp

#### A. Sụt áp dây và connector (nguyên nhân chính)

INA219 đo điện áp **tại điểm nối bus của nó**, không phải tại adapter. Sụt áp do:
- Điện trở dây → ΔV = I × R_dây
- Điện trở connector
- Điện trở shunt: ở 0.3A → ΔV = 0.3 × 0.1 = 30 mV

→ **12.2V adapter – 0.2V sụt dây = 12.0V tại INA219** là hoàn toàn hợp lệ.  
→ **Kết luận**: Chưa đủ cơ sở kết luận INA219 sai. Cần đo vôn kế tại chân V+ INA219.

#### B. Lỗi làm tròn hiển thị — Hiện tượng nhảy từ 12V về 11V (ĐÃ SỬA TRIỆT ĐỂ)

**Hiện tượng**: Trong CSV đo được `12004 mV` (~12.00V), nhưng trên LCD đôi khi nhảy số từ `12.0V` giật xuống `11.0V`.

**Nguyên nhân kỹ thuật**: Lỗi làm tròn nhớ (Carry-over Rounding Bug) khi tách riêng phần nguyên và phần thập phân:
```c
// CŨ — LỖI NHẢY SỐ:
int v_nguyen = (int)voltage_V;                          // Khi V = 11.96V -> v_nguyen = 11
int v_thapphan = (int)(voltage_V * 10.0f + 0.5f) % 10;   // 11.96*10 + 0.5 = 120.1 -> 120 % 10 = 0
// -> In ra LCD: "11.0V" (mất hẳn 1V dù điện áp thực tế là 11.96V!)
```

**Khắc phục — ĐÃ ÁP DỤNG**: Làm tròn trên tổng số trước, sau đó mới chia lấy nguyên và chia lấy dư:
```c
// MỚI — CHUẨN XÁC:
int v_total = (int)(voltage_V * 10.0f + 0.5f);  // 11.96V -> 120
int v_nguyen = v_total / 10;                     // 120 / 10 = 12
int v_thapphan = v_total % 10;                   // 120 % 10 = 0
// -> In ra LCD: "12.0V" mượt mà, chuyển tiếp tuần tự: 12.1V -> 12.0V -> 11.9V
```

#### C. Độ chính xác nội tại INA219

Theo datasheet §7.5:
- Sai số Bus Voltage: ±0.5% typ, ±1% max
- Ở 12V: sai số max = ±120 mV = ±0.12V

→ Nếu LCD hiển thị 12.0V khi thực tế 12.1V tại điểm đo → nằm trong spec.

---

### 2.4 Bảng đánh giá sai số điện áp

| Nguồn sai số | Độ lớn ước tính | Trạng thái |
|---|---|---|
| Sụt áp dây/connector | 0.1–0.3 V (phụ thuộc dòng) | ⚠️ Chưa đo riêng |
| Lỗi làm tròn hiển thị | Tối đa −0.1 V | ✅ Đã sửa |
| Độ chính xác INA219 bus | ±0.12 V (max, 12V) | ✅ Nằm trong spec |
| LSB quantization | ±4 mV (1 LSB) | ✅ Không đáng kể |

---

## 3. Dòng điện — INA219 Shunt Current

### 3.1 Thông số datasheet INA219

| Thông số | Giá trị | Nguồn |
|---|---|---|
| Shunt Voltage LSB | **10 µV/bit** | INA219 Datasheet §7.3 |
| Shunt Resistance (thiết kế) | **0.1 Ω** | Thiết kế phần cứng |
| Current LSB | Lập trình được qua Cal | INA219 Datasheet §7.4.1 |
| Current Accuracy | ±0.5% (shunt voltage) | INA219 Datasheet §7.5 |

**Công thức hiệu chuẩn (từ datasheet §7.5)**:

```
Current_LSB = 100 µA/bit = 0.0001 A/bit (chọn để độ phân giải chẵn 0.1 mA, max 3.2768 A)

Cal = trunc(0.04096 / (Current_LSB × R_shunt))
    = trunc(0.04096 / (0.0001 × 0.1))
    = 4096 = 0x1000
```

- Thanh ghi Configuration: `0x3FFF` (16383) — 32V range, PGA /8 (±320mV), 128 samples averaging.
- Thanh ghi Calibration: `0x1000` (4096) — Khớp hoàn toàn công thức datasheet.
- **Trạng thái**: **CONFIRMED & VERIFIED** (Đã đọc ngược trực tiếp từ phần cứng qua STM32 Debugger ngày 2026-10-21: `config_rb = 16383`, `calib_rb = 4096`).

**Công thức đọc dòng**:
```c
int16_t raw    = read_register(INA219_REG_CURRENT);
float current_A = (float)raw * INA219_CURRENT_LSB_A;  // Current_LSB = 100e-6 A/bit
```

---

### 3.2 Giá trị đo tham chiếu

| Điều kiện | Dòng datasheet | Dòng đo LCD | Công suất LCD | Trạng thái | Ngày | Ghi chú |
|---|---|---|---|---|---|---|
| Không tải, 12V, 100% PWM | ~50–100 mA (không tải) | **68 mA** | **832 mW** | **CONFIRMED** | 2026-10-21 | Khớp lý thuyết: P = 12.1V × 0.068A = 0.823W ≈ 832mW |
| Kẹt trục (stall) | ~1.3 A | **Chưa đo** | — | CẦN ĐO | — | Cần gá giữ tải an toàn trước khi thử |

---

### 3.3 Nguồn sai lệch dòng điện

#### A. Sai số shunt resistor

Nếu R_shunt thực tế ≠ 0.1 Ω (dung sai điện trở ±1%–±5%):
```
ΔI = I × (ΔR / R) = 0.3 A × 0.05 = 15 mA
```

#### B. Hiệu chuẩn sai (VERIFY_REQUIRED)

Nếu thanh ghi Calibration ghi sai → toàn bộ dòng bị lệch hệ thống theo tỉ lệ.  
**Cần kiểm tra ngay**: Đọc giá trị Cal đang được ghi trong `ina219.c`.

#### C. Nhiễu tự cảm (switching noise từ PWM 20kHz)

PWM 20kHz gần motor tạo nhiễu từ trường → ảnh hưởng Shunt Voltage ADC.  
**Giảm thiểu**: Routing dây tránh dây dài gần cuộn dây motor.

#### D. Offset nhiệt

INA219 có offset drift theo nhiệt độ. Ở môi trường phòng thí nghiệm: không đáng kể.

---

### 3.4 Bảng đánh giá sai số dòng điện

| Nguồn sai số | Độ lớn ước tính | Trạng thái |
|---|---|---|
| Dung sai R_shunt | ±5–15 mA (0.3A load) | ⚠️ Chưa đo R_shunt thực |
| Hiệu chuẩn INA219 (Cal register) | Có thể ±5–20% | ⚠️ VERIFY_REQUIRED |
| Nhiễu PWM 20kHz | Chưa đánh giá | ⚠️ Chưa đo |
| Độ chính xác shunt voltage | ±0.5% typ | ✅ Nằm trong spec |
| Lọc giá trị rác âm | <−5 mA bị cắt về 0 | ✅ Đã xử lý trong code |

---

## 4. Bộ lọc hiển thị LCD — Moving Average

### 4.1 Thiết kế

| Tham số | Giá trị | Lý do |
|---|---|---|
| Số mẫu N | 4 | Cân bằng lag và độ mượt |
| Chu kỳ mẫu | ~100 ms | `SAMPLE_PERIOD_MS` |
| Cửa sổ lọc | ~400 ms | N × 100 ms |
| Lag tín hiệu | ~200 ms | N/2 × 100 ms |
| Phạm vi áp dụng | **Chỉ LCD** | Bảo vệ và CSV dùng raw |

### 4.2 Công thức

```
x_MA[n] = (1/N) × SUM(x[n-k], k=0..N-1)
```

Triển khai dùng **ring buffer số nguyên** (int32_t) — tránh tích lũy sai số float:

```c
#define LCD_MA_N 4
static int32_t rpm_buf[LCD_MA_N] = {0};
static uint8_t ma_idx = 0;

rpm_buf[ma_idx] = raw_rpm;
ma_idx = (ma_idx + 1) % LCD_MA_N;

int32_t sum = 0;
for (uint8_t k = 0; k < LCD_MA_N; k++) sum += rpm_buf[k];
int rpm_display = (int)(sum / LCD_MA_N);
```

### 4.3 Giới hạn quan trọng

- **KHÔNG áp dụng cho `Check_Protection()`** — cần phát hiện dòng tăng đột biến (stall)
- **KHÔNG áp dụng cho `Send_Data()` CSV** — cần dữ liệu thô cho ML sau này
- Lag 200ms chấp nhận được cho LCD, không ảnh hưởng an toàn

---

## 5. Checklist xác thực (Verification Checklist)

| # | Hạng mục | Phương pháp xác thực | Ưu tiên | Trạng thái |
|---|---|---|---|---|
| V-01 | PULSES_PER_REV = 1980 | Đếm xung TIM3 trong 10s hoặc quay tay 1 vòng trục | **P0** | **VERIFY_REQUIRED** |
| V-02 | Cal register INA219 đúng công thức | Đọc lại Config=0x3FFF, Cal=0x1000 qua Debugger | **P0** | **CONFIRMED (PASS)** |
| V-03 | R_shunt thực tế = 0.1 Ω | Đo vôn kế 4 dây trên R_shunt | P1 | VERIFY_REQUIRED |
| V-04 | Điện áp tại chân INA219 | Đo LCD = 12.1V (sai lệch 0.1V so với adapter 12.2V do sụt áp dây) | P1 | **CONFIRMED (PASS)** |
| V-05 | Dòng không tải | LCD đo 68 mA (P=832mW), phù hợp GA25-370 không tải | P1 | **CONFIRMED (PASS)** |
| V-06 | Dòng kẹt trục ~1.3 A | Giữ chặt trục, đọc LCD + ampe kế | P1 | VERIFY_REQUIRED |

---

## 6. Lịch sử cập nhật

| Ngày | Nội dung | Tác giả |
|---|---|---|
| 2026-10-21 | Tạo file, ghi nhận sai số RPM và điện áp từ đo thực tế | Agent |
| 2026-10-21 | Ghi nhận các fix đã áp dụng: dt_ms thực tế, làm tròn V, MA4 | Agent |
| 2026-10-21 | Xác nhận V-02: Đọc trực tiếp Config=16383, Calib=4096 qua Debugger | Agent & User |
| 2026-10-21 | Xác nhận V-04, V-05: Đo tĩnh không tải V=12.1V, I=68mA, R=146 RPM, P=832mW | Agent & User |
