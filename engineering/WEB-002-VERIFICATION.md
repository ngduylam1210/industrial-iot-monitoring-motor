# WEB-002 — Dashboard giám sát và điều khiển mới

Theo yêu cầu rút gọn giao diện của chủ dự án: bỏ banner “GIÁM SÁT & ĐIỀU
KHIỂN / TRẠM 01”, “Mọi chuyển động, trong tầm quan sát.” và phần mô tả.
Giữ trạng thái kết nối trong một hàng gọn. Bỏ thanh chọn nguồn, lựa chọn
mô phỏng, liên kết Dashboard trước và route demo/legacy; không xóa mã nguồn
lịch sử. Bỏ checkbox quyền mô phỏng trên Admin. Mọi kiểm tra xác thực,
phân quyền và điều khiển phần cứng giữ nguyên. Build production PASS.
Kiểm tra sau rút gọn: **22/22 kiểm thử Chrome PASS** (29,9 giây), gồm
đăng nhập/phân quyền, điều khiển ACK, dữ liệu, sáu kích thước sáng/tối và
cảm ứng dọc/ngang. Đã bỏ các kịch bản chỉ dành cho giao diện demo/chuyển
nguồn đã ngừng sử dụng. PyYAML state/backlog và diff-check PASS. Không mở COM.

Ngày: 2026-12-14. Trạng thái: **VERIFIED_SOFTWARE_PENDING_BENCH_AND_GIT**.
Chưa Done theo hợp đồng dự án: chưa có bằng chứng bàn thử và commit riêng.

## Bổ sung nút 3D và điều hướng đáy — 2026-12-14

Theo yêu cầu bổ sung của chủ dự án, đã kiểm tra lại ảnh `ui-ux.jpg`,
state/backlog/sprint, hồ sơ quyết định/rủi ro, component điều khiển,
polling/API và kiểu giao diện đang dùng trước khi sửa.

- Nút nổi có highlight, gờ đáy, bóng và hành trình nhấn 3 px. Vùng chạm
  từ 44 × 44 px; Chạy/Dừng trên điện thoại cao 52 px, xếp hai hàng.
  PWM trên điện thoại hẹp xếp ba cột. Nút disabled không có bóng nổi.
- `aria-pressed`, đèn và dòng trạng thái Chạy/Dừng lấy từ trạng thái STM32,
  không tự thay đổi khi nhấn hoặc khi chỉ nhận ACK. Trạng thái chờ có
  `aria-busy` và viền đứt. Giữ timeout, ưu tiên HALT và không retry RUN.
- Component `MonitorNavigation.tsx` dùng chung cho sidebar desktop và
  thanh cố định đáy mobile; cập nhật mục hiện tại theo vị trí cuộn.
  Thanh điều hướng không chứa lệnh motor. Hỗ trợ điện thoại xoay ngang
  qua media query cảm ứng; CSS chừa safe-area và khoảng cuối trang.
- `viewport-fit=cover` cho vùng an toàn thiết bị. Giữ phản hồi nhấn tĩnh
  khi bật giảm chuyển động; không sử dụng rung, âm thanh hoặc API bổ sung.

Kết quả cuối sau thay đổi:

| Kiểm tra | Kết quả |
|---|---|
| `npm.cmd run build` (TypeScript + Vite) | PASS, 2022 module, 4,83 giây |
| `npm.cmd run test:e2e` | **30 PASS**, Chrome, 48,0 giây |
| `node --test --test-isolation=none tests/core.test.ts` | **15 PASS** |
| PyYAML phân tích state/backlog và diff-check trong phạm vi thay đổi | PASS |
| Kích thước desktop/mobile, sáng và tối | 1440/1280/1024/768/390/320 px PASS |
| Cảm ứng dọc/ngang, nav đáy, vùng chạm ≥ 44 px, footer không bị che | 320×740, 390×844, 844×390 PASS |
| Nhấn giữ chuột và trạng thái theo readback | PASS: nút lún trước khi thả; chưa gửi lệnh khi giữ; ACK không tự bật trạng thái Chạy |

Lần kiểm thử đầu phát hiện CSS cũ `.monitor .button` giữ chiều cao 41 px
cho Thuận/Nghịch và PWM ở chế độ ngang. Đã sửa nguồn quy tắc thành 44 px;
kiểm thử thu hẹp 4/4 PASS rồi toàn bộ 30/30 PASS. Không hạ tiêu chí vùng chạm.

