# Các phiên bản và hồ sơ cũ

| Thư mục | Vai trò |
|---|---|
| `v0/` | Model prototype và script sinh dữ liệu mẫu |
| `v1/` | Tiền xử lý V1, các tập chia và model/scaler V1 |
| `v2/` | Pipeline hybrid, kiểm thử, dữ liệu và model V2 |
| `v3/` | Nghiên cứu Normal V3, dữ liệu sinh theo session và các tập chia |
| `audits/2026-10-28/` | Báo cáo kiểm toán và manifest dữ liệu cũ |
| `research-index/` | Danh mục nghiên cứu trước khi sắp xếp; đường dẫn cũ là lịch sử |
| `design-records/` | Tài liệu thiết kế firmware cũ, có thông số đã thay đổi |
| `project-history/` | Lịch sử các công việc hoàn thành |

V4 đang được làm việc tại `../current/STM32_Project/` nên chưa chuyển vào đây.
Phiên bản trong bảng này là phiên bản Python/ML; firmware hiện tại vẫn là V1.

Mỗi phiên bản giữ dữ liệu dẫn xuất trong `data/in-progress/` và model riêng.
Dữ liệu đo gốc dùng chung được giữ tại `../current/STM32_Project/data/raw/`.
Các script dùng bộ tra đường dẫn `../current/tools/project_layout.py` để tìm
đúng tập dữ liệu, bao gồm những phụ thuộc lịch sử giữa V1, V2 và V3.

Việc lưu ở đây không có nghĩa mọi script đã được chạy lại. Xem bằng chứng
thực thi tại `../engineering/ORG-001-VERIFICATION.md`.
