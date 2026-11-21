# GUARDIAN-BUDGET05

Mục tiêu: sửa mô hình quyền ghi và cấp phát theo đúng mục đích dữ liệu, chứng minh hết thiếu 581.888 byte bằng source/mock trước actor. Không tăng bất kỳ trần nào; không đổi 14 lease lỗi / 2.285.824 byte, candidate C4, R1/R2/A7/A8/A9 hoặc ENDURE.

Điều tra:
- Peak Guardian 860 KiB đang gộp console SDK 516 KiB, audit host 96 KiB, power 16 KiB và stage 132 KiB.
- Console SDK là child output, audit host là monitoring; các pool child_output 4 MiB và monitor 3 MiB đã có. Phân công tài chính mới chỉ áp dụng producer nguồn mới. Quyền ghi pack vẫn duy nhất ở Guardian; dữ liệu vẫn metadata và reader/codec giữ nguyên, không đổi sang raw để né trần.
- Hai record kết thúc closure/phase-timing thuộc lifecycle (pool 8 MiB đã có). Không vay hay hoàn quỹ lỗi.
- admission.json có logical cap 8 KiB nhưng MemberStage giữ 132 KiB. Stage mới lấy min(cap cũ, cap member thực), reserve trước serialize như cũ; payload >8 KiB vốn đã bị encoder từ chối.

Thiết kế: ledger ghi rõ logical owner Guardian và fundingOwner cố định theo loại producer. Console chỉ được trả tiền từ child_output khi đúng OwnedOutput, child PID, thread, path, lease và original pending bytes/EOF. Audit tương tự AuditQueue/source ticket. Stage kết thúc chỉ dùng lifecycle theo hai member cố định. Không có API chọn pool tùy ý. Cả ordinary/failure/seal dùng cùng quy tắc. Giữ profile normalAllocated tổng 1.472 KiB và mọi mức giữ dữ liệu (console 500 KiB, audit 2 MiB, 4.200 rows, 64 permits, 8-row batch), 100/200/250 ms, fsync/frame/physics.

Peak Guardian mới tính theo chính debit nguồn: live 248 KiB; prime 228 KiB, final 200 KiB. Nhu cầu regular = 1.472 + 248 - 200 = 1.520 KiB, còn 1.601.280 byte nên margin 44.800 byte. Phải chứng minh thêm đủ các pool nhận debit, conservation tổng metadata và đường lỗi, không chỉ sửa số forecast.

AC: (1) mock producer thật với ledger/fsync/encoder/reader; (2) đủ byte/SHA với console ít lặp, audit đầy queue, failure/no refund, foreign producer bị từ chối; (3) ledger phản ánh đúng fundingOwner và giới hạn đồng thời/lifetime; (4) read-only feasibility dưới sáu khóa thật; (5) không actor khi candidate chưa niêm phong hoặc admission không đạt.

Ràng buộc đóng gói độc lập: C4 đã dùng hết trần artifact 42.356.736 byte (gồm 5 MiB dự phòng). Bản sửa này không thể tự lấy byte dự phòng hay ghi đè C4 để mở lượt mới. Tiếp tục source/mock và tính admission đầy đủ; nếu chưa có candidate hợp lệ thì Android/SITL là NOT_CHECKED. Không xin tăng trần nhỏ giọt.

Chốt adapter: giữ nguyên leaf OwnedOutput/MemberStage, dùng SDKConsoleOutput có kiểu cố định trong emulator và factory stage trong MetadataBudget. Không thêm delta ngoài catalogue 32 entry. Toàn bộ các bộ đếm, audit permits/window, kích cỡ log và codec giữ nguyên; các quỹ mới là funding purpose trong metadata, không phải chuyển nguyên bản sang raw. Prototype trước factor chỉ là source chưa niêm phong của tác vụ; các log thử ban đầu được giữ.
