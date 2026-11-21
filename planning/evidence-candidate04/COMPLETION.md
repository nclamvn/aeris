# EVIDENCE-CANDIDATE04

Trạng thái: CANDIDATE_SEALED / ADMISSION_REFUSED / ANDROID_SITL_NOT_CHECKED.

Đã ghép quyền ghi evidence pack từ EVIDENCE-WRITER03 vào một candidate mới, không sửa bản cũ. SHA-256: 016f9e9f9d5afde7efda8501631c421cd46a5ec7578649439c48bba4e3308fdf. ZIP 24.460 byte, allocated 24.576 byte; cả ZIP và hai bootstrap allocated 45.056 byte.

## Kết quả đã kiểm

| Yêu cầu | Kết quả / bằng chứng |
| --- | --- |
| Nguồn đã kiểm được ghép đúng byte | 5/5 module sửa khớp source EVIDENCE-WRITER03; qualification.json |
| Manifest/pins/closed contract | PASS, 53 source entry, 32 delta, round-trip qua loader thật, writer pins sinh lại và đối chiếu |
| Một bộ APK–ZIP–host–profile | release-lock.json gắn APK cũ, supervisor mới, bootstrap và profile cùng candidate SHA |
| Corpus driver | 15/15 nhánh CLI thật đạt inspect-only, cùng ZIP và source Selection dưới sáu khóa; không phát permit |
| Regression trên ZIP niêm phong | 4/4 ca hai tiến trình Python thật đạt: normal exit, failure receipt khi emergency receipt bằng 0, hai client Root, từ chối companion |
| Admission máy thật | Hai lần launcher chỉ đọc trả REFUSED, exit 2; cùng blocker Guardian |
| Android/native/SITL ngắn | NOT_CHECKED, chưa có quyền mở actor vì admission chưa đạt |

Mock dùng OS process/ps/pipes/fsync và encoder/reader thật; sourceIdentity, inventory và actor boundary được khai báo là giả lập. Tận dụng 15 ca source/mock trước, không cộng thành 19 ca nghiệm thu bay. Inspector không cấp quyền runtime và không bỏ qua feasibility. Cùng một tác giả thực hiện Verify, không phải review độc lập.

## Admission cuối trên máy thật

Nguồn AC, pin 100%; free 52.025.380.864 byte, yêu cầu 31.348.255.360 byte. Metadata dự toán 104.939.520 / 105.906.176 byte. Artifact dự toán 42.356.736 / 42.356.736 byte, đã giữ đủ dự phòng 5.242.880 byte. Chẩn đoán không phải blocker, không thêm hạn mức.

Blocker duy nhất: SOURCE_PROFILE_REMAINING_GUARDIAN_AND_ACTIVE_PEAK.

Guardian cần rút 2.183.168 byte từ quỹ regular để hoàn tất 15 vai trò cùng active peak và các khoản normal/cleanup đang bảo vệ. Remaining thật của m5401 chỉ còn 1.601.280 byte, thiếu 581.888 byte (568,25 KiB). Đây là thiếu quỹ Guardian theo mô hình hiện hành, không phải thiếu dung lượng đĩa hay lỗi manifest. Không tăng trần, hạ guard hoặc lấy lại các lease lỗi để đổi kết quả.

Predecessor đã chuyển sang ledger m5401 đúng SHA b7a470a23908ef348920759d6be9a71540b2c4cd29cab4181000e2774d2aa4dc. Giữ đủ 8 lease cũ và 6 lease m5401, tổng 14 / 2.285.824 byte cách ly, refund 0. Guardian closure cũ được đọc rõ là failureOnly, không coi exit -6 và forced disposal là normal closure. Sáu khóa gồm bốn khóa nguồn cùng hai khóa của predecessor trực tiếp; registry chưa publish, writer chưa bàn giao, slot mới chưa tạo.

Không tạo AVD, chạy SDK/emulator/ArduPilot, build/ký APK, archive/reset journal hay xóa bằng chứng trong lượt này. Source/candidate cũ và ENDURE giữ nguyên; guard 100/200/250 ms, publication 2 giây, speedup 1/cap 500 ms, đủ frame và fsync trước sensor không đổi. Các namespace .draft-*, .qualify-* và .ew03-* do phép kiểm tạo đã tự dọn; không dùng /tmp hay copy dự án.

Bản sửa đã sẵn ở mức candidate/manifest/pins/mock. Mốc beta/runtime vẫn NOT READY. Muốn mở SITL cần chứng minh một phương án phân bổ Guardian toàn vòng đời nằm trong các trần hiện có trước actor; tác vụ này chưa thay mô hình đó hay mở thêm lượt thất bại.
