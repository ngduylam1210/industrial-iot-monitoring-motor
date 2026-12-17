# Đặc tả thiết kế đã xác nhận

Thiết kế hiện hành WEB-004 theo yêu cầu mới: dark solid charcoal/slate,
không gradient/blur/glow, kể cả SVG motor; các nút dùng highlight và bóng
cạnh cứng không blur, nhấn xuống 3 px, active/locked và focus rõ. Account
Menu dùng dialog desktop/sheet mobile; thông tin người dùng, đổi mật khẩu,
đăng xuất và truy cập quản trị được gom vào đó. Login/Admin dùng cùng theme.
Các bảng màu kem, sáng/tối và thiết kế cũ phía dưới là hồ sơ trước thay đổi.

WEB-002, 2026-12-14: màn hình mặc định hiện theo `ui-ux.jpg`, nền kem/xanh
lá và bốn KPI phần cứng thực. Xem [thiết kế và vận hành mới](NEW_DASHBOARD.md).
Đặc tả bên dưới giữ làm hồ sơ UI-001/mô phỏng trước đây.

Bổ sung WEB-002 theo yêu cầu chủ dự án: nút nổi có gờ đáy và hành trình
nhấn 3 px; trạng thái chọn lấy từ readback. Điều hướng desktop bên trái,
điện thoại cố định đáy với bốn mục, vùng chạm tối thiểu 44 px và safe-area.

## Nguồn tham chiếu

- Chính: `../../designs/templates/templates_design.png` — bố cục ghép khối, sidebar hẹp, nền than chì, khung sáng.
- Phụ: `../../designs/templates/templates_motor_detection.png` — khung xám mờ, thẻ bo lớn, lựa chọn viên thuốc, điểm nhấn trắng ngà, vòng cung có đầu tròn.
- Người dùng xác nhận phần phân tích thiết kế trong cuộc trao đổi ngày 08/11/2026.

Mã màu là ước lượng từ ảnh raster; không khẳng định có tệp thiết kế gốc hay nhận dạng được chính xác phông gốc. Phông triển khai được xác nhận: Be Vietnam Pro, hỗ trợ tiếng Việt.

## Khung bố cục

```text
Máy tính, từ 1280 px
┌──────────────────────────────────────────────────────────────────────┐
│ Logo / tên trạm       Trạng thái kết nối · Kết nối/ngắt · Sáng/tối · HP│
├─────┬────────────────────────────────────────────────────────────────┤
│     │ Tiêu đề tổng quan                         Trạng thái động cơ    │
│Điều │ Điện áp | Dòng | Công suất | RPM | PWM                        │
│hướng├─────────────────────────────────┬──────────────────────────────┤
│thu  │ Tín hiệu thời gian thực         │ Bảng điều khiển              │
│gọn  │ Điện áp / Dòng / Công suất      │ Chế độ, 4 nút, PWM, chiều    │
│     ├─────────────────────────────────┼──────────────────────────────┤
│     │ Động cơ / Trạng thái / Ngưỡng   │ Đồng hồ và thanh chỉnh PWM   │
│     ├─────────────────────────────────┴──────────────────────────────┤
│     │ Nhật ký sự kiện, tìm kiếm, lọc cảnh báo, xuất CSV                │
└─────┴────────────────────────────────────────────────────────────────┘

Máy tính bảng, 768–1279 px
KPI 3 cột × 2 hàng; các nhóm nội dung chính dùng 2 cột.

Điện thoại, dưới 768 px
Header → điều hướng gọn → tiêu đề/cảnh báo → điều khiển → KPI 2 cột
→ biểu đồ → động cơ → PWM → nhật ký.
Thanh thao tác nhanh cố định ở đáy, có vùng đệm để không che nội dung.
```

## Thông số

- Nền trang `#1b1b1b`; nền khung `#252525`; nền thẻ `#333333`.
- Chữ `#f4f4ef`; nhấn `#f6f7e4`; đường khung `#deded6`.
- Cảnh báo hổ phách; lỗi và dừng khẩn màu đỏ.
- Khung ngoài bo 30 px; cụm ghép khối bo 28 px; thẻ bo 19–21 px.
- Khe phân cách sáng 7 px trong cụm biểu đồ/điều khiển/động cơ/PWM.
- Nút viên thuốc, biểu tượng tròn; nét Lucide mảnh, không dùng emoji.
- Chế độ sáng giữ nguyên bố cục, chuyển sang trắng ngà và chữ than chì.
- Biểu đồ cao tối thiểu 240–245 px, thanh so ngưỡng cao tối thiểu 88 px.

## Trạng thái tương tác

Nút có nền/viền mặc định, thay đổi khi rê chuột, co nhẹ khi nhấn, giảm tương phản khi bị khóa, vòng quay khi chờ phản hồi và vòng lấy nét bàn phím. Điều khiển dùng `button`, `input range` và hộp thoại `dialog` gốc để giữ hành vi Enter/Space, phím mũi tên, Escape và khóa lấy nét phù hợp.

Màu trạng thái luôn đi kèm chữ hoặc biểu tượng; lỗi không được thể hiện bằng màu sắc đơn thuần. Không thêm hình nền ảnh môi trường để tránh cạnh tranh với dữ liệu; ánh sáng nền nhẹ lấy từ ảnh chính. Minh họa động cơ được vẽ bằng SVG trong mã nguồn, không biểu thị sơ đồ đấu dây đã được xác thực.
