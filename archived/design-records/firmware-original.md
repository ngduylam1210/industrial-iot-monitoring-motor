Bạn đang làm việc trực tiếp với một project STM32 hiện có của tôi.

NHIỆM VỤ:
Audit, sửa lỗi và tối ưu firmware STM32 theo đúng kiến trúc kỹ thuật đã thống nhất của đề tài.

QUAN TRỌNG:
- Không được viết lại toàn bộ project từ đầu.
- Không tự ý thay đổi kiến trúc phần cứng.
- Không tự ý thay linh kiện.
- Không tự ý thay đổi chân GPIO/timer/I2C nếu chưa kiểm tra toàn bộ project.
- Không giả định thông số motor nếu chưa tìm thấy trong project/datasheet.
- Không coi comment trong code là bằng chứng chắc chắn nếu nó mâu thuẫn với cấu hình thực tế.
- Trước khi sửa, phải audit toàn bộ project và chỉ ra các điểm không nhất quán.
- Sau đó mới đề xuất và thực hiện sửa.
- Ưu tiên sửa đúng và ổn định trước, sau đó mới tối ưu.
- Không thêm tính năng không cần thiết.

==================================================
1. TÊN VÀ MỤC TIÊU ĐỀ TÀI
==================================================

Tên đề tài:

"Thiết kế mạch đo giám sát thiết bị và phát hiện bất thường ứng dụng Machine Learning"

English:
"Industrial Equipment Monitoring and Machine Learning-Based Anomaly Detection System"

Mục tiêu hệ thống:

Motor DC có encoder
→ đo tốc độ/RPM
→ đo điện áp
→ đo dòng điện
→ tính công suất
→ giám sát trạng thái
→ phát hiện điều kiện bất thường
→ STM32 xử lý thời gian thực
→ sau này truyền dữ liệu qua RS485/Modbus
→ ESP32 làm IoT Gateway
→ PC/Backend lưu dữ liệu
→ Machine Learning dùng cho anomaly detection.

Giai đoạn hiện tại:
CHỈ TẬP TRUNG HOÀN THIỆN STM32 + motor + encoder + INA219.

Chưa cần triển khai ESP32, MQTT, Backend hoặc Machine Learning trong firmware hiện tại.

==================================================
2. KIẾN TRÚC HỆ THỐNG ĐÃ THỐNG NHẤT
==================================================

Kiến trúc 3 tầng:

TẦNG 1 - EDGE:
STM32F103C8T6 + FreeRTOS

Nhiệm vụ:
- điều khiển motor
- PWM
- encoder/RPM
- INA219
- bảo vệ
- lọc/xử lý dữ liệu
- giao tiếp UART/RS485 sau này

TẦNG 2 - GATEWAY:
ESP32

Nhiệm vụ sau này:
- nhận dữ liệu từ STM32 qua RS485/Modbus RTU
- Wi-Fi
- MQTT
- truyền dữ liệu lên backend

ESP32 hiện tại TẠM GÁC.

TẦNG 3 - BACKEND/ML:
PC/Laptop

Sau này:
- Python
- CSV/database
- dashboard
- scikit-learn
- anomaly detection

Các model dự kiến khảo sát:
- threshold/rule-based baseline
- Isolation Forest
- One-Class SVM
- có thể khảo sát thêm các model khác nếu dataset đủ lớn

Không triển khai ML trên STM32 ở giai đoạn hiện tại.

==================================================
3. VAI TRÒ CỦA STM32
==================================================

STM32 là Embedded Controller + Data Acquisition Unit.

STM32 chịu trách nhiệm:

1. PWM điều khiển DRV8871
2. Điều khiển chiều motor qua IN2
3. Đọc encoder
4. Tính RPM
5. Đọc INA219
6. Nhận:
   - voltage
   - current
   - power
7. Kiểm tra ngưỡng bảo vệ
8. Hiển thị LCD nếu LCD được sử dụng
9. Sau này truyền dữ liệu qua RS485/Modbus
10. Sau này chạy FreeRTOS

