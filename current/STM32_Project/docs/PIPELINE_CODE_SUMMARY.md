> DATA-004, 2026-12-10: Luồng PC hiện nạp V5 Augmented mặc định. Xem
> [cấu hình hiện tại](../README.md). Các sơ đồ và đoạn code bên dưới mô tả V4.
>
> ORG-001, 2026-11-15: Đây là tài liệu giải thích được giữ từ trước khi sắp xếp.
> Dữ liệu V4 hiện ở `../data/in-progress/datamain/`, model ở `../models/`, script
> ở `../scripts/`. Các đoạn mã minh họa, mô tả bộ lọc và retry có thể khác mã
> hiện tại; dùng `../README.md` và mã nguồn làm chuẩn. Không coi biểu đồ này là
> bằng chứng nghiệm thu phần cứng hoặc pipeline tiền xử lý tự động đã tồn tại.

# TỔNG HỢP TOÀN BỘ LUỒNG CODE HỆ THỐNG GIÁM SÁT & BẢO VỆ ĐỘNG CƠ THỜI GIAN THỰC
**Dự án:** Industrial Equipment Monitoring & Anomaly Detection System (STM32F103 + INA219 + Python AI)  
**Phần cứng:** STM32F103C8T6, DRV8871, GA25-370 Motor (AB Encoder), INA219 (I2C), LCD 16x2.  
**Mô hình AI:** Isolation Forest V4 (4 đặc trưng: `mV`, `mA`, `mW`, `rpm`).

---

## SƠ ĐỒ LUỒNG DỮ LIỆU ĐÓNG KÍN (END-TO-END WORKFLOW)

```mermaid
flowchart TD
    subgraph STAGE 1 [1. Thu Thập Dữ Liệu - STM32 & Python]
        HW[Cảm biến INA219 & Encoder] -->|10 Hz - USB CDC| STM_SEND[STM32: Send_Data]
        STM_SEND -->|CSV: ms,mV,mA,mW,rpm| PY_COLLECT[Python: collect_data.py]
        PY_COLLECT -->|Gán nhãn Scenario| CSV_RAW[(File CSV Raw)]
    end

    subgraph STAGE 2 [2. Tiền Xử Lý & Chuẩn Bị Dataset]
        CSV_RAW --> CLEAN[Lọc quá độ 2s đầu & Bỏ mẫu lỗi]
        CLEAN --> TRAIN_SPLIT[(train_data.csv - Normal 0)]
        CLEAN --> TEST_SPLIT[(test_data.csv - Normal & Anomaly)]
    end

    subgraph STAGE 3 [3. Huấn Luyện Mô Hình ML]
        TRAIN_SPLIT --> SCALER[StandardScaler fit]
        TRAIN_SPLIT --> IF_TRAIN[IsolationForest V4 fit n=200]
        IF_TRAIN --> THRESHOLD[Xác định ngưỡng vận hành: -0.0613]
        THRESHOLD --> MODEL_SAVED[(isolation_forest_v4.pkl & scaler_v4.pkl)]
    end

    subgraph STAGE 4 [4. Bộ Lọc Khử Nhiễu Thời Gian]
        MODEL_SAVED --> RAW_PRED[Dự đoán thô: score < -0.0613]
        RAW_PRED --> SLIDING[Sliding Window 3/5]
        SLIDING --> STATE_M[Alarm State Machine on=3/5, off=3]
    end

    subgraph STAGE 5 [5. Giám Sát Realtime & Điều Khiển Đóng Cắt STM32]
        STM_STREAM[STM32 Telemetry 10Hz] --> RT_INFER[realtime_inference.py]
        RT_INFER --> DOMAIN_GUARD{Domain Guard: Miền bình thường?}
        DOMAIN_GUARD -- YES: 60-500mA, 50-160rpm --> OUT_NORM[Gắn nhãn Normal, gửi 'N']
        DOMAIN_GUARD -- NO: Quá dòng/Kẹt tải --> OUT_WARN[Cảnh báo AI_Warn / Stall]
        OUT_WARN --> TIMER_2S{Bất thường liên tục > 2 giây?}
        TIMER_2S -- YES --> UART_SEND_A[Gửi ký tự 'A' xuống STM32]
        TIMER_2S -- NO --> UART_SEND_N[Gửi ký tự 'N']
    end

    subgraph STAGE 6 [6. Máy Trạng Thái Bảo Vệ 2 Bước Trên STM32]
        UART_SEND_A -->|Nhận 'A'| STM_ST1[BƯỚC 1: Dừng động cơ 2s - AI WARN: WAIT 2s]
        STM_ST1 -->|Sau đúng 2s| STM_ST2[BƯỚC 2: Tự động khởi động lại - AI RETRY]
        STM_ST2 --> CHECK_STILL{AI vẫn gửi 'A'?}
        CHECK_STILL -- YES --> STM_LOCK[KHÓA VĨNH VIỄN - STOP: AI LOCK]
        CHECK_STILL -- NO: Gửi 'N' --> STM_NORM[Tiếp tục chạy bình thường]
    end
```

