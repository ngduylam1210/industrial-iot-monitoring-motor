# Hồ sơ kiểm tra dashboard

WEB-004: xem [biên bản dark solid và Account Menu](../../../engineering/WEB-004-VERIFICATION.md)
cho trạng thái build, kiểm tra focus, nút nổi, auth/API và responsive hiện hành.

WEB-002, 2026-12-14: bản mới build thành công và đã chạy Chrome; xem
[biên bản hiện hành](../../../engineering/WEB-002-VERIFICATION.md).
Các ghi nhận bị chặn bên dưới là lịch sử của những phiên triển khai cũ.

## Cập nhật sau di chuyển ORG-001 — 15/11/2026

- Vị trí mới: `current/dashboard/` tại gốc dự án.
- `node --test tests/core.test.ts`: 15/15 PASS sau di chuyển.
- `node node_modules/typescript/bin/tsc -b`: PASS; đã có đủ phụ thuộc để kiểm tra kiểu.
- `npm run build`: TypeScript chạy thành công, Vite dừng khi esbuild tạo tiến
  trình con với lỗi `spawn EPERM`. Không có bằng chứng build hoặc trình duyệt thành công.
- Các kết quả ngày 08/11 dưới đây được giữ nguyên như lịch sử. Chặn hiện tại
  của build là quyền tạo tiến trình, không còn là thiếu TypeScript.
- Chi tiết và log: `../../../engineering/ORG-001-VERIFICATION.md`.

Ngày: 08/11/2026. Hạng mục: UI-001.

## Kiểm tra đã thực hiện

| Mã       | Nội dung                                                                                                  | Kết quả | Bằng chứng                                                         |
| -------- | --------------------------------------------------------------------------------------------------------- | ------- | ------------------------------------------------------------------ |
| T-WEB-01 | Hợp đồng phép đo và trạng thái                                                                            | ĐẠT     | 5 ca trong `tests/core.test.ts`                                    |
| T-WEB-02 | Bộ mô phỏng: chạy/tạm dừng, ưu tiên dừng khẩn, khóa/reset, ngắt kết nối, PWM, chiều, chế độ, mất cảm biến | ĐẠT     | 10 ca trong `tests/core.test.ts`                                   |
| T-WEB-03 | Phân tích cú pháp TypeScript/TSX                                                                          | ĐẠT     | Babel parser 7.29.12: 24 tệp nguồn/kiểm thử, không lỗi cú pháp     |
| T-WEB-04 | Chuyển đổi cú pháp TypeScript sang JavaScript                                                             | ĐẠT     | TypeScript có sẵn trong IDE: 22 tệp nguồn, không chẩn đoán cú pháp |

Lệnh kiểm thử lõi đã chạy độc lập:

```powershell
node --test tests/core.test.ts
```

Kết quả gần nhất: **15 kiểm thử đạt, 0 thất bại, 0 bỏ qua**. Một lần chạy lệnh kiểm thử ghép cùng tác vụ khác bị môi trường từ chối tạo tiến trình (`spawn EPERM`); chạy lại lệnh kiểm thử độc lập đã đạt toàn bộ. Đây là lỗi môi trường, không được giấu khỏi hồ sơ.

Phân tích/chuyển đổi cú pháp không thay thế kiểm tra kiểu toàn dự án và không chứng minh giao diện đã chạy trong trình duyệt.

Kiểm tra mở rộng sau khi định dạng mã: **26 tệp TypeScript/TSX** gồm cấu hình, không lỗi cú pháp và không thiếu đường dẫn import nội bộ; PostCSS phân tích `src/styles.css` thành công.

Đã thử `npm run build`; lệnh dừng tại `tsc` chưa được cài (`'tsc' is not recognized`). Chưa có bản dựng `dist/` và chưa thể suy luận rằng kiểm tra kiểu toàn dự án đã đạt.

## Các bước còn chờ

| Nội dung                                            | Trạng thái              | Điều kiện tiếp tục                                                                                         |
| --------------------------------------------------- | ----------------------- | ---------------------------------------------------------------------------------------------------------- |
| Cài phụ thuộc bằng npm                              | BỊ CHẶN                 | Mặc định npm ngoại tuyến; thiếu gói trong cache. Thử tải trực tuyến bị `ECONNREFUSED`                      |
| `npm run build` và kiểm tra kiểu đầy đủ             | CHƯA ĐẠT ĐIỀU KIỆN CHẠY | Cần cài đủ phụ thuộc                                                                                       |
| Kiểm thử tương tác bằng Playwright                  | CHƯA CHẠY               | Cần `@playwright/test` và bản ứng dụng phục vụ thành công                                                  |
| Kiểm tra 1440/1280/1024/768/390/320 px, sáng và tối | CHƯA CHẠY               | Kịch bản có trong `tests/browser/dashboard.spec.ts`, chưa có ảnh chụp chứng minh                           |
| Đóng gói, đồng bộ nguồn và xuất bản Sites           | CHƯA THỰC HIỆN          | Cần bản dựng hợp lệ trong `dist/`; đã lưu định danh site riêng tư trong `.openai/hosting.json` để dùng lại |
| Tích hợp phần cứng thực                             | NGOÀI PHẠM VI HIỆN TẠI  | Cần gateway/giao thức đã được xác minh và nghiệm thu an toàn                                               |

## Trình tự xác nhận sau khi cài thư viện

```powershell
npm run build
npm run test:e2e
```

Đối chiếu ảnh tại `test-results/dashboard-<width>-<theme>.png` với hai PNG tham chiếu. Kiểm tra thêm phông tiếng Việt, tooltip, trạng thái đang xử lý, thông báo lỗi và biểu đồ khi thu gọn sidebar.

Chỉ cập nhật UI-001 thành hoàn thành khi các tiêu chí nghiệm thu và bằng chứng cần thiết đã có. Không thay đổi trạng thái P0 phần cứng dựa trên kết quả của dashboard mô phỏng.
# Kiểm chứng hiện hành WEB-005

Xem [biên bản IoT Monitoring](../../../engineering/WEB-005-VERIFICATION.md):
51 Python PASS/2 ARM SKIP, 15 core, production build, 31 Chrome và 3 ca cuối PASS;
PS parser/BOM/harness PASS. Named/Supabase thật và bo vật lý chưa nghiệm thu.
URL hiện hành `/iot-monitoring/`; các biên bản phía trên giữ vai trò lịch sử.