Không biến STM32 thành backend hoặc ML processor.

==================================================
4. PHẦN CỨNG
==================================================

MCU:
STM32F103C8T6

Motor:
GA25/25GA-370 DC geared motor có encoder.

Driver:
DRV8871

Current/Voltage/Power sensor:
INA219

Encoder:
AB incremental encoder của motor.

LCD:
LCD 16x2 I2C hiện đang có trong project.

Communication sau này:
MAX3485 3.3V → RS485.

IoT Gateway sau này:
ESP32.

Nguồn hệ thống:
12V DC.

Buck converter:
LM2596S được sử dụng cho nguồn logic khi cần.

KHÔNG được tự ý thay DRV8871 bằng L298N/TB6612/BTS7960.

KHÔNG được tự ý thay INA219 bằng ACS712.

==================================================
5. KIẾN TRÚC ĐO LƯỜNG
==================================================

Đại lượng chính:

- Voltage V
- Current I
- Power P
- RPM

INA219 đo điện áp bus và dòng thông qua shunt.

Công suất:

P = V × I

Nếu INA219 library đã có power calculation riêng:
- kiểm tra cách tính trong ina219.c / ina219.h
- không tạo thêm phép tính trùng hoặc sai đơn vị.

Đơn vị firmware mong muốn:

voltage:
V

current:
mA hoặc A, nhưng phải thống nhất nội bộ.

power:
mW hoặc W, nhưng phải thống nhất nội bộ.

rpm:
RPM

Không được trộn:
A ↔ mA
W ↔ mW
mà không có conversion rõ ràng.

==================================================
6. INA219
==================================================

Lựa chọn INA219 thay vì ACS712.

Lý do lựa chọn cần được hiểu là:
- đo dòng DC qua shunt
- giao tiếp I2C
- có thể đọc bus voltage
- có thể tính current
- có thể tính power
- phù hợp với kiến trúc đo lường hiện tại.

KHÔNG được viết trong code/document rằng:
"INA219 chính xác hơn ACS712"
nếu chưa có phép so sánh thực nghiệm cụ thể.

Mục tiêu thiết kế:
±2% FS là TARGET/PROPOSED, chưa được coi là kết quả thực nghiệm.

Nếu sử dụng:
Rshunt = 0.1 ohm

và dòng cực đại thiết kế:
Imax = 1.3 A

thì:

Vshunt_max = Imax × Rshunt
           = 1.3 × 0.1
           = 0.13 V
           = 130 mV

Nếu cấu hình PGA /4 có full-scale shunt voltage khoảng ±160 mV,
thì 130 mV nằm trong dải đo.

Độ phân giải shunt của INA219:
10 µV/LSB

Với Rshunt = 0.1 ohm:

I_resolution = 10 µV / 0.1 ohm
             = 0.1 mA

NHƯNG:

Không được kết luận:
"PGA /4 + shunt 0.1 ohm → đạt ±2% FS"

Chỉ được kết luận:
- dải đo phù hợp
- độ phân giải lý thuyết phù hợp

Sai số thực tế phải được kiểm chứng bằng calibration/measurement.

==================================================
7. INA219 CALIBRATION
==================================================

Phải kiểm tra trực tiếp file:

ina219.c
ina219.h

Không giả định calibration register.

Công thức tổng quát:

Calibration = trunc(0.04096 / (Current_LSB × Rshunt))

Trong đó:
- Current_LSB phụ thuộc thiết kế dải dòng
- Rshunt là giá trị shunt thực tế

KHÔNG được hard-code một giá trị Calibration nếu không chứng minh được nó tương ứng với:
- Rshunt
- Current_LSB
- dải dòng cần đo.

Nếu project đang dùng giá trị calibration cố định:
hãy kiểm tra và báo cáo:
1. giá trị hiện tại
2. Current_LSB
3. Rshunt
4. MaxExpectedCurrent
5. công thức tạo calibration
6. đơn vị current output

