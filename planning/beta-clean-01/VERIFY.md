# BETA-CLEAN01 · Kết quả và quyết định mở lượt

**Hợp đồng nguồn đạt trên fixture. Admission từ chối. G1 cài sạch/hai cold boot và G2 Android–SITL/review/SAF còn chờ kiểm.**

Bản nháp sửa điểm lệch giữa seal C0 `m5001` và bảng vai trò kế thừa của R2. Một lần dẫn xuất từ C0 sinh role plan, cấu hình emulator và AVD index. SHA của 21 vai trò, cấu hình và index khớp seal C0. Bản nháp dùng source C0 làm đường cơ sở. Phần lưu thêm console raw ở lượt trước được giữ như một thay đổi riêng, với 0 byte tín dụng admission.

Tám ca kiểm đã gọi bộ chọn case và bộ ghi pack thật, rồi đọc `launch.json` bằng `GuardianClient` nạp từ ZIP C0. IPC dùng Unix socket và kiểm PID thật của tiến trình fixture. Phản hồi sức khỏe mang `mockOnly` và được đường gọi sản phẩm từ chối đúng. Slot tiền nhiệm, slot lạ, SHA plan sai, file rời xung đột và prefix hỏng bị từ chối. Kiểm này dùng ledger fixture và phép đo host tổng hợp cho gói tin IPC. Nó chưa xác minh daemon Guardian, APK, boot Android hoặc giới hạn thời gian dưới tải thực.

| Điều kiện | Kết quả tại lần đo |
| --- | --- |
| Đĩa cài sạch riêng | 28,66 GiB trống, cần 17,35 GiB |
| Đĩa toàn chiến dịch theo guard hiện hành | Cần 32,78 GiB, thiếu 4,12 GiB |
| Artifact | C0 cùng 5 MiB dự phòng đã dùng hết trần 40 MiB |
| Guardian | Thiếu 632 KiB theo cận nguồn, thiếu 248 KiB theo mô hình tuần tự |
| Metadata và quyền ghi | Kiểm sáu khóa và escrow đạt ở phạm vi đọc. Chưa có phép cấp quỹ metadata và writer cho candidate kế nhiệm |
| Chẩn đoán | Đã đo 1.608 KiB theo trần nguồn R2. Khoản 148 KiB đã được duyệt riêng cho một lượt vẫn cần ràng buộc với candidate, slot và chính sách nguồn mới |

Lần kiểm giữ sáu khóa gốc, xác nhận năm PID tiền nhiệm vắng và kiểm lại escrow `m4901` trước/sau. Các manifest bảo vệ 445, 12.799, 220 và 28 mục khớp SHA, mode và dung lượng. 223 đầu vào R2 khớp SHA. Các fixture nhỏ trong checkout đã được dọn.

**Quyết định quản lý mốc.** Đo riêng phương án sáu vai trò đến polygon cho thấy dự toán **21,53 GiB** và **1.148 KiB Guardian** khi tính cả đỉnh cấp phát. Đây là dữ liệu để xem xét tách cổng nghiệm thu theo giai đoạn. Luồng thực thi hiện vẫn kiểm toàn chiến dịch. Cần chốt đồng thời gói có kích thước thực, ngân sách theo giai đoạn và bàn giao quỹ, metadata, chẩn đoán trước khi niêm phong một candidate. Một biên nhận đạt chỉ áp dụng cho đúng APK, host và profile đã kiểm.

[Tiêu chí và giới hạn vòng sửa](TIP.md) · [Biên nhận fixture](launch-rehearsal.json) · [Biên nhận admission dưới sáu khóa](admission-receipt.json)

## Đóng gói và kiểm sáu vai trò

Gói kiểm thử chứa source thay đổi, bảng vai trò, cấu hình emulator, AVD index và phép tính ngân sách. Manifest gắn SHA của từng tệp với C0, APK development kế thừa và escrow `m4901`. Chương trình đọc lại toàn bộ ZIP, từ chối manifest đã sửa dù CRC ZIP hợp lệ, rồi chạy phép tính ngân sách từ byte đọc trong gói. Tệp dùng **12.301 byte logic**, cấp phát **16 KiB**.

Kiểm kê mới chạy trong tiến trình con kế thừa đủ sáu khóa, xác minh `m5001` còn trống. Writer registry thật ghi và đọc lại ba pha trong thư mục tạm với danh sách slot C0. Lần ghi thứ hai bị từ chối. Registry tạm dùng 12 KiB thực tế. Dự toán vẫn giữ cận 20 KiB của nguồn. Sau phép kiểm, escrow `m4901`, danh tính khóa, PID tiền nhiệm và các namespace trống đều qua đối chiếu.

| Hạng mục | Đo dưới sáu khóa |
| --- | --- |
| Đĩa cho sáu vai trò và hai lượt dự phòng ngắn | 24,90 GiB trống, cần 21,53 GiB |
| Đĩa theo cổng toàn chiến dịch hiện hành | Cần 32,78 GiB |
| Guardian | Cần 1.148 KiB, còn 2.220 KiB |
| Campaign | Cần 332 KiB, còn 924 KiB sau khi tính registry |
| Metadata | Dự toán 100,50/101 MiB, gồm nghĩa vụ metadata của 21 vai trò và 148 KiB chẩn đoán cho lượt mới |
| Artifact | C0 và dự phòng đã chạm trần 40 MiB. Thêm gói đã đo vượt 16 KiB |

**Admission từ chối.** Phép tính metadata dùng số đo kiểm kê và số dư đã khóa. Bản ghi vẫn mang trạng thái owner lỗi. Phép thử registry xác minh việc ghi và đọc lại trong fixture, còn bàn giao quyền writer thật và ràng buộc quỹ chẩn đoán với candidate đang chờ. Luồng runtime hiện kiểm cổng toàn chiến dịch. Cài APK, cold boot và nhiệm vụ SITL chưa chạy.

Chạy lại bằng `python3 -I -S -B planning/beta-clean-01/verify_stage.py`. Biên nhận JSON có `status: REFUSED` và mã thoát 2 khi cổng chạy chưa đạt.

[Gói kiểm thử](first-polygon-review.zip) · [Biên nhận sáu vai trò](stage-receipt.json)