Đã xem ảnh nút đang nhấn, điện thoại có điều hướng đáy và màn hình tối.
Ảnh bổ sung trong `current/dashboard/test-results/`:
`monitor-button-pressed.png`, `monitor-touch-320.png`,
`monitor-touch-390.png`, `monitor-touch-844.png`.
Đây là Chrome giả lập cảm ứng với API fixture, không phải bo/điện thoại thật.
Safe-area riêng trên Safari/iPhone và thao tác với board vẫn VERIFY_REQUIRED.
Không thay mã firmware, agent, chân, timer, model hoặc ngưỡng trong lần bổ sung.
Commit đề xuất: `WEB-002: bổ sung nút nổi 3D và điều hướng đáy cho điện thoại`.

## Đối chiếu trước triển khai

Đã kiểm tra AGENTS, state/backlog/sprint, hồ sơ quyết định/rủi ro/đo lường,
README, tài liệu dashboard/API/triển khai và hướng dẫn debug. Đã xem ảnh
`current/designs/templates/ui-ux.jpg` bằng công cụ đọc ảnh.
Đối chiếu luồng đang hoạt động qua `main.c`, `main.h`, `.ioc`, MSP,
`ina219.c`, `usbd_cdc_if.c`, `motor_remote.inc`, agent/web và kiểm thử tương ứng;
kiểm tra dashboard React, store/mock/WebSocket và các kịch bản trình duyệt.

CONFIRMED_FROM_SOURCE: CSV `ms,mV,mA,mW,rpm`, chu kỳ 100 ms,
trạng thái `@STATE v=1`, lệnh điều khiển `M<id>`/`@ACK` của WEB-001,
PB13 bật ML, PB12 reset lỗi tại chỗ. Các mô tả UART sáu trường,
PA1 DIR và các giao thức WebSocket đề xuất trong tài liệu cũ không được
dùng để bật tính năng thật. Mã nguồn hiện dùng PB0 DIR; dây thật vẫn
VERIFY_REQUIRED. Không chỉnh hằng số RPM, PWM hoặc hiệu chuẩn INA219.

Repository đã có nhiều thay đổi chưa commit trước phiên này, gồm firmware,
agent, dataset và WEB-001; giữ nguyên các thay đổi đó. Thay đổi mới tại agent
trong WEB-002 chỉ tăng deque 120 → 600 mẫu; không đổi điều khiển hoặc ML.

## Kết quả triển khai

- Giao diện mới tại `/`, màu kem/xanh lá và thẻ bo tròn theo ảnh; sáng/tối
  lưu riêng, dùng font hệ thống và Georgia hỗ trợ tiếng Việt, không cần tải
  font ngoài cho màn hình mới. Giữ màn hình trước `/?legacy=1`, demo cũ
  `/?demo=1`; không tự chuyển nguồn khi mất agent.
- Bốn KPI V/I/P/RPM, biểu đồ riêng đơn vị 30/60 giây theo tick, trạng thái
  lỗi/retry/chạy/dừng, PWM đặt/đầu ra/chiều từ thiết bị, thông tin ML từ PC.
  Thiếu dữ liệu/cảm biến/cũ hiển thị `—`. Không bổ sung nhiệt độ hoặc
  các chế độ tự động/tạo lỗi không có trong firmware thật.
- Sửa lỗi mã hóa tiếng Việt trong component điều khiển/đăng nhập.
  Kiểm tra `accepted:true`, không cập nhật trạng thái dự đoán; khóa gửi
  lặp, HALT ưu tiên, phản hồi cũ không ghi đè kết quả mới, không retry RUN.
- Nhật ký 200 sự kiện trên trình duyệt với yêu cầu/ACK/lỗi, tìm kiếm,
  tab mẫu đo và xuất CSV. Dấu âm của số đo được giữ ở dạng số; chuỗi được
  escape bằng tiện ích CSV hiện có. Agent tiếp tục lưu log gốc trên PC.
- Hướng dẫn vận hành và phần thủ công ở
  [NEW_DASHBOARD.md](../current/dashboard/docs/NEW_DASHBOARD.md).