==================================================
8. ENCODER
==================================================

Code hiện tại đang giả định:

Encoder:
11 PPR / vòng motor

Gear ratio:
47:1

Số xung mỗi vòng trục ra:

11 × 47 = 517 pulses/rev

Nếu encoder được đếm x4:

517 × 4 = 2068 counts/rev

Đang sử dụng:

PULSES_PER_REV = 2068.0f

NHƯNG:
đây là THÔNG SỐ CẦN VERIFY.

Không được mặc định 2068 là đúng chỉ vì comment.

Phải kiểm tra:

1. Encoder thực tế là bao nhiêu PPR?
2. PPR tính ở motor shaft hay output shaft?
3. Gear ratio thực tế là bao nhiêu?
4. Timer encoder mode hiện tại có thực sự count x4 hay không?
5. TIM3 configuration hiện tại có đang sử dụng cả TI1 và TI2 đúng cách không?
6. Có cần polarity/falling edge để đạt x4 không?
7. Có cần input filter không?

Đặc biệt:
Code hiện tại có:

TIM_ENCODERMODE_TI1

nhưng lại giả định x4.

Hãy kiểm tra STM32F1 HAL/reference manual và cấu hình thực tế để xác định điều này có đúng hay không.

KHÔNG được sửa PULSES_PER_REV chỉ để làm RPM "trông đúng".

Nếu chưa xác định được encoder specification:
giữ giá trị hiện tại dưới dạng TBD/ASSUMPTION và yêu cầu xác nhận.

==================================================
9. CÔNG THỨC RPM
==================================================

Với sample period:

SAMPLE_PERIOD_MS = 100 ms

t = 0.1 s

RPM:

RPM = delta_count / counts_per_rev × 60 / 0.1

RPM = delta_count × 600 / counts_per_rev

Code hiện tại:

rpm = delta_pulse × 600 / PULSES_PER_REV

Công thức này chỉ đúng nếu:
- delta_pulse là số count thực tế trong 100 ms
- PULSES_PER_REV đúng với cấu hình encoder counting.

Không tự ý thay công thức trước khi xác minh encoder mode.

==================================================
10. SAMPLE RATE
==================================================

Hiện tại:

SAMPLE_PERIOD_MS = 100

→ sampling rate = 10 Hz.

Đây là giá trị V1 được chấp nhận cho:
- RPM
- INA219
- protection
- LCD

PWM frequency KHÔNG liên quan đến sampling frequency.

PWM:
20 kHz mục tiêu.

Sampling:
10 Hz V1.

Không được nhầm:
20 kHz PWM
với
10 Hz measurement sampling.

Nếu sau này cần sampling nhanh hơn:
phải dựa trên yêu cầu dữ liệu/thí nghiệm, không tự ý tăng.

==================================================
11. PWM
==================================================

Kiến trúc đã thống nhất:
PWM target = 20 kHz.

Code hiện tại đang:

System clock = 72 MHz

Prescaler = 71

ARR = 999

Do đó:

f_PWM = 72 MHz / ((71 + 1) × (999 + 1))
      = 1 kHz

ĐÂY LÀ MỘT MÂU THUẪN CẦN SỬA.

Mục tiêu:

f_PWM = 20 kHz

Cần tính lại TIM2 PSC/ARR dựa trên clock timer thực tế.

Không tự ý giả định timer clock nếu chưa kiểm tra:
- APB1 clock
- timer clock multiplication trên STM32F103
- TIM2 clock thực tế.

Sau khi tính:
hãy báo rõ:

Timer clock =
PSC =
ARR =
PWM frequency =
Resolution/duty range =

Duty cycle phải được tính nhất quán.

Ví dụ:
Duty = CCR / (ARR + 1)

hoặc theo quy ước đang dùng trong project,
nhưng phải thống nhất.

==================================================
12. DRV8871
==================================================

DRV8871 có:
- IN1
- IN2

Thiết kế hiện tại:
IN1 = PWM
IN2 = direction/control GPIO

