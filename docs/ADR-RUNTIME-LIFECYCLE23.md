# LIFECYCLE23: lưu nguyên vẹn và tính một ngân sách xuyên suốt

Ngày 10/11/2026. Mục tiêu là loại bỏ vòng cài riêng rồi xin tăng ngân sách cho bước kế tiếp. Chưa có tuyên bố nghiệm thu Android hay bay SITL.

Giữ hai giới hạn raw thực tế cùng lúc: 128 KiB cộng dồn trong cohort và 128 KiB cho mỗi vai trò. Phản ví dụ của CAMPAIGN22 yêu cầu thêm trọn128 KiB sau output cũ là một mở rộng giả định bị guard hiện tại từ chối, không phải trace hợp lệ để buộc cấp thêm ngân sách. Mô hình mới chỉ được cấp cho tập trace thực sự được phép, đồng thời phải đóng đúng và ghi không hoàn chỉnh khi chạm quota.

Chọn arena raw cố định128 KiB với stdout ghi từ đầu và stderr ghi ngược từ cuối, giữ nguyên thứ tự từng stream khi đọc lại. Quyết định này nhằm loại bỏ phân mảnh hai file mà không nén dữ liệu hay bỏ byte. Không giả định sparse zero là dữ liệu đã quan sát; intent và result/closure bền vững quyết định trạng thái, còn ACTIVE hoặc ghi dở sau restart phải dừng.

Chi phí control cần được chứng minh cho toàn sáu/bảy vai trò và một lỗi trước khi cài. Những trường context giống hệt có thể được lưu một lần khi kiểm đúng danh tính và tái tạo nguyên bản; thời gian, PID, input, trạng thái và bằng chứng mới vẫn phải được thu độc lập. Chưa đo không được coi là tiết kiệm đã đạt.

Baseline AVD phải đi qua owner campaign hiện có: quan sát trong bộ nhớ, claim thật, ghi nguyên bản có debit và fsync/readback, rồi mới cho phép actor. Escrow giữ remaining qua các vai trò; không tự tạo quỹ mới hoặc đặt lại owner sau mỗi lượt. Cần chứng minh baseline cộng mọi report/clock/attempt/case và nhánh lỗi vẫn vừa1 MiB theo toàn kế hoạch21 vai trò.

Chỉ một công thức actual + held + remaining được dùng tại preview, claim, đóng và restart. Mỗi original đã materialize chỉ thay đúng nghĩa vụ tương ứng một lần; không xóa dữ liệu hay ghi nhận credit cho owner lỗi. Giữ metadata101 MiB, diagnostic1164 KiB, artifact40 MiB và6 MiB dự phòng cùng mọi guard thời gian, nguồn, đĩa, source và quyền.

Sau mock toàn chuỗi và QA độc lập, đóng dấu đúng một assembly rồi mới quyết định đóng gói và chạy. Không biến lower bound thành số tiền đủ, không đoán tỷ lệ nén, không nhận test xanh làm bằng chứng chuyến bay, không tiếp tục tạo thêm candidate rời rạc.

## Một file vật lý có một miền sở hữu

Kiểm độc lập phát hiện manifest e5f114… là cùng một file, nlink1, được tính trong artifact union rồi cộng lần nữa vào metadata khi duyệt selected readInput. Tại lần kiểm, file có121.930 byte logic và122.880 byte cấp phát; cả SHA hiện tại và candidate ID vẫn khớp nguồn. Nhánh duyệt artifact ban đầu vốn loại candidate khỏi metadata, nhưng nhánh bổ sung readInput chưa giữ cùng quy tắc sở hữu.

Chọn sửa phân loại theo đúng một lần quét: readInput chỉ được giữ trong miền artifact khi đúng đường dẫn nằm trong các artifact root đã đăng ký, đã được artifact union tính đủ, và toàn bộ danh tính file hiện tại (device/inode/type/nlink/size/blocks/mtime/ctime) khớp bản quan sát trong cùng cut. Không có credit theo SHA trùng, đường dẫn gần giống, inode từ cut cũ hoặc hardlink ngoại lai. Thay đổi giữa hai lần quan sát làm cut bị từ chối.

Giữ nguyên readInput trong graph, phép đọc và kiểm SHA hiện tại của toàn manifest, đối chiếu source/failed ownership/PID, trần artifact40 MiB với6 MiB dự phòng và trần metadata101 MiB. Đây là bỏ phép cộng trùng cùng file vật lý, không bỏ dữ liệu khỏi mọi quota, không chuyển kiểm hiện tại thành ASOF và không hoàn quỹ cho owner lỗi. Kết quả phải công bố riêng số byte input đã được miền artifact sở hữu.
