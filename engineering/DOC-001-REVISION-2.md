# DOC-001 — Bản sửa 2 theo báo cáo kỹ thuật gốc

Trạng thái: VERIFIED_DOCUMENTS_PENDING_OWNER_REVIEW_AND_GIT.

## Phạm vi yêu cầu mới

Chủ dự án yêu cầu biên tập bản chính theo cấu trúc/văn phong báo cáo Học máy gốc;
giữ năm chương, lời mở đầu, mục lục, danh mục hình/bảng và tài liệu tham khảo;
đổi môn/đề tài trên bìa; tập trung thiết kế IoT, giảm ML và gom các hạn chế vào cuối.
Chỉ đạo mới thay yêu cầu trước đó về giữ nguyên chữ trên bìa. File nguồn giữ nguyên.

## Thực hiện

- Dùng báo cáo gốc làm nền định dạng: khung, logo, bảng thông tin tác giả, lề và
  họ style tiêu đề/nội dung; cập nhật tên môn và đề tài trên hai bìa.
- Viết lại lời mở đầu và năm chương theo mạch đồ án kỹ thuật; bỏ phần tóm tắt,
  danh mục viết tắt riêng và phụ lục thêm của lần bàn giao đầu.
- Trọng tâm: phần cứng/firmware → USB/gateway → API/Web → Internet và lưu trữ;
  giải thích tài khoản, ACK/readback, mất dữ liệu và liên động trong phần thiết kế.
- Giới hạn bàn thử, DIR, Flash, INA219, cloud và dữ liệu ML được gom ở Mục 5.2.
- Sao nguyên nội dung ba bảng gốc: thành phần dữ liệu (block 305), so sánh mô hình
  (319), ma trận nhầm lẫn (324). Giữ ảnh gốc INA219/encoder/DRV8871/schematic,
  biểu đồ Precision–Recall–F1 và ma trận nhầm lẫn; thêm sơ đồ luồng Web/gateway.
- Tên đề tài mới: “Thiết kế hệ thống IoT giám sát và điều khiển động cơ”.
- Không thay sản phẩm, firmware, dữ liệu, tài khoản hay tiến trình vận hành.

## Kết quả kiểm tra

- Bản chính: `current/baocao-moi/02_BAO_CAO_THIET_KE_HE_THONG_IOT.docx`, **35 trang**,
  5 chương, 11 hình và 9 bảng nội dung (ngoài hai bảng thông tin bìa).
- Microsoft Word chạy ẩn cập nhật ba trường mục lục/danh mục, số trang và xuất PDF.
- Đối chiếu từng ô của ba bảng số liệu với nguồn: PASS.
- Sáu ảnh PNG được chọn từ bản gốc vẫn được nhúng nguyên byte sau Word save: PASS.
- Hai biểu thức toán hiệu chuẩn/RPM giữ nội dung và cấu trúc tử/mẫu: PASS.
- Hai bìa chỉ thay chữ môn/đề tài; bảng thông tin tác giả và lề giữ nguyên: PASS.
- Đúng năm chương, không tóm tắt/phụ lục thêm; gói DOCX/field/bounds PDF: PASS.
- Xem ảnh tổng hợp toàn bộ 35 trang; không có trang rỗng hoặc chữ tràn trang.
- SHA-256 nguồn giữ nguyên:
  `91f326289f5512d9296143a3e56c739a599ecf3b28ceed2f6a3584189186cd72`.

Nguồn biên tập: `current/baocao-moi/nguon/02_bao_cao_iot_chinh_sua.md`.
Builder: `sua_bao_cao_theo_ban_goc.py`; renderer: `ket_xuat_ban_chinh_sua.py`;
QA: `kiem_tra_ban_chinh_sua.py`. Kết quả, PDF và contact sheets ở
`current/baocao-moi/kiem-tra/ban-chinh-sua/`. Bản chính lần đầu được lưu trong
`current/baocao-moi/luu-tru/`, tránh mất nội dung khi thay bản.

Không chạy lại kiểm thử firmware/Web vì đây là thay đổi tài liệu. Các số kiểm thử
trong báo cáo được tổng hợp từ hồ sơ hiện có, không phải ca mới chạy trong nhiệm vụ.
Chưa có commit; không đóng trạng thái P0 hoặc nghiệm thu phần cứng. Commit đề xuất:
`DOC-001: revise IoT report using original technical report style and results`.