Motor_Control(dir, duty)

Thuận:
IN1 = PWM
IN2 = LOW

Nghịch:
IN1 = PWM
IN2 = HIGH

Hãy kiểm tra:
- đúng với datasheet DRV8871
- đúng pin mapping trong CubeMX
- đúng pin mapping trong main.h
- đúng timer channel.

KHÔNG được tin comment nếu comment nói PA1 nhưng CubeMX/project thực tế sử dụng chân khác.

Phải xác định:
PWM pin thực tế =
GPIO port/pin =
TIM =
Channel =

Sau đó mới sửa code.

==================================================
13. BẢO VỆ
==================================================

Hiện tại có 2 cấp:

WARNING:
current > 2.0 A
hoặc voltage < 10.5 V

CRITICAL:
current > 4.5 A
hoặc voltage < 9.5 V

NHƯNG các giá trị này chưa được coi là final hardware limits.

Motor specification trong code đang ghi:

No-load = 0.14 A
Rated = 0.6 A
Stall = 4 A

Phải kiểm tra nguồn gốc các thông số này.

Không được tự ý kết luận:
CRITICAL_CURRENT_A = 4.5 A
là an toàn.

Nếu stall current thực tế là 4 A:
ngưỡng 4.5 A có thể không có ý nghĩa bảo vệ.

Phải phân biệt:

- motor datasheet current
- measured current
- warning threshold
- critical threshold
- driver current limit
- power supply current capability
- fuse rating

Sau khi audit:
đề xuất threshold theo dữ liệu thực tế,
nhưng đánh dấu [PROPOSED] nếu chưa đo.

==================================================
14. INA219 FAILURE HANDLING
==================================================

Nếu INA219 không kết nối:

Hiện tại code đưa:
voltage = 0
current = 0
power = 0

và protection return.

Cần đánh giá lại logic này.

Không nên để:
"sensor failure → current = 0 → hệ thống coi như không có dòng và tiếp tục chạy bình thường"

Sensor failure nên được xem là một trạng thái lỗi riêng.

Hãy thiết kế tối thiểu:

INA219_OK
INA219_ERROR

Khi sensor lỗi:
- không dùng giá trị 0 như dữ liệu đo thật
- đặt sensor fault flag
- có thể dừng motor hoặc đưa về safe state tùy kiến trúc
- LCD/UART phải có khả năng báo lỗi

Không tự ý thay đổi safety policy nếu chưa giải thích.

==================================================
15. MOTOR STARTUP
==================================================

Code hiện tại có:

Motor_Control(1, PWM_DUTY_100);

sau đó:

Motor_Stop();

trong initialization.

Hãy audit đoạn này.

Mục tiêu:
- không tạo xung chạy motor ngoài ý muốn khi khởi động
- motor phải ở trạng thái safe trước khi sensor initialization hoàn tất
- chỉ chạy motor khi firmware đã xác định trạng thái hệ thống hợp lệ.

Không được để motor tự chạy 100% chỉ vì initialization.

==================================================
16. MAIN LOOP HIỆN TẠI
==================================================

Code hiện tại đang dùng:

while(1)

với:

1. Motor control
2. HAL_Delay(100 ms)
3. Read_Encoder()
4. Read_INA219()
5. Check_Protection()
6. Update_LCD()

Đây là firmware polling/bare-metal hiện tại.

Kiến trúc dự án định hướng FreeRTOS.

Tuy nhiên:

KHÔNG được chuyển sang FreeRTOS ngay chỉ để "đúng kiến trúc".

Trước tiên:
- làm cho bare-metal hiện tại hoạt động ổn định
- sửa PWM
- sửa encoder
- sửa INA219
- sửa protection
- kiểm tra measurement

Sau khi hardware path ổn định:
mới refactor sang FreeRTOS.

==================================================
17. FREE RTOS KIẾN TRÚC DỰ KIẾN
==================================================

Khi chuyển sang FreeRTOS:

