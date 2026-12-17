# DOC-001 — Báo cáo môn Thiết kế hệ thống IoT, 2026-12-15

Bản chính hiện hành là bản sửa 2 (35 trang), theo phản hồi mới về văn phong và bìa.
Xem DOC-001-REVISION-2.md. Các thông số 37 trang/giữ nguyên chữ trên bìa bên dưới
mô tả lần bàn giao đầu; đã được thay thế trong bản chính hiện tại.

Trạng thái: VERIFIED_DOCUMENTS_PENDING_OWNER_REVIEW_AND_GIT.
Phạm vi được chủ dự án yêu cầu: khảo sát báo cáo Word cũ và dự án thực tế,
xây dựng đủ ba DOCX tại `current/baocao-moi`; giữ đúng năm chương và giữ nguyên
bìa nguồn theo chỉ đạo bổ sung. Không thay firmware, kiến trúc hoặc phần cứng.

## Tiêu chí và khảo sát

- Đọc đủ báo cáo gốc: 399 đoạn, 11 bảng, 16 đối tượng hình; trích xuất 410 khối
  văn bản/bảng, đọc biểu thức OMML và xem media gốc. Giữ tên đề tài theo bìa.
- Đối chiếu AGENTS/state/backlog/Sprint, ADR/rủi ro/nhật ký, firmware/CDC,
  agent/web/auth/cloud, giao diện/polling/điều khiển, launcher, registry và kết quả ML.
- Phân biệt USB CDC với UART vật lý; HTTP/REST polling với adapter WebSocket kế thừa;
  HTTPS trình duyệt, HTTP/2 connector và origin HTTP loopback.
- Không coi ESP32, MQTT, Named Tunnel, Supabase thực hay bàn thử lệnh là đã hoàn thành.
- Giảm ML xuống nguyên lý, tích hợp và một kết quả offline kèm giới hạn. Không suy
  Recall 100% trên tập cũ thành mọi lỗi thực; công bố nội suy, nguồn và phiên liên quan.
- Giữ rủi ro DIR PB0/PA1, Flash C8/linker, lỗi đọc dòng INA219, tham số đo và bench.
- Giữ sự cố 502 ở đúng mức log mất edge/reconnect, không tự gán nguyên nhân mạng gốc.

Nguồn công khai đã xác minh trực tuyến: datasheet TI INA219/DRV8871, ST STM32F103,
RFC 9110, Microsoft gateway, Python HTTP server, SQLite, scikit-learn, Espressif và
Cloudflare Tunnel/Quick Tunnel/502. Danh mục 19 nguồn của báo cáo chính gồm 12 nguồn
công khai và 7 nhóm hiện vật nội bộ; không dùng tài liệu lý thuyết làm bằng chứng bench.

## Tài liệu bàn giao

1. `01_DE_XUAT_CAU_TRUC_BAO_CAO.docx`: **7 trang**, cấu trúc năm chương, phân bổ,
   bảng đối chiếu nội dung cũ–mới và ma trận nguồn/luận điểm.
2. `02_BAO_CAO_THIET_KE_HE_THONG_IOT.docx`: **37 trang**, gồm hai bìa giữ nguyên,
   mở đầu/tóm tắt/mục lục/danh mục, đúng năm chương, tham khảo và phụ lục không đánh
   thành chương thứ sáu. Có 9 hình: 7 sơ đồ hiện hành/luồng/log, ảnh bo lịch sử và ảnh
   dashboard từ kiểm thử API giả lập có nhãn rõ. Có 8 bảng nội dung, cộng 2 bảng bìa.
3. `03_NHUNG_NOI_DUNG_CAN_BO_SUNG.docx`: **7 trang**, thông tin cần xác nhận,
   P0/bench/mạng/cloud/ML và yêu cầu ảnh, dữ liệu thử cần bổ sung theo vị trí báo cáo.

Nguồn Markdown, builder, hình và manifest ở `current/baocao-moi/nguon/`.
PDF đối chiếu, ảnh tổng hợp các trang và kết quả Word ở `current/baocao-moi/kiem-tra/`.
Python-docx được dùng theo quyền lựa chọn thư viện Python của chủ dự án; skill docxkit
được đọc để tham khảo quy trình nguồn/QA, nhưng không dùng CLI vì contract chỉ hỗ trợ
zh-CN và mẫu Trung Quốc. Không chỉnh Word nguồn hoặc áp mẫu Trung Quốc cho báo cáo.

## Kiểm tra đã thực hiện

- Tạo DOCX từ nguồn, mở và cập nhật trường bằng Microsoft Word chạy ẩn; có ba mục lục
  tự động trong bản chính (nội dung/hình/bảng); kết xuất cả ba sang PDF thành công.
- Đối chiếu trực quan các trang qua contact sheet; chỉnh giữ bảng ngắn, chữ sơ đồ,
  ảnh dashboard và khung bìa. Không có trang rỗng hoặc văn bản vượt trang A4 theo QA.
- **Hai bìa trùng từng pixel** khi kết xuất cùng Word và cùng mức raster với bìa nguồn.
  Giữ cả nhãn môn Học máy vì người dùng yêu cầu giữ nguyên bìa; phần thân theo môn IoT.
- SHA-256 báo cáo gốc trước/sau:
  `91f326289f5512d9296143a3e56c739a599ecf3b28ceed2f6a3584189186cd72`.
- Kiểm tra gói ZIP/DOCX, năm chapter style, chín caption hình, ba field TOC, phạm vi
  số nguồn [1]–[19], không lỗi bookmark/reference hoặc placeholder field: PASS.
- Nguồn kỹ thuật có manifest hash; tệp tài khoản, `.env`, cookie/token không được đọc,
  sao chép hoặc đưa vào báo cáo. Không mở COM hoặc gửi lệnh motor trong công việc này.
- Kết quả máy đọc: `current/baocao-moi/KIEM_TRA_TAI_LIEU.json`; lệnh QA:
  `python -X utf8 current/baocao-moi/nguon/kiem_tra_cuoi.py`.

Không chạy lại suite firmware/API/trình duyệt vì không đổi sản phẩm; các con số suite
trong báo cáo là kết quả hồ sơ trước, đã ghi rõ nguồn/phạm vi, không tuyên bố chạy mới.

## Giới hạn và truy vết

Chủ dự án nghiệm thu nội dung và tiêu chí học phần. Nhiệm vụ tài liệu không xác nhận
chấp nhận gateway PC theo rubric, không đóng P0 hoặc thực hiện các phép đo còn thiếu.
Git có thay đổi có sẵn, chưa tạo commit. Không đánh dấu Done theo DoD khi chưa truy vết.
Commit đề xuất: `DOC-001: build five-chapter IoT report with unchanged original covers`.