---

## GIAI ĐOẠN 1: THU THẬP DỮ LIỆU TỪ STM32 (`collect_data.py`)

File này lắng nghe cổng Serial từ STM32, cho phép người dùng chọn kịch bản (Scenario) để thu thập mẫu sạch, tự động gán nhãn ground truth (`0` cho Normal, `1` cho Anomaly) và lưu thành file CSV.

```python
# scripts/collect_data.py (Trích đoạn code cốt lõi)
import os, sys, time, serial
from datetime import datetime

# Bảng kịch bản thu thập và nhãn tương ứng
SCENARIOS = {
    '0': ('normal_no_load', 0),     # Không tải: 60-80mA, 150 RPM
    '1': ('normal_light_load', 0),   # Tải nhẹ: 90-120mA, 140 RPM
    '2': ('normal_medium_load', 0),  # Tải vừa: 280-320mA, 100 RPM
    '3': ('normal_heavy_load', 0),   # Tải nặng: 450-500mA, 80 RPM
    '4': ('anomaly_stall', 1),       # Kẹt trục: >900mA, <15 RPM
    '5': ('anomaly_overload', 1),    # Quá tải nguy hiểm: >600mA
}

def collect_stream(port="COM8", baud=115200, scenario="normal_no_load", label=0, duration_s=300):
    ser = serial.Serial(port, baud, timeout=1.0)
    ser.write(b"START\n")  # Kích hoạt STM32 phát dữ liệu
    
    filename = f"data_raw_{scenario}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
    with open(filename, "w", encoding="utf-8") as f:
        f.write("ms,mV,mA,mW,rpm,label,scenario\n")
        start_time = time.time()
        
        while time.time() - start_time < duration_s:
            line = ser.readline().decode("utf-8", errors="ignore").strip()
            if not line or "ERR" in line:
                continue
            parts = line.split(",")
            if len(parts) == 5:  # ms, mV, mA, mW, rpm
                ms, mV, mA, mW, rpm = parts
                f.write(f"{ms},{mV},{mA},{mW},{rpm},{label},{scenario}\n")
                f.flush()
    ser.close()
```

---

## GIAI ĐOẠN 2: HUẤN LUYỆN MÔ HÌNH MACHINE LEARNING (`train_v4.py`)

Huấn luyện mô hình bán giám sát (Semi-supervised) **Isolation Forest** chỉ trên tập dữ liệu hoàn toàn bình thường (`label = 0`), sau đó đánh giá và chọn ngưỡng tối ưu trên tập kiểm định Test.

