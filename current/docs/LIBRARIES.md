> ORG-001, 2026-11-15: Mã firmware và Python hiện nằm trong
> `../STM32_Project/`; `requirements.txt` vẫn ở gốc dự án. Sơ đồ truyền USART1
> dưới đây là mô tả cũ; telemetry hiện được phát qua USB CDC.

# Danh Mục & Hướng Dẫn Cài Đặt Thư Viện Dự Án
> **Dự án:** Industrial Equipment Monitoring & Machine Learning-Based Anomaly Detection System  
> **Phạm vi:** Tổng hợp toàn bộ thư viện phía Python (PC - Data & ML) và STM32 (Embedded Firmware), kèm mô tả chức năng và hướng dẫn cài đặt chi tiết.

---

## 1. Phía Python (Thu Thập Dữ Liệu, Phân Tích & Machine Learning)

Môi trường khuyến nghị: **Python 3.11** trên Windows 10/11.

### 1.1. Bảng Tổng Hợp Thư Viện Python

| Tên Thư Viện | Lệnh Cài Đặt (pip) | Mô Tả Chức Năng |
|---|---|---|
| **`pyserial`** | `pip install pyserial` | Giao tiếp nối tiếp UART với STM32 (qua chip CH32F103 cổng COM ảo), đọc/ghi dữ liệu thời gian thực. |
| **`pandas`** | `pip install pandas` | Xử lý cấu trúc dữ liệu dạng bảng (DataFrame), lọc dữ liệu chuỗi thời gian (time-series), lưu và đọc file log CSV. |
| **`numpy`** | `pip install numpy` | Tính toán số học ma trận và mảng đa chiều hiệu năng cao; tính các chỉ số thống kê (Mean, Std, RMS, Peak-to-Peak). |
| **`matplotlib`** | `pip install matplotlib` | Vẽ đồ thị trực quan hóa tín hiệu (RPM, Dòng điện, Điện áp, Công suất) cả dạng biểu đồ tĩnh và live plot thời gian thực. |
| **`scikit-learn`** | `pip install scikit-learn` | Xây dựng và huấn luyện mô hình Machine Learning phát hiện bất thường (Isolation Forest, One-Class SVM, Local Outlier Factor); chuẩn hóa dữ liệu (`StandardScaler`). |
| **`joblib`** | `pip install joblib` | Lưu trữ (serialize) mô hình Machine Learning sau huấn luyện ra file (`.joblib`) và nạp lại mô hình để chạy suy luận (inference). |
| **`seaborn`** *(Bổ trợ)* | `pip install seaborn` | Vẽ biểu đồ thống kê nâng cao (phân bố dữ liệu bất thường, ma trận tương quan giữa dòng - áp - tốc độ quay). |
| **`scipy`** *(Bổ trợ)* | `pip install scipy` | Xử lý tín hiệu số: lọc nhiễu thông thấp (Butterworth filter), nội suy dữ liệu khuyết, phân tích phổ tần số (FFT). |

---

### 1.2. Hướng Dẫn Cài Đặt Nhanh Môi Trường Python

Khuyến khích tạo môi trường ảo (Virtual Environment) để tránh xung đột thư viện:

```powershell
# 1. Di chuyển vào thư mục dự án và tạo môi trường ảo
python -m venv venv

# 2. Kích hoạt môi trường ảo trên Windows PowerShell
.\venv\Scripts\Activate.ps1

# 3. Nâng cấp pip lên phiên bản mới nhất
python -m pip install --upgrade pip

# 4. Cài đặt toàn bộ gói thư viện cần thiết trong một lệnh
pip install pyserial pandas numpy matplotlib scikit-learn joblib seaborn scipy
```

### 1.3. Nội Dung File `requirements.txt` Tiêu Chuẩn
Bạn có thể tạo file `requirements.txt` với nội dung sau để người khác cài đặt bằng lệnh `pip install -r requirements.txt`:

```text
pyserial>=3.5
pandas>=2.0.0
numpy>=1.24.0
matplotlib>=3.7.0
scikit-learn>=1.3.0
joblib>=1.3.0
seaborn>=0.12.0
scipy>=1.11.0
```

---

### 1.4. Script Python Kiểm Tra Môi Trường Đã Cài Đặt Đầy Đủ

Chạy đoạn mã sau để kiểm tra tình trạng cài đặt các thư viện:

