# Ghi chú cải thiện dữ liệu và kế hoạch đo thực tế

Ngày ghi nhận: 2026-11-17. Căn cứ: yêu cầu của chủ dự án sau thí nghiệm DATA-001.

## Quyết định cho giai đoạn báo cáo hiện tại

Giữ bộ Normal-first V5 làm kết quả nghiên cứu hồi cứu và giữ nguyên dữ liệu gốc.
Chưa cần tạo thêm hoặc thay toàn bộ dataset chỉ để hoàn thiện phần thực nghiệm
nếu báo cáo công bố đúng giới hạn và phạm vi đánh giá. V4 vẫn là workflow realtime
hiện có; V5 là thí nghiệm riêng, chưa được triển khai thay thế.

**Đo bổ sung, tạo bộ dữ liệu kế tiếp và nghiên cứu lệch trục được để dành cho
giai đoạn cải tiến sau (DEFERRED).** Đây không phải bằng chứng đã nghiệm thu
phần cứng hoặc đã phát hiện được mọi loại bất thường. Nếu tiêu chí nghiệm thu
thực tế yêu cầu test phiên độc lập hoặc lệch trục, phần tương ứng phải được
thực hiện trước khi tuyên bố đáp ứng tiêu chí đó; không tự loại yêu cầu khỏi phạm vi.

## Các điểm cần cải thiện đã xác nhận

| Nội dung | Bằng chứng hiện có | Ý nghĩa |
|---|---|---|
| Báo nhầm trên Normal tải vừa | 120/121 FP của test V5; 120/1.657 mẫu tải vừa, khoảng 7,24% | Ưu tiên kiểm tra nguồn, nhãn, điều kiện tải và điện áp; chưa tự kết luận có lỗi cơ khí |
| Precision khi anomaly hiếm | 48,73% trên test mới, dù recall mẫu là 100% | Cần giảm báo giả; recall riêng lẻ chưa đủ đánh giá chất lượng cảnh báo |
| Thiếu test phiên độc lập | Các tập hiện chia theo thời gian trong cùng nguồn | Chưa khẳng định tổng quát sang lần chạy hoặc ngày đo mới |
| Ít sự kiện lỗi | Test có một đoạn overload và một sự kiện stall | Không coi hàng nghìn mẫu liên tiếp là hàng nghìn lần tạo lỗi độc lập |
| Overload validation/test cùng nguồn lỗi liên tục | Hai trích đoạn của cùng episode gốc | Cần lần tạo lỗi độc lập khi kiểm chứng tiếp |
| Nguồn thực nghiệm lịch sử | Đường dẫn/dòng/hash được xác nhận; nguồn đo thực và nhãn XLSX còn VERIFY_REQUIRED | Tìm hồ sơ đo gốc; nếu không xác minh được thì đo lại loại dữ liệu đó |
| Chu kỳ mẫu | Ba log Normal có bước 102/122 ms, khoảng 9,2 Hz | Kiểm chứng timing thực trước đợt đo mới; không sửa timestamp thành 100 ms |
| Lệch trục | Chủ dự án xác nhận chưa thực hiện; V5 không có scenario này | Chưa có dữ liệu và chưa có kết quả đánh giá cho anomaly_misalign |

Kết quả, ngưỡng và các trường hợp giảm recall được giữ trong
[hồ sơ DATA-001](DATA-001-VERIFICATION.md), không bỏ đi khi viết báo cáo.

## Loại dữ liệu cần đo bổ sung hoặc đo lại khi cải tiến

Các mức ưu tiên dưới đây là thứ tự trong **đợt cải tiến dữ liệu tương lai**,
không thay ưu tiên các P0 phần cứng đang mở. Dữ liệu cũ được dùng làm tham chiếu
schema, đơn vị, bối cảnh và phân bố; không sao chép số đo cũ để giả thành phiên mới.

| Loại dữ liệu | Tham chiếu từ nguồn gốc | Việc đo thực tế cần làm sau này | Trạng thái |
|---|---|---|---|
| **Normal tải vừa — ưu tiên đầu tiên** | dataset_normal_medium_load_20261021_203956.csv | Đo các phiên riêng, ghi điều kiện tải/nguồn/PWM; đối chiếu vùng điện áp thấp đã thấy trong log, chỉ trong dải vận hành được xác nhận; kiểm tra nhãn Normal bằng điều kiện thực nghiệm | PROPOSED / DEFERRED |
| Normal không tải và tải nhẹ | Hai CSV normal_no_load và normal_light_load ngày 2026-10-21 | Đo lại ở các phiên độc lập để giữ riêng train/validation/test theo phiên; bổ sung biến thiên vận hành hợp lệ thay cho mẫu sinh | PROPOSED / DEFERRED |
| Normal tải nặng | normal_heavy_load_10Hz_9000samples_plain.xlsx | Xác minh nguồn đo và điều kiện gọi là tải nặng bình thường; nếu thiếu hồ sơ thì đo lại, có phiên độc lập và kiểm tra không nhầm quá tải | VERIFY_REQUIRED / DEFERRED |
| Normal chuyển tiếp | Ngữ cảnh Normal quanh lỗi trong dữ liệu gốc; các log Normal hiện có | Ghi chuyển tải hợp lệ và vận hành ổn định trước/sau chuyển tiếp; gán nhãn bằng sự kiện thực, không tự gọi mọi chuyển tiếp là anomaly | PROPOSED / DEFERRED |
| Anomaly quá tải | anomaly_overload_10Hz_6000samples_plain.xlsx | Xác minh nguồn gốc; thu thêm những lần tạo lỗi riêng biệt, có thời điểm bắt đầu/kết thúc và ngữ cảnh Normal, thay cho chia một lần lỗi thành nhiều test | VERIFY_REQUIRED / DEFERRED |
| Anomaly kẹt trục | anomaly_stall_10Hz_600samples_plain.xlsx | Xác minh nguồn gốc; ghi các sự kiện riêng cùng ngữ cảnh trước/sau và trạng thái bảo vệ thực; số lần đo và giới hạn thử do chủ dự án chốt | VERIFY_REQUIRED / DEFERRED |
| **Anomaly lệch trục** | Tên scenario anomaly_misalign đã có trong menu collect_data.py; chưa có thực nghiệm | Xác định tình trạng lệch trục thực bằng hồ sơ/cách xác nhận cơ khí phù hợp; thu cặp Normal và lệch trục ở điều kiện vận hành so sánh được; giữ test từ lần tạo lỗi riêng | **NOT_PERFORMED / DEFERRED** |