```python
# scripts/train_v4.py (Trích đoạn code cốt lõi)
import pandas as pd
import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import classification_report
import joblib

# 1. Đọc dữ liệu
df_train = pd.read_csv("data/datamain/train_data.csv")  # Chỉ chứa label = 0 (Normal)
df_test = pd.read_csv("data/datamain/test_data.csv")    # Chứa cả 0 (Normal) và 1 (Anomaly)

features = ['mV', 'mA', 'mW', 'rpm']
X_train = df_train[features].values
X_test = df_test[features].values
y_test = df_test['label'].values

# 2. Chuẩn hóa dữ liệu với StandardScaler
scaler = StandardScaler()
X_train_scaled = scaler.fit_transform(X_train)
X_test_scaled = scaler.transform(X_test)

# 3. Huấn luyện Isolation Forest
# n_estimators=200, contamination=0.01 (tỷ lệ nhiễu giả định 1%)
model = IsolationForest(n_estimators=200, contamination=0.01, random_state=42, n_jobs=-1)
model.fit(X_train_scaled)

# 4. Xác định ngưỡng quyết định (Threshold Tuning)
scores = model.decision_function(X_test_scaled)
OPERATIONAL_THRESHOLD = -0.0613  # Ngưỡng vận hành tối ưu F1-Score

y_pred = np.where(scores < OPERATIONAL_THRESHOLD, 1, 0)
print(classification_report(y_test, y_pred, target_names=['Normal (0)', 'Anomaly (1)']))

# 5. Lưu mô hình và Scaler
joblib.dump(model, "models/active/isolation_forest_v4.pkl")
joblib.dump(scaler, "models/active/scaler_v4.pkl")
```

---

## GIAI ĐOẠN 3: BỘ LỌC CẢNH BÁO THỜI GIAN & KHỬ NHIỄU (`alarm_filter.py`)

Để loại bỏ các cảnh báo giả do các xung dòng tức thời khi đề-pa hoặc nhiễu đo, hệ thống sử dụng bộ lọc trượt causal (Sliding Window) kết hợp Máy trạng thái cảnh báo (Alarm State Machine).

```python
# scripts/alarm_filter.py (Trích đoạn code cốt lõi)
import numpy as np

def sliding_filter(raw_flags, k=3, window=5):
    """
    Bộ lọc trượt Causal: Nếu trong 5 mẫu gần nhất (500ms) có >= 3 mẫu bất thường
    thì mới kích hoạt cờ cảnh báo (1), triệt tiêu nhiễu gai đơn lẻ.
    """
    raw_flags = np.asarray(raw_flags, dtype=int)
    out = np.zeros(len(raw_flags), dtype=int)
    for i in range(len(raw_flags)):
        start = max(0, i - window + 1)
        out[i] = int(raw_flags[start:i + 1].sum() >= k)
    return out

def state_machine_filter(raw_flags, on_k=3, off_n=3, window=5):
    """
    State Machine chống rung cảnh báo (Anti-chatter):
    - BẬT cảnh báo (ON): khi có >= on_k mẫu lỗi trong cửa sổ window.
    - TẮT cảnh báo (OFF): khi có liên tiếp >= off_n mẫu bình thường (0).
    """
    raw_flags = np.asarray(raw_flags, dtype=int)
    out = np.zeros(len(raw_flags), dtype=int)
    alarm_active = False
    normal_streak = 0

    for i, val in enumerate(raw_flags):
        if not alarm_active:
            start = max(0, i - window + 1)
            if raw_flags[start:i + 1].sum() >= on_k:
                alarm_active = True
                normal_streak = 0
        else:
            if val == 0:
                normal_streak += 1
            else:
                normal_streak = 0
            if normal_streak >= off_n:
                alarm_active = False
        out[i] = int(alarm_active)
    return out
```

---

## GIAI ĐOẠN 4: GIÁM SÁT REALTIME & ĐIỀU KHIỂN ĐÓNG CẮT UART (`realtime_inference.py`)

Kịch bản chạy trên máy tính: Nhận telemetry thời gian thực 10 Hz từ STM32, suy luận AI kết hợp miền vật lý (Domain Guard), đếm thời gian bất thường liên tục $\ge 2\text{s}$ để gửi lệnh byte `'A'` đóng cắt động cơ.

