# Kiểm giao dịch khởi chạy trong namespace thử

- Gắn phép thử với đúng SHA ZIP A8. Dùng đường dẫn riêng trên cùng filesystem và sáu khóa riêng. Kiểm quyền theo vai trò trước khi tạo slot.
- Chạy cùng giao dịch với phép so sánh A8 và với cách kiểm danh sách mục nhập theo phạm vi ghi. Tạo registry, slot và cây profile có khai báo. Xác nhận các thay đổi hợp lệ ở từng điểm cam kết.
- Dùng writer, ledger, escrow và bộ kiểm bước kế của mã đã niêm phong. Cấp dữ liệu inventory và xác nhận đóng actor từ fixture. Chạy tiến trình Python riêng để kiểm producer đã thoát.
- Thử sai SHA, thay đổi ngoài phạm vi, alias, thay inode, bước sai thứ tự, producer còn sống và hồ sơ đóng bị sửa. Ghi kết quả tại từng điểm và kiểm lại file bảo vệ. Trạng thái đủ điều kiện ở đây chỉ áp dụng cho fixture, chưa cấp quyền tiếp theo.