```python
"""Script kiểm tra phiên bản các thư viện Python trong dự án."""
import sys

packages = [
    ("serial", "pyserial"),
    ("pandas", "pandas"),
    ("numpy", "numpy"),
    ("matplotlib", "matplotlib"),
    ("sklearn", "scikit-learn"),
    ("joblib", "joblib"),
    ("seaborn", "seaborn"),
    ("scipy", "scipy")
]

print(f"Python Runtime: {sys.version.split()[0]} trên {sys.platform}\n" + "-" * 40)
for module_name, package_name in packages:
    try:
        mod = __import__(module_name)
        ver = getattr(mod, "__version__", "OK (không có version tag)")
        print(f"[OK]  {package_name:<15} : phiên bản {ver}")
    except ImportError as e:
        print(f"[ERR] {package_name:<15} : CHƯA CÀI ĐẶT ({e})")
```

---

## 2. Phía STM32 Firmware (C / Embedded Code)

Được quản lý trong môi trường **STM32CubeIDE** và mã nguồn tại thư mục `Core/Src` & `Core/Inc`.

| Thư Viện / Module | Vị Trí / Nguồn | Mô Tả Chức Năng |
|---|---|---|
| **`STM32F1xx HAL Driver`** | `Drivers/STM32F1xx_HAL_Driver` | Bộ thư viện trừu tượng hóa phần cứng chuẩn của STMicroelectronics, cung cấp API điều khiển TIM (PWM & Encoder), I2C, UART, GPIO, RCC. |
| **`CMSIS Core (Cortex-M3)`** | `Drivers/CMSIS` | Thư viện chuẩn giao tiếp nhân vi xử lý ARM Cortex-M3 (định nghĩa thanh ghi, hàm ngắt NVIC, đồng hồ hệ thống SysTick). |
| **`ina219.h` / `ina219.c`** | `Core/Inc`, `Core/Src` | Driver tự phát triển giao tiếp cảm biến INA219 qua I2C1 (đọc điện áp Bus Voltage, Shunt Voltage, tính dòng điện qua $R_{shunt}=0.1\ \Omega$ và công suất). |
| **`lcd_i2c.h` / `lcd_i2c.c`** | `Core/Inc`, `Core/Src` | Driver giao tiếp màn hình LCD 16x2 qua IC mở rộng I2C PCF8574 (khởi tạo màn hình, điều khiển con trỏ, in chuỗi ký tự hiển thị thông số V, I, RPM, P). |
| **`<stdio.h>`** | Standard C Library (GCC ARM) | Cung cấp hàm `snprintf()` để đóng gói chuỗi telemetry định dạng CSV và in chuỗi hiển thị LCD an toàn tránh tràn bộ đệm. |
| **`<string.h>`** | Standard C Library (GCC ARM) | Cung cấp các hàm thao tác bộ nhớ chuỗi như `memset()`, `strlen()`, `memcpy()`. |
| **`<stdint.h>`** | Standard C Library (GCC ARM) | Định nghĩa các kiểu số nguyên có độ dài bit cố định chính xác (`uint8_t`, `uint16_t`, `uint32_t`, `int16_t`) phục vụ tính toán phần cứng và tràn số bù hai của encoder. |

---

## 3. Bản Đồ Liên Kết Giữa Thư Viện & Quy Trình Dữ Liệu

```text
+-------------------------------------------------------------+
|                     STM32F103 FIRMWARE                      |
|  - STM32F1xx HAL: Đọc Encoder TIM3 (PA6/PA7), PWM TIM2 (PA0)|
|  - Driver INA219 + LCD I2C: Đọc V, I, P & Hiển thị          |
|  - stdio.h (snprintf): Đóng gói format CSV 10 Hz            |
|  - HAL_UART: Phát chuỗi qua USART1 (PA9/PA10 -> CH32F103)   |
+-------------------------------------------------------------+
                              │
                    Cáp USB (COM Port 115200)
                              ▼
+-------------------------------------------------------------+
|                      PC PYTHON RUNTIME                      |
|  1. pyserial      : Nhận dòng byte từ cổng COM              |
|  2. pandas        : Lưu trữ dữ liệu dạng bảng & ghi file CSV|
|  3. numpy         : Trích xuất đặc trưng (Mean, RMS, Std)   |
|  4. matplotlib    : Vẽ biểu đồ dao động tín hiệu real-time  |
|  5. scikit-learn  : Huấn luyện mô hình Isolation Forest     |
|  6. joblib        : Lưu trữ & nạp model phát hiện bất thường|
+-------------------------------------------------------------+
```
