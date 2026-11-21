# GUARDIAN-BUDGET05

Trạng thái: SOURCE/MOCK + GUARDIAN FEASIBILITY PASS. EXECUTION NOT ADMITTED.

Đã xử lý phần thiếu 581.888 byte bằng sửa cấp phát thực tế, giữ nguyên các trần và lease lỗi. Nhu cầu regular Guardian theo mô hình mới là 1.556.480 byte; số dư m5401 vẫn 1.601.280 byte, còn dư 44.800 byte. Không ghi lại ledger m5401 hay hoàn các token cách ly.

## Thay đổi

| Dữ liệu nguồn | Nguồn trả tiền mới trong các pool có sẵn | Điều giữ nguyên |
| --- | --- | --- |
| SDK stdout/stderr console | child_output, 4 MiB | 500 KiB dữ liệu, đúng Popen/PID, lease trước thu nhận, SHA/EOF, cả nhánh lỗi |
| Guardian host audit | monitor, 3 MiB | 2 MiB logical, 64 permit, 96 KiB window, 8-row batch, 4.200 row và publication/funding coupling |
| closure/phase-timing | lifecycle, 8 MiB | Serializer/ràng buộc EOF, đầy đủ record, normal/failure phân biệt |
| admission.json | Guardian; stage 12 KiB | Logical cap encoder cũ 8 KiB; không hạ giới hạn nhận dữ liệu |

Quyền ghi vẫn thuộc một Guardian, qua cùng pack V2, reference và reader. Đây là phân công tài chính theo producer có kiểu nguồn, không phải chuyển log sang raw để né metadata. Logical owner và funding owner được ghi rõ; không có API chọn pool tùy ý. Normal profile tổng 1.472 KiB vẫn giữ, kể cả các byte trả từ pool khác, nên cận Guardian mới còn bảo thủ. Peak Guardian giảm từ 860 xuống 248 KiB vì các lease có đúng pool; không chỉ đổi số dự toán.

Giữ nguyên Guardian 3 MiB, metadata 101 MiB, artifact 42.356.736 byte, dự phòng 5 MiB, 100/200/250 ms, publication 2 giây, speedup 1/cap 500 ms, frame/fsync. Các pool nhận debit và cận chồng lấp đều đã kiểm với vector số dư thật; không cộng các pool lại thành quyền chi Guardian lớn hơn.

## Verify

9/9 ca đạt yêu cầu đã khai báo. Source được chạy qua ledger/flock/fsync, pipe/process và codec thật. Các trường sourceIdentity, inventory và normal-drain authorization của fixture được khai báo là mock. Đây không phải 9 chuyến bay, không phải chứng nhận timing runtime.

- Console normal 48.000 byte ít lặp đọc lại đúng SHA; debit child_output, không Guardian.
- Console failure 512.000 byte đọc lại đủ; lease không được hoàn, không gọi normal close.
- Audit normal và audit 64 dòng × 1.024 byte sau fence: đủ thứ tự/byte/SHA, thanh toán monitor, không mất permit/data đã thu.
- Admission stage giữ 12.288 byte, vẫn từ chối payload vượt logical cap cũ; record đóng lớn đi lifecycle.
- Nhánh NORMAL_DRAIN có fixture quyền riêng kiểm đúng debit/logical reserve. Không giả mạo bằng chứng Android transition.
- Producer giả và ghi thêm từ parent sau EOF bị từ chối.
- Số dư bị cố ý làm hỏng: capture báo không đầy đủ, không tự lấy tiền từ Guardian.
- Tổng used + remaining + held + emergency được đối chiếu trước/sau trong cả chín ca, không phát sinh tín dụng.

Bằng chứng: verify.json và evidence/*, admission-source.json, draft-manifest-check.json, integrity.json. Verify cùng tác giả, không phải review độc lập.

## Admission và giới hạn còn lại

Sáu khóa thật, predecessor m5401 đúng SHA và 14 lease / 2.285.824 byte vẫn giữ nguyên. Feasibility nguồn mới qua Guardian với margin 44.800 byte; các pool đúng mục đích nhận debit đều còn trong cap. Full volume của mọi tổ hợp log/AP tương lai chưa được bảo đảm chỉ bằng mô hình; các hard stop và thứ tự đóng vẫn áp dụng.

Manifest/pins/closed contract được kiểm trên draft trong RAM: 53 source entry, 32 delta, cùng guard/codec. Không niêm phong ZIP mới vì artifact hiện không còn byte ngoài 5 MiB dự phòng. Chỉ riêng ZIP dự kiến đã cần thêm tối thiểu 28.672 byte; không có quyền dùng dự phòng hoặc bỏ bản cũ. Nguồn mới chưa nằm trong candidate thực thi, vì vậy không phát writer/slot/actor và Android–SITL ngắn là NOT_CHECKED.

C4 (016f9e9f…) giữ đúng byte, bao gồm source/policy cũ; không gọi feasibility của source mới là PASS cho C4. ENDURE, bản cũ và toàn bộ hồ sơ lỗi bảo toàn. Không tạo AVD, chạy SDK/Android/SITL, ký APK, archive/reset journal, xóa bằng chứng, commit hoặc push.

Phần cấp phát Guardian đã hoàn tất ở mức source/mock. Phần runtime chỉ có thể tiếp tục sau một phương án đóng gói/lưu trữ có bằng chứng nằm trong trần hiện hành và giữ các bản cũ; không có lượt actor tự động tiếp theo từ báo cáo này.
