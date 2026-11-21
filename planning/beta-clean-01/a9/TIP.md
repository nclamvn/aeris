# A9 · Guard giao dịch khởi chạy

Giữ ZIP A8 và A7, R1/R2, ENDURE, toàn bộ slot và bằng chứng lỗi. A9 đọc preimage A8 đúng SHA và mang delta riêng. Sáu vai trò giữ thứ tự. Profile và slot thuộc namespace mới. Không thay trần tài nguyên, dự phòng 5 MiB, freshness, deadlines hay quyền retry.

Dùng guard đã qua phép thử APFS. Registry, audit, profile, slot và escrow chỉ được nhận vào danh sách được phép khi điểm tạo tương ứng xác nhận. Kiểm lại inode/mode, mục nhập ngoài phạm vi và slot còn vắng. Kiểm qua loader/launcher A9 và admission trên host. Admission tính cả A7/A8. Quyền ghi chẩn đoán đã cấp cho A8 là quyền của đúng lượt đó.

## Quyền lượt A9

Trần tổng 42.029.056 byte và đúng một phong bì chẩn đoán 151.552 byte cho sáu bước. Giữ đủ dự phòng 5.242.880 byte và đối chiếu lại các SHA bảo vệ. Kết thúc chuỗi ở lần từ chối hoặc lỗi thật đầu tiên. Chỉ tiếp tục sang vai trò kế nếu hồ sơ trước đóng và đọc nguội đạt. Polygon sử dụng SITL đã ghim và bằng chứng native của chính A9.