## Bằng chứng thực thi

| Kiểm tra | Kết quả |
|---|---|
| `npm.cmd run build` gồm TypeScript và Vite | PASS, bundle trong `current/dashboard/dist/` |
| Python `test_motor_agent.py` + `test_motor_web.py` | 23 PASS; 1 cảnh báo deprecation từ pytz |
| `node --test --test-isolation=none tests/core.test.ts` | 15 PASS |
| `npm.cmd run test:e2e` | 25 PASS, Chrome, 43,8 giây |
| Sau tinh chỉnh CSS: `npm.cmd run test:e2e -- monitor.spec.ts source-switch.spec.ts` | 13 PASS, 16,4 giây |
| Sau hoàn thiện CSV/nhật ký: `npm.cmd run test:e2e -- monitor.spec.ts` | 11 PASS, 15,3 giây; gồm tải CSV giữ RPM âm và một BOM |
| Build production cuối cùng sau hoàn thiện CSV/nhật ký | PASS, 2021 module, 5,35 giây |
| Phân tích `backlog.yaml`, `project_state.yaml` bằng PyYAML | PASS |
| `git diff --check` trong phạm vi dashboard/agent/tài liệu thay đổi | PASS; whitespace sẵn có ở `.settings/language.settings.xml` ngoài phạm vi giữ nguyên |
| Màn hình mới và demo ở 1440/1280/1024/768/390/320 px, sáng/tối | PASS, không tràn ngang |
| Đọc ảnh desktop/điện thoại bằng công cụ xem ảnh | Đã kiểm tra bố cục và chữ tiếng Việt |
| Nạp bo, đo thực hoặc điều khiển COM thật | CHƯA THỰC HIỆN |
| Xuất bản URL Internet | CHƯA THỰC HIỆN |

Lần chạy Playwright trong sandbox lỗi `spawn EPERM`; chạy lại với quyền
được cấp ngoài sandbox thành công. Không còn ghi kiểm thử trình duyệt là
BLOCKED đối với WEB-002. Các ghi chú bị chặn trước đây thuộc các phiên cũ.

Kiểm thử mới bao gồm đơn vị đo, thiếu/cũ/lỗi cảm biến, HALT khi RUN chờ,
phản hồi lỗi cũ không ghi đè HALT, timeout không tự gửi lại, đăng nhập,
reset PC không phát lệnh motor, khóa điều khiển khi mất agent và bố cục.
Python thêm kiểm thử giữ đủ 600 mẫu và xóa bộ đệm khi reconnect.

Ảnh sinh ra (không đưa vào Git):
`current/dashboard/test-results/monitor-1440-light.png`,
`monitor-390-light.png` và các kích thước/theme khác trong cùng thư mục.
Ảnh dùng fixture API, không phải số đo từ bo.

## Giới hạn và bàn giao phần cứng

Các P0 đang mở không được đóng bởi thay đổi UI. R-009 lỗi sentinel đọc
dòng INA219, R-017 dung lượng Flash/linker và R-018 giới hạn retry vẫn
theo hồ sơ rủi ro hiện có. Firmware và ngưỡng bảo vệ không thay đổi trong
phiên này. Không coi số 0 hay ACK là bằng chứng động cơ đã dừng vật lý.

Chủ dự án cần kiểm tra dây DIR PB0 so với ghi chú PA1 cũ, MCU/Flash,
build/nạp firmware có ACK, cắm USB/nguồn và xác nhận đúng COM; đo PWM,
chiều quay, coast/Dừng, interlock đổi chiều, lỗi cảm biến/quá dòng/điện áp,
HALT trong retry, mất Q/USB và reset PB12. Ghi kết quả vào TEST_LOG.
Đóng trình duyệt không tự dừng khi agent vẫn gửi Q; watchdog 3,5 giây
chỉ bao phủ mất Q với phiên RUN từ xa. LAN/HTTPS dùng hướng dẫn sẵn có.

Chưa tạo commit để tránh gộp các thay đổi sẵn có vào một commit mới;
truy vết Git vẫn chờ tách nội dung phù hợp. Thông điệp commit đề xuất:
`WEB-002: triển khai dashboard giám sát USB theo ui-ux.jpg và kiểm tra ACK`.