```python
# scripts/realtime_inference.py (Trích đoạn code cốt lõi)
import time, serial, joblib, numpy as np

THRESHOLD = -0.0613
model = joblib.load("models/active/isolation_forest_v4.pkl")
scaler = joblib.load("models/active/scaler_v4.pkl")

def process_sample(mV, mA, mW, rpm):
    """Suy luận 1 mẫu kết hợp AI và Luật vật lý"""
    x_scaled = scaler.transform([[mV, mA, mW, rpm]])
    score = float(model.decision_function(x_scaled)[0])
    
    ai_raw = int(score < THRESHOLD)
    rule_anomaly = (mA > 900.0) or (rpm < 15.0)

    # DOMAIN GUARD: Miền an toàn bình thường của GA25-370 (Dòng <= 500mA, RPM >= 50)
    # Loại trừ lỗi nhận nhầm do khoảng trống dữ liệu giữa các cụm rời rạc
    is_physically_normal = (mA <= 500.0) and (rpm >= 50.0) and (mV >= 10000.0)
    if is_physically_normal:
        ai_raw = 0

    if rule_anomaly:
        alarm = "ANOMALY(Rule)"
    elif ai_raw == 1:
        alarm = "AI_Warn"
    else:
        alarm = "Normal"
        
    return {"score": score, "ALARM": alarm}

def realtime_loop(port="COM8"):
    ser = serial.Serial(port, 115200, timeout=1.0)
    ser.write(b"START\n")
    anomaly_start_time = None

    while True:
        line = ser.readline().decode("utf-8", errors="ignore").strip()
        if not line or "ERR" in line:
            continue
        ms, mV, mA, mW, rpm = map(float, line.split(","))

        # Động cơ đang dừng / nghỉ chờ thử lại -> Không tính lỗi kẹt tải
        if mA < 20.0 and rpm < 10.0:
            anomaly_start_time = None
            continue

        res = process_sample(mV, mA, mW, rpm)
        is_anomaly = (res["ALARM"] != "Normal")
        now = time.time()

        if is_anomaly:
            if anomaly_start_time is None:
                anomaly_start_time = now
            duration = now - anomaly_start_time
            
            # BẤT THƯỜNG LIÊN TỤC > 2 GIÂY -> GỬI LỆNH 'A'
            if duration >= 2.0:
                ser.write(b'A')
                ser.flush()
                print(f"[!] GỬI 'A' -> STM32 NGẮT ĐỘNG CƠ (Duy trì: {duration:.1f}s)")
        else:
            anomaly_start_time = None
            ser.write(b'N')
            ser.flush()
```

---

## GIAI ĐOẠN 5: FIRMWARE MÁY TRẠNG THÁI BẢO VỆ 2 BƯỚC STM32 (`main.c`)

Firmware trên STM32 thực thi logic bảo vệ khép kín: Khi nhận `'A'`, không ngắt hẳn ngay mà ngắt nghỉ 2 giây rồi tự động chạy lại (Auto-Retry); nếu vẫn kẹt thì mới Khóa dừng tuyệt đối (LATCH).

