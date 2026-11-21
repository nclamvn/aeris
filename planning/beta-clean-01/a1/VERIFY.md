# Kiểm Admission cho chuỗi polygon

Lệnh kiểm thật dùng cùng PID để xác minh bundle, đọc Inventory của candidate,
giữ sáu khóa tiền nhiệm và chuẩn bị bàn giao writer. Phạm vi chạy được niêm
phong là fresh-install, sdk-first, sdk-second, native-gate, unused-maintenance
và polygon. Catalogue 21 vai trò tiếp tục tính đầy đủ các nghĩa vụ metadata.
Writer chỉ có thể nhận quyền qua một lần bàn giao. Mất supervisor hoặc đổi
candidate, vai trò hay registry làm mất quyền.

Kiểm tích hợp với số đo nguồn và đĩa giả lập đã chạy Inventory thật, ghi và đọc
ba pha registry dưới sáu khóa thật trong thư mục kiểm thử. Writer nhận lại đúng
cut sau khi registry được ghi và chuyển số dư gốc vào bản nháp ledger. Bảy lease
cũ tiếp tục cách ly, tổng 1.150.976 byte. Test từ chối quyền lần thứ hai,
vai trò ngoài phạm vi, sai thứ tự, sai candidate và permit sau khi kết thúc
supervisor. Chín kiểm thử A0 cũng đạt.

Bundle dùng 40 KiB vật lý. Launcher và loader dùng thêm 12 KiB. Tính cả 5 MiB
dự phòng, tổng vừa đúng 40 MiB. Dự toán metadata là 105.365.504 byte trên trần
101 MiB, đã giữ đủ 148 KiB chẩn đoán một lượt. Đã dọn gói dựng trung gian và
registry kiểm thử.

Cổng production còn chờ điều kiện trong biên nhận. Kiểm thử này xác minh
publisher, reader và seed của writer đầu tiên trong cùng supervisor. Việc
chạy đủ MetadataBudget.admit trên slot thật, truyền capability sang tiến trình
con Android/SITL và khởi chạy năm vai trò sau fresh-install còn chờ nghiệm thu.
Không dùng một lần inspect để ghi registry production và bỏ lại activation.

[Biên nhận máy thật](admission-receipt.json) · [Kiểm tích hợp](test_supervisor.py) ·
[Bằng chứng bảo toàn](preservation.json)