Task_PWM:
- PWM hardware timer chạy 20 kHz
- KHÔNG cần task software 20 kHz.

Task_Sens:
- khoảng 100 ms
- đọc encoder
- INA219
- tính RPM/V/I/P

Task_Prot:
- kiểm tra protection
- event/data driven
- không busy-loop vô hạn
- phải block/yield khi không có việc.

Task_Comm:
- sau này UART/RS485/Modbus
- khoảng 100 ms hoặc theo protocol requirement.

LCD:
có thể task riêng hoặc cập nhật theo data-ready/event.

Không sử dụng delay blocking dài trong task nếu có thể dùng:
vTaskDelay()
vTaskDelayUntil()

==================================================
18. DATA STRUCTURE NÊN HƯỚNG TỚI
==================================================

Sau khi refactor:

struct hoặc typedef có thể chứa:

timestamp
rpm
voltage
current
power
warning_flag
critical_flag
sensor_status
motor_state

Ví dụ conceptual:

MotorData_t

{
    float rpm;
    float voltage_V;
    float current_A;
    float power_W;
    uint8_t warning;
    uint8_t critical;
    uint8_t sensor_ok;
};

Không cần tạo đúng struct này nếu project hiện tại đã có architecture tốt hơn.

Ưu tiên:
- đơn giản
- thread-safe
- dễ truyền qua Modbus sau này.

==================================================
19. FILTERING
==================================================

Không được thêm filter chỉ để làm số đẹp.

RPM/current có thể nhiễu do:
- PWM
- motor commutation
- EMI
- encoder
- wiring.

Nếu thêm filtering:
phải xác định:
- raw value
- filtered value
- filter type
- sampling rate
- latency.

Ưu tiên V1:
raw measurement
→ validation
→ optional lightweight filter
→ protection
→ logging.

Không làm smoothing quá mạnh vì sẽ ảnh hưởng anomaly detection và response time.

==================================================
20. PHỤC VỤ MACHINE LEARNING
==================================================

Dữ liệu STM32 sau này sẽ được gửi lên PC.

Các feature chính:

timestamp
RPM
Voltage
Current
Power

Có thể bổ sung:
motor command/duty
operating condition/load
warning/critical state

Đặc biệt:
Không được để model chỉ học:
"current cao = anomaly"

vì current cao có thể là trạng thái bình thường khi tải cao.

Dataset phải phân biệt:
- normal
- different load conditions
- abnormal conditions

STM32 phải cung cấp dữ liệu ổn định và nhất quán để phục vụ dataset.

==================================================
21. NGUYÊN TẮC ĐÁNH GIÁ CODE
==================================================

Audit theo thứ tự:

A. BUILD
- project có compile không?
- warning?
- undefined symbols?
- linker issue?

B. HARDWARE CONFIG
- clock
- timer
- PWM
- GPIO
- I2C
- encoder

C. MEASUREMENT
- INA219
- calibration
- unit
- RPM calculation

D. SAFETY
- startup
- current protection
- voltage protection
- sensor failure

E. TIMING
- sampling
- blocking delay
- timer frequency

F. ARCHITECTURE
- bare metal hiện tại
- khả năng chuyển FreeRTOS

G. CODE QUALITY
- duplicate code
- magic numbers
- naming
- state handling
- error handling

==================================================
22. QUY TẮC KHI SỬA CODE
==================================================

Trước khi sửa:

1. Scan toàn bộ project.
2. Đọc:
   - main.c
   - main.h
   - stm32f1xx_hal_msp.c
   - ina219.c
   - ina219.h
   - lcd_i2c.c
   - lcd_i2c.h
   - file CubeMX .ioc nếu có
   - linker/startup nếu cần.
3. Xác định tất cả peripheral/pin/timer.
4. Tìm mọi reference tới:
   - TIM2
   - TIM3
   - I2C1
   - UART
   - motor_dir
   - INA219
   - encoder
   - PWM.
5. Tạo audit report trước.