```c
/* Core/Src/main.c (Trích đoạn code cốt lõi) */

/* 1. Khai báo các trạng thái bảo vệ AI */
typedef enum {
  AI_STATE_NORMAL = 0,     /* Bình thường: motor chạy theo nút nhấn */
  AI_STATE_WAIT_RETRY,     /* BƯỚC 1: Ngắt motor 2s, hiển thị "AI WARN: WAIT 2s" */
  AI_STATE_RETRYING,       /* BƯỚC 2: Tự động chạy lại kiểm tra tải */
  AI_STATE_LOCKED          /* Vẫn bất thường -> Khóa vĩnh viễn "STOP: AI LOCK" */
} AIProtectionState_t;

volatile AIProtectionState_t ai_state = AI_STATE_NORMAL;
volatile uint8_t ai_alarm_flag = 0; /* 1 = nhận 'A', 0 = nhận 'N' */
uint32_t ai_timer = 0;

/* 2. Ngắt nhận ký tự UART / USB CDC từ PC */
void HAL_UART_RxCpltCallback(UART_HandleTypeDef *huart) {
  if (rx_data == 'A') ai_alarm_flag = 1;      /* Bật cờ sự cố */
  else if (rx_data == 'N') ai_alarm_flag = 0; /* Tắt cờ sự cố */
  HAL_UART_Receive_IT(huart, &rx_data, 1);
}

/* 3. Máy trạng thái trong vòng lặp chính while(1) */
while (1) {
  Read_Buttons(); /* Đọc nút PB12 (Reset lỗi / Bật tắt motor), PB13 (Đảo chiều) */

  switch (ai_state) {
    case AI_STATE_LOCKED:
      /* Đã bị khóa lỗi -> Dừng tuyệt đối cho đến khi nhấn PB12 Reset */
      Motor_Stop();
      break;

    case AI_STATE_WAIT_RETRY:
      /* BƯỚC 1: Tạm dừng ngắt động cơ đúng 2 giây */
      Motor_Stop();
      if (HAL_GetTick() - ai_timer >= 2000) {
        /* Hết 2s -> Tự động khởi động lại động cơ (Auto-Retry) */
        ai_state = AI_STATE_RETRYING;
        ai_timer = HAL_GetTick();
        ai_alarm_flag = 0;   /* Xóa cờ cũ để chờ AI phán đoán mới */
        motor_state = 1;
        Motor_Control(motor_dir, PWM_DUTY_100);
      }
      break;

    case AI_STATE_RETRYING:
      /* BƯỚC 2: Đang chạy lại để đánh giá */
      if (ai_alarm_flag == 1) {
        /* Nếu AI tiếp tục báo lỗi -> KHÓA VĨNH VIỄN */
        ai_state = AI_STATE_LOCKED;
        motor_state = 0;
        Motor_Stop();
      } else {
        /* Nếu chạy êm sau 2.5s mà AI gửi 'N' -> Trở về trạng thái bình thường */
        if (HAL_GetTick() - ai_timer >= 2500) {
          ai_state = AI_STATE_NORMAL;
        }
        Motor_Control(motor_dir, PWM_DUTY_100);
      }
      break;

    case AI_STATE_NORMAL:
      /* Bình thường */
      if (ai_alarm_flag == 1 && motor_state == 1) {
        /* Nhận cảnh báo lần đầu -> Tạm ngắt nghỉ 2s */
        ai_state = AI_STATE_WAIT_RETRY;
        ai_timer = HAL_GetTick();
        Motor_Stop();
      } else {
        if (motor_state == 1) Motor_Control(motor_dir, PWM_DUTY_100);
        else Motor_Stop();
      }
      break;
  }

  HAL_Delay(100); /* Chu kỳ lấy mẫu 100ms / 10Hz */
  Read_Encoder();
  Read_INA219();
  Update_LCD();
  Send_Data();
}

/* 4. Cập nhật hiển thị LCD 16x2 */
void Update_LCD(void) {
  if (ai_state == AI_STATE_WAIT_RETRY) {
    snprintf(lcd_buf, sizeof(lcd_buf), "AI WARN: WAIT 2s");
  } else if (ai_state == AI_STATE_LOCKED) {
    snprintf(lcd_buf, sizeof(lcd_buf), "STOP: AI LOCK   ");
  } else if (ai_state == AI_STATE_RETRYING) {
    snprintf(lcd_buf, sizeof(lcd_buf), "R:%4d  AI RETRY ", (int)rpm);
  } else {
    snprintf(lcd_buf, sizeof(lcd_buf), "R:%4d P:%5dmW", (int)rpm, (int)power_mW);
  }
  LCD_SetCursor(0, 1);
  LCD_Print(lcd_buf);
}
```
