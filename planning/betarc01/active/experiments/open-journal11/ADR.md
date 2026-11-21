# Tách kiểm hồ sơ khỏi thao tác archive

Registry17 hiện cho phép archive bộ đầy đủ các journal trực tiếp sau khi xác minh trạng thái terminal gốc. `InputJournal.close()` ghi CLOSE từ producer sở hữu stream. Broadcast quản trị chỉ có PREVIEW, APPLY và RECOVER cho giao dịch archive. RECOVER đi qua luồng archive với cờ khôi phục và vẫn yêu cầu các thành viên đủ điều kiện. Giao thức không có lệnh để tiến trình khác đóng journal OPEN.

Giữ nguyên hợp đồng đó trong OPEN11. Cổng chỉ đọc dùng dữ liệu gốc và tiêu chí đầy đủ của verifier; không cấp quyền cho Android. Gói backup và receipt đọc lạnh có thể chứng minh byte bảo toàn hoặc trạng thái OPEN. Chỉ dữ liệu đúng loại, đúng nguồn và đúng generation mới chứng minh CLOSE. Việc gắn nhãn hoặc viết lại lịch sử theo suy đoán sẽ làm mất ý nghĩa kiểm chứng.
