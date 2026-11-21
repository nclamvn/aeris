# UI-DISPATCH08: dispatch UI và journal sau G1

Ngày 04/11/2026. Trạng thái: **source/mock đã qua QA; native/SITL chưa nghiệm thu (NOT READY)**. Bản gốc tiếp tục ở nhánh integration/beta-sim; thay đổi lần này chưa commit/push.

Đã chuyển reserve byte và command credit bền vững ra trước quan sát UI cuối. Token chỉ dùng một lần, ràng buộc device/thread/source/context/geometry và thao tác; policy `_command_bound` gốc vẫn quyết định lệnh được phép. Quan sát HTTP gốc vẫn được lưu và fsync trước dispatch, deadline tuyệt đối 200 ms vẫn kiểm ngay trước Popen. Không đổi timestamp, không retry lệnh, không hoàn credit đã tiêu. Trace wall/thread CPU có sáu đoạn quan trọng được giữ qua ring chẩn đoán có giới hạn; wall trừ CPU chưa được quy thành nguyên nhân IO hay scheduler.

G107 trước sửa có bốn thao tác 36–59 ms, riêng Compile 207,230583 ms, vượt 7,230583 ms và bị chặn trước gửi. Bản sửa được chứng minh bằng code/mock; **chưa có phép đo native sau sửa để kết luận đã loại bỏ nguyên nhân thực tế**. QA độc lập phát hiện đường prepared bỏ qua policy chỉ đọc ở HOLD08. Lỗi đã sửa tại HOLD09; bản lỗi và phản ví dụ giữ nguyên.

| Yêu cầu | Kết quả và giới hạn |
|---|---|
| Đo/tái cấu trúc dispatch | Implemented, mock/QA PASS; 200 ms và freshness 250 ms giữ nguyên. Native latency NOT_CHECKED. |
| Journal sau G1 lỗi | Thu lạnh m1105 thực tế, SDK0/guardian0; 86 file/9 thư mục. Journal 23 byte/0 record vẫn OPEN, không có CLOSE. Không suy ra CLOSED_UNUSED. |
| Trạng thái hiện tại dùng chung | Python/Node đối chiếu raw và baseline cũ, đếm 11 generation/3 active/8 archived. OPEN giữ nguyên byte, tính đủ quota, không phục hồi quyền. |
| Native/SITL slot mới | NOT_RUN. Admission disk từ chối trước tạo candidate/slot/actor. m1601/m1602/g108/m1605 còn nguyên chưa dùng. |
| Bảo toàn | 11.067 đường dẫn/32 baseline khớp tại kiểm cuối; năm candidate cũ giữ source/mode/APK, không có file tracked bị thiếu. ENDURE và bản bàn giao không sửa. Không khẳng định đường dẫn gốc hiện diện liên tục trong lịch sử. |

QA độc lập trên bản cuối: 34 phương thức Python liên quan và 21 mô hình consumer Node; thêm sáu kiểm biên độc lập. Không cộng lại 57/17 hồi quy lịch sử thành lượt chạy mới. Đây là bằng chứng source/mock, không chứng nhận bay hay thiết bị thật. Toàn bộ fixture nhỏ của Builder/QA đã được dọn bằng context sở hữu; Root không tạo bản sao dự án, không cài dependency, không build/ký APK.

Admission cuối: AC 100%; metadata và artifact đạt. Free thực 12,035,842,048 byte (11.21 GiB), required 12,663,480,960 byte (11.79 GiB), thiếu 627,638,912 byte. Sàn vẫn 10 GiB cộng ngân sách đỉnh và dự phòng nguyên bản. Metadata headroom 5,001,216 byte; artifact union 18,051,072/20 MiB, chưa tính candidate tương lai. Không nới guard để chạy. Lỗi thiết lập env của Root ở ENTRY01 được giữ hồ sơ và sửa ở ENTRY02; cả hai chỉ là preview, không phải lượt campaign.

Bước tiếp: khi admission thực đạt, freeze một candidate từ HOLD09/gate độc lập rồi hai cold boot Android mới, kiểm lạnh từng lượt, sau đó G108 native. Chỉ tiếp SITL nếu đủ các cổng gốc. APK hiện tại yêu cầu archive toàn bộ journal active đã CLOSED; journal OPEN cũ còn chặn archive, nên không tự đóng, xóa hay gọi maintenance để lách. Khả năng xử lý orphan journal cần một thay đổi lifecycle riêng có hợp đồng và kiểm chứng. Không chạy 10 phút hoặc ký production trong mốc này.

Bằng chứng chính:

- [Source HOLD09](../planning/betarc01/active/BUILDER-HOLD09.json), SHA256 25de1defa08b63a3c6d9d419b328a92a9eca87ff3b3ceb5f34afb1c3e8373432.
- [Gate QA độc lập](../evidence/betarc01/qa/UI-DISPATCH09-INDEPENDENT-GATE01.json), SHA256 8e76fe896426436a1067ac783492ad5c8084dbf7e9e224edbbb36fae24dc7c4e.
- [Admission cuối](../evidence/betarc01/qa/ROOT-UI-DISPATCH09-HOST-ENTRY02.json), SHA256 ad62fc761744faa2ed051a869f7849326877d11facbbf7fa59aa604d57ac9270.
- [Kiểm toàn vẹn cuối](../evidence/betarc01/qa/ROOT-UI-DISPATCH09-FINAL-PRESERVATION01.json), SHA256 3bdd44942003d43bae432400c0b3b368954c99790adf0e7a04fc26524d0dc5eb.
- [Kiểm lạnh journal](../evidence/betarc01/qa/UI-DISPATCH08-M1105-COLD01.json.gz), SHA256 f879cc21174e85cb5b42536b4ad117d0139de55b72fa50e98498baa2e66e3906.
