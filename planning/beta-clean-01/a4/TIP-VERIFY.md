# Tiêu thụ audit trong tiến trình nhận writer

## TIP

Ứng viên ZIP kế nhiệm dùng cùng APK, kế hoạch và guard với bản đọc manifest trước đó. Launcher chuyển quyền qua supervisor giữ sáu khóa, kiểm SHA và vị trí chính xác của biên nhận host và authorization, đối chiếu hồ sơ audit trước khi tạo registry một lần. Phiên audit mở trong callback của writer đã nhận quyền. Cả hai dấu mốc ghi độc quyền, fsync rồi đọc lại. Gate thực thi kiểm lại dấu mốc, PID, role, candidate, source pin và quyền writer đang còn hiệu lực. Metadata giữ 21 vai trò. Phạm vi được chuẩn bị gồm sáu vai trò đến polygon. Bằng chứng audit lịch sử vẫn có phạm vi AS_OF_AUDIT.

Gói mới dùng ZIP BZIP2 và delta UTF-8 để giữ dư địa trong trần artifact 40 MiB gồm 5 MiB dự phòng. Hợp đồng metadata 101 MiB, phần chẩn đoán 148 KiB, nguồn, đĩa, 100/200 ms và freshness 250 ms giữ theo dữ liệu nguồn cũ. Bảo toàn hồ sơ R1/R2 và ENDURE. Chỉ nghiệm thu slot thật nếu phần khởi tạo profile và các trình đọc tiếp theo chấp nhận cùng candidate và runtime có thể tiếp tục sau khi cấp registry một lần.

## VERIFY

**Launcher qua kiểm giới hạn. Nghiệm thu slot thật và quyền chạy đủ sáu bước chưa đạt.**

| Kiểm | Kết quả |
| --- | --- |
| Admission đọc trên host | Nguồn AC, sáu khóa gốc, đĩa trên cận 23.115.535.360 byte. Dự toán 41.934.848/41.943.040 byte artifact kể cả 5 MiB dự phòng và 105.365.504/105.906.176 byte metadata. |
| Callback writer | Dùng quy trình launcher thực, sáu khóa, Inventory và registry ghi thật tại thư mục kiểm riêng. Cả registry và dấu mốc audit ghi cùng PID. Bootstrap đi qua guard audit đến điểm gọi ghi baseline. |
| Đọc độc lập qua Inventory | Bốn original host, authorization, audit handoff và audit consumed ở trạng thái MATERIALIZED. Số bước đóng vẫn là 0. |
| Từ chối trước khi mở writer | SHA authorization sai bị từ chối trước registry và trước marker. |
| Chống sửa và tái sử dụng | Marker bị chỉnh làm cả reader lẫn gate thực thi từ chối. Writer hết hiệu lực khi epoch kết thúc. Năm vai trò tiếp theo bị từ chối khi chưa có bước trước đóng. |
| Profile và campaign reader thực | Bộ kiểm profile R2 từ chối đường dẫn AVD mới với `FRESH_AVD_EXACT_ISOLATED_SPEC`. Trình đọc candidate của campaign từ chối SHA ZIP đi cùng đường dẫn thư mục APK R2 với `CANDIDATE_DIGEST_SCHEMA`. Hai lỗi tái hiện chỉ đọc trước khi tạo profile hoặc slot. |
| Bảo toàn | Đối chiếu 13.492 mục theo SHA, mode và kích thước. Sáu slot, registry, escrow và profile kế nhiệm đều chưa được tạo. Chưa chạy Android–SITL. |

Candidate được đo có SHA-256 `642738f493399857c0af7dfac051f6f91c86cf5d8e4c03fe707e9bfe1ed45f54`. Ba lượt kiểm do cùng tác giả chạy. Host đọc từ máy thật. Gói authorization và registry dùng thư mục kiểm riêng. Lượt qua bootstrap dừng có chủ đích trước ghi baseline. Đã dọn các thư mục kiểm và hai ZIP nháp.

Tái lập từ thư mục này bằng `python3 -I -S -B build.py`, sau đó chạy `python3 -I -S -B test_handoff.py bootstrap-stop` và lặp với `tamper`, `bad-authorization`. Các phép kiểm cần host đủ điều kiện đọc admission và slot kế nhiệm còn trống. CLI của launcher chỉ đọc admission. Nhánh nhận writer của launcher đòi authorization và callback tiếp nối từ trình điều phối.

[Biên nhận bootstrap](bootstrap-rehearsal.json) · [Biên nhận marker bị sửa](tamper-rehearsal.json) · [Biên nhận SHA sai](invalid-authorization-rehearsal.json) · [Đối chiếu bảo toàn](preservation.json)
