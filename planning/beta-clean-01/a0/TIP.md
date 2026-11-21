# A0: cổng nhập cuộc cho lát cắt polygon

Quyết định kiến trúc: tách (1) gói runtime và ngân sách ứng viên, (2) bàn giao
writer sống, (3) quyền mở actor. A0 dùng lại APK bất biến của R2. Đóng đúng một
bundle gồm phần khác biệt lossless so với candidate bất biến; không xóa các gói
C0/review đã lưu và không cộng tín dụng từ lease lỗi. Ngân sách mới chỉ dành cho
sáu bước đến polygon, không thay cổng integrated 21 bước đang bảo vệ ingress R2.

Bằng chứng chấp nhận: gói đọc lại từ đĩa, giải mã độc lập khỏi ZIP/seal C0 cũ,
từng module khớp SHA và compile được; ngân sách tính dưới sáu khóa thật, kiểm
lại bản gốc trước/sau, charge đủ 21 control records và 148 KiB cho tối đa một
lượt chẩn đoán. Mọi mốc 40 MiB/5 MiB, 101 MiB, 100/200/250 ms và các guard khác
giữ nguyên. Quy tắc xuất bản một lần của R2 tiếp tục áp dụng cho R2.
Biên nhận không đủ thay cho publisher cùng supervisor, real inventory hoặc
permit; không xuất bản live registry hay khởi động Android/SITL qua công cụ này.

Loại bỏ phép cộng ba bundle trùng nội dung khỏi dự toán runtime, với điều kiện
runtime kế nhiệm đọc duy nhất bundle mới cộng candidate R2. Giữ riêng số đo cho
trường hợp cả ba cùng là đầu vào runtime. Chi phí đầy đủ của publisher/reader
bổ sung phải được đo trước khi coi bundle đủ để chạy.