Không sửa chỉ main.c nếu nguyên nhân nằm ở:
- CubeMX configuration
- MSP
- driver INA219
- header
- timer configuration.

==================================================
23. OUTPUT BẮT BUỘC TRƯỚC KHI SỬA
==================================================

Trước khi thay đổi code, hãy trả về:

### A. Current architecture
Tóm tắt kiến trúc hiện tại.

### B. Confirmed facts
Các thông số chắc chắn lấy được từ code/project.

### C. Contradictions
Ví dụ:
- PWM comment = 20 kHz nhưng actual = 1 kHz
- encoder assumed x4 nhưng timer mode có thể không phải x4
- pin trong comment khác pin thực tế
- sampling rate 10 Hz
- FreeRTOS architecture nhưng code hiện tại bare-metal

### D. Risks
Các lỗi có thể ảnh hưởng:
- motor
- measurement
- safety
- dataset

### E. Proposed fixes
Danh sách sửa theo priority:

P0 = lỗi ảnh hưởng hardware/safety/measurement
P1 = lỗi chức năng
P2 = optimization
P3 = code cleanup

KHÔNG thực hiện P2/P3 trước khi P0/P1 ổn định.

==================================================
24. KHÔNG ĐƯỢC TỰ Ý LÀM
==================================================

Không được:

- thay STM32
- thay DRV8871
- thay INA219
- thay motor
- thêm cảm biến mới
- thêm FPGA
- thêm ML vào STM32
- thêm ESP32 vào firmware hiện tại
- thêm RTOS trước khi hardware path ổn định
- thay pin mapping chỉ vì thấy pin khác "đẹp hơn"
- thay encoder PPR chỉ để RPM đúng với con số mong muốn
- thay threshold mà không ghi rõ cơ sở
- hard-code INA219 calibration mà không tính từ Rshunt/Current_LSB
- giả định ±2% FS đã đạt chỉ từ lý thuyết
- tự động tạo một kiến trúc software quá phức tạp.

==================================================
25. MỤC TIÊU SAU KHI SỬA
==================================================

Firmware V1 cần đạt:

1. STM32 boot an toàn.
2. Motor không tự chạy ngoài ý muốn.
3. PWM thực tế = 20 kHz.
4. Duty control đúng.
5. Direction control đúng.
6. Encoder đọc ổn định.
7. RPM calculation đúng với encoder configuration thực tế.
8. INA219 nhận diện đúng.
9. Calibration đúng.
10. Voltage/current/power đúng đơn vị.
11. Sampling = 100 ms / 10 Hz cho V1.
12. Protection hoạt động đúng.
13. Sensor failure được phát hiện.
14. LCD không làm ảnh hưởng timing nghiêm trọng.
15. Code sẵn sàng refactor sang FreeRTOS.
16. Data structure phù hợp để sau này gửi Modbus/RS485.
17. Không làm thay đổi kiến trúc phần cứng đã thống nhất.

==================================================
26. CÁCH LÀM VIỆC
==================================================

Làm theo 3 phase:

PHASE 1 — AUDIT
Không sửa code.
Scan project và báo cáo vấn đề.

PHASE 2 — FIX
Sau khi xác định nguyên nhân:
sửa các lỗi P0/P1.

Mỗi thay đổi phải ghi:
- file
- function/section
- vấn đề
- thay đổi
- lý do kỹ thuật.

PHASE 3 — VERIFY
Kiểm tra:
- build
- warnings
- timer calculation
- GPIO mapping
- INA219 calibration
- encoder calculation
- safety logic.

Nếu có thông số chưa thể xác minh:
ghi rõ:

[VERIFY REQUIRED]

Không được tự bịa giá trị.

Nếu một comment trong code mâu thuẫn với cấu hình thực tế:
ưu tiên cấu hình thực tế sau khi kiểm tra toàn bộ project,
và báo cho tôi biết comment nào cần sửa.

BẮT ĐẦU BẰNG PHASE 1 — AUDIT.
CHƯA ĐƯỢC SỬA CODE NGAY.