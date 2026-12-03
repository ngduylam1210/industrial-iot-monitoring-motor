# Có thể xem xét loại bỏ sau khi hoàn thiện

Các file được giữ nguyên, chưa xóa:

- `backups/pre-audit/`: bản sao lưu dữ liệu, model và script trước kiểm toán.
- `build-artifacts/motor/`: kết quả Debug/Release cũ; có thể tạo lại bằng CubeIDE.
- `firmware-patches/`: script PowerShell vá theo đường dẫn máy cũ; không phải quy trình build hiện tại.
- `firmware-backups/`: main.c.bak cũ.
- `workspaces/`: workspace lồng và đường dẫn cũ.
- `caches/`: cache npm/Python.
- `verification-tools/`: công cụ phân tích cú pháp tạm dùng trước đây.
- `tools/`: công cụ bên ngoài không thuộc firmware/runtime của dự án.

Chỉ dọn sau khi kiểm tra không còn phụ thuộc và đối chiếu manifest
`../engineering/ORG-001-moves.json`. Dữ liệu đo gốc và model lịch sử nằm trong
`current/` hoặc `archived/`, không được đánh đồng với cache có thể tạo lại.
