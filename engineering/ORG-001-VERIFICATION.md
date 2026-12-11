# ORG-001 — Hồ sơ sắp xếp và kiểm tra

Ngày: 2026-11-15. Yêu cầu: chủ dự án yêu cầu trực tiếp trong cuộc trao đổi.
Triển khai đã hoàn tất và được kiểm tra; trạng thái backlog là
`VERIFIED_PENDING_GIT`, chưa đánh dấu Done vì thư mục gốc chưa là Git repository.

## Kết quả bố trí

- `current/STM32_Project/`: firmware V1, script/data/model/report V4.
- `current/dashboard/`, `current/designs/`, `current/docs/`, `current/tools/`.
- `archived/v0/` đến `archived/v3/`: script, model và dữ liệu dẫn xuất theo phiên bản ML.
- `archived/audits/`, `design-records/`, `research-index/`, `project-history/`: hồ sơ lịch sử.
- `obsolete/`: backup, build cũ, script vá, workspace lồng, cache và công cụ ngoài dự án.
- Root giữ AGENTS, trạng thái, backlog, roadmap, engineering, requirements và môi trường .venv.

Dữ liệu gốc CSV/XLSX và log realtime nằm trong `current/STM32_Project/data/raw/`.
Mọi dữ liệu sinh, làm sạch, tổng hợp và chia tập nằm trong `data/in-progress/`
của phiên bản tương ứng. Normal tải nhẹ/vừa V2 và cả chín session Normal V3
được giữ với nhãn nguồn gốc mô phỏng. Không thay đổi số đo, timestamp hoặc nhãn.

## Kiểm kê và tính toàn vẹn

- 101 mục di chuyển; tất cả đường dẫn nguồn/đích được kiểm tra nằm trong workspace.
- 14.064 file gốc có bản ghi old/new và kích thước, bao gồm 13.162 file node_modules.
- 902 file ngoài node_modules được băm SHA-256 trước và sau di chuyển.
- File npm đi cùng ứng dụng bằng di chuyển thư mục; kiểm tra tồn tại/kích thước,
  không khẳng định đã băm riêng 13.162 file phụ thuộc.
- Sau cập nhật đường dẫn: đủ 14.064 file, không có thay đổi ngoài danh sách cho phép.
- 74 file Python được phân tích cú pháp; 19 đường dẫn dữ liệu đại diện và bảy
  file model/scaler của các phiên bản được tìm thấy.
- Toàn bộ CSV/XLSX/PKL, mã firmware C/H, .ioc, linker và startup giữ nguyên hash.
- 63 file Python có chỉnh sửa đường dẫn. Giữ nguyên tham số training, quy tắc
  phát hiện, ngưỡng và logic điều khiển. `train_model.py` ghi output mặc định vào
  đúng thư mục của phiên bản V1/V2/V3 được chọn.
- Registry hiện tại chỉ rõ V4 là CURRENT_RESEARCH; registry V2 gốc được giữ tại
  `archived/v2/reports/model_registry.v2.json`.
- Workspace trỏ tới firmware mới; file launch chỉ thay đường dẫn log ST-Link
  tuyệt đối cũ bằng `${workspace_loc:/motor}/Debug/st-link_gdbserver_log.txt`.
- Chỉ bỏ các thư mục cũ đã rỗng; không xóa file gốc.

Đối chiếu bằng `ORG-001-moves.json`, `ORG-001-path-edits.json` và
`ORG-001-integrity.json` trong thư mục này.

## Kiểm thử thực thi

| Kiểm tra | Kết quả | Ghi chú |
|---|---|---|
| `python -B current/tools/verify_layout.py` | PASS | Toàn vẹn file, cú pháp và tra đường dẫn |
| V1 `check_data.py` | PASS | Đọc đúng 15.600 dòng; không NaN; nhãn 9.555 Normal/6.045 Anomaly |
| V2 integration T01–T13 | 13/13 PASS | Dùng backend tuần tự để tránh giới hạn tạo pipe của sandbox |
| V2 `evaluate_model.py --split test` | PASS | Ma trận [[4670,15],[0,3015]], trùng báo cáo trước đó |
| V4 `realtime_inference.py --self-test` | 11/11 PASS | Nạp model/scaler và kiểm tra parser/logging/inference |
| Dashboard `node --test tests/core.test.ts` | 15/15 PASS | Chạy từ current/dashboard |
| Dashboard `node node_modules/typescript/bin/tsc -b` | PASS | Kiểm tra kiểu đầy đủ |
| Dashboard `npm run build` | BLOCKED | TSC chạy được, Vite/esbuild bị spawn EPERM |
| Firmware build/bench | NOT RUN | Mã và cấu hình ngoại vi không thay; không phát sinh bằng chứng bench |
| Browser/publish | NOT RUN | Không có thay đổi giao diện hay yêu cầu xuất bản |

Lần chạy V2 trực tiếp đầu tiên đạt 11/13; T10/T13 không tạo được Windows pipe
trong joblib ThreadPool (`WinError 5`). Chạy lại cùng test bằng backend tuần tự:

```powershell
@'
import runpy
from joblib import parallel_config
with parallel_config(backend='sequential'):
    runpy.run_path('archived/v2/scripts/test_motor_pipeline.py', run_name='__main__')
'@ | python -B -
```

Các fit bổ sung trong test V2 chỉ nằm trong RAM, không ghi model. Có cảnh báo
scikit-learn: model lưu từ 1.9.1, môi trường hiện tại 1.9.0. Không nâng/hạ gói
hoặc tự retrain để che cảnh báo.

Lần self-test V4 đầu tiên đạt 10/11 vì latency trung bình 10.205 ms vượt tiêu chí
<10 ms. Chạy lại sau đó đạt 11/11, trung bình 7.175 ms. Không sửa tiêu chí,
tham số hoặc model để làm kết quả đạt. Log của cả các lần thất bại được giữ tại
`ORG-001-test-results.json`.

## Giới hạn và truy vết

- Không tự động tạo pipeline làm sạch V4 mới; các script tiền xử lý lịch sử ở archived.
- Không chạy script thu COM hoặc training tạo/ghi đè model hiện có.
- V4 train/test vẫn trùng từng byte với các tập V2 tương ứng.
- Các vấn đề P0 phát hiện trước đó vẫn mở, gồm lỗi sentinel đọc dòng và parser
  START/STOP; xem R-009/R-010. Không dùng kết quả sắp xếp làm nghiệm thu phần cứng.
- Root không phải Git repository. Chưa tạo commit và không đưa ORG-001 vào Done.
  Commit message chuẩn bị: `ORG-001: organize current workflows and archived versions`.

Chạy lại kiểm tra cấu trúc từ gốc: `python -B current/tools/verify_layout.py`.
Các công cụ di chuyển là công cụ một lần, có chặn chạy lại để tránh di chuyển lặp.