Không bắt buộc đo lại toàn bộ dữ liệu đã có. Có thể tiếp tục dùng các nguồn
được xác minh; tập trung ngân sách vào tải vừa, tính độc lập phiên và các loại
lỗi còn thiếu bằng chứng. Không ấn định số mẫu/sự kiện rồi coi đó là bảo đảm
thống kê; kế hoạch số phiên, thời lượng và mức tải cần được chủ dự án xác nhận.

## Ghi chú riêng về anomaly lệch trục

- Tên `anomaly_misalign` trong menu chỉ là lựa chọn gán nhãn, không chứng minh
  đã đo, đã huấn luyện hoặc đã kiểm thử loại lỗi này.
- Không đổi nhãn Normal/overload/stall thành lệch trục; không sinh các dòng
  dòng điện/RPM rồi trình bày là số đo lệch trục thực tế.
- Chưa biết bộ tín hiệu V/I/P/RPM hiện tại có phân biệt đủ tình trạng này với
  tải bình thường hay không; phải kiểm chứng bằng đo đối chứng trước khi kết luận.
- Nếu sau này không phân biệt được bằng dữ liệu hiện có, ghi nhận giới hạn;
  thay cảm biến/phần cứng cần backlog và quyết định riêng, không tự mở rộng V1.
- Trong báo cáo hiện tại ghi: **"Kịch bản lệch trục chưa được thực hiện và
  chưa được đánh giá; được đề xuất cho nghiên cứu tiếp theo."**

## Hợp đồng dữ liệu cho đợt đo tiếp theo — PROPOSED

1. Giữ template CSV/XLSX bảy cột `ms,mV,mA,mW,rpm,label,scenario` và đơn vị gốc.
   Log gốc lưu bất biến trong `data/raw/`; bộ làm sạch/chia tập nằm ở thư mục
   dẫn xuất có phiên bản mới, không ghi đè V5 hoặc nguồn cũ.
2. Ghi sidecar cho mỗi phiên: run_id, thời gian đo, mã firmware/cấu hình,
   nguồn cấp thực đo, PWM, chiều quay, cách tạo tải/lỗi, người xác nhận nhãn,
   mốc bắt đầu/kết thúc lỗi và vị trí bằng chứng. Trường chưa biết ghi UNKNOWN.
3. run_id là lần chạy thực, không phải tên đặt cho các đoạn cắt từ cùng log.
   Chia train/validation/test theo phiên trước khi tạo cửa sổ hoặc tăng cường.
   Giữ một số phiên mới chỉ để test; không dùng kết quả test để chỉnh ngưỡng tiếp.
4. Train ưu tiên Normal đã xác minh; dùng ít sự kiện lỗi có xác nhận để kiểm tra
   độ nhạy. Không cần cân bằng số dòng anomaly bằng Normal hoặc nhân bản lỗi.
5. Giữ timestamp thực, kiểm tra khoảng lấy mẫu/mất mẫu và sequence nếu đã có.
   Bản tin ERR/lỗi cảm biến được lưu riêng như lỗi dữ liệu/cảm biến, không điền
   số 0 hoặc đưa vào train Normal. Không loại mẫu chỉ vì model báo bất thường.
6. Trước thí nghiệm lỗi cơ khí, xác nhận đường đo và bảo vệ trong các P0 hiện
   có; chủ dự án quyết định giới hạn và cách thử. Không dùng ngưỡng mô hình làm
   giới hạn an toàn phần cứng và không tự thêm ngoại vi.
7. Chỉ cân nhắc thay bộ/model hiện tại sau khi so sánh trên cùng test phiên
   độc lập: FPR từng tải, precision/recall, phát hiện theo sự kiện và độ trễ.
   Mục tiêu chấp nhận cụ thể là PROPOSED cho tới khi chủ dự án xác nhận.

## Cách sử dụng trong báo cáo cuối cùng

Đặt các giới hạn ở phần "Hạn chế" và kế hoạch trên ở "Hướng phát triển".
Phần kết quả chỉ báo cáo overload/stall đã có dữ liệu cùng đúng phạm vi phép thử;
không gộp lệch trục vào recall hoặc tuyên bố đã phát hiện ba loại lỗi.
Nêu rõ kết quả V5 là hồi cứu, cùng phiên nguồn, cải thiện kết hợp dữ liệu và
hiệu chỉnh ngưỡng. Việc để dành đổi dataset không đóng các P0 phần cứng.

Theo dõi: DATA-002 (đo bổ sung/tạo dataset sau này), DATA-003 (lệch trục).
Cả hai là backlog DEFERRED, chưa đưa vào sprint hiện tại.
