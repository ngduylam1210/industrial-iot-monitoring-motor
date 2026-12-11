# Dữ liệu gốc

- `measurements/`: CSV đo gốc; `collect_data.py` và `read_motor_usb.py` ghi file mới vào đây.
- `reference-xlsx/`: ba file XLSX đầu vào lịch sử, giữ nguyên byte.
- `realtime_logs/`: log realtime V4 và log lỗi riêng; script inference ghi phiên mới tại đây.

Giữ nguyên timestamp, số đo và nhãn đã ghi. Làm sạch hoặc chia tập phải tạo
file khác trong `../in-progress/`, không ghi đè dữ liệu gốc.

Các file XLSX được lưu dưới vai trò đầu vào gốc của pipeline cũ; việc di chuyển
không bổ sung xác nhận mới về nguồn gốc thực nghiệm của chúng.
Normal V3 và Normal tải nhẹ/vừa V2 được xác định là dữ liệu sinh bằng mã, nên
nằm trong `archived/v3/data/in-progress/generated-normal/` và
`archived/v2/data/in-progress/generated-normal/` tại gốc dự án.
