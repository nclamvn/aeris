# OPEN11. Preflight journal trước archive

Xác minh điều kiện archive bằng verifier gốc trên mock, rồi đối chiếu dữ liệu Android đã đóng G109 bằng thao tác chỉ đọc. Mỗi journal trực tiếp phải khớp bytes, highwater, head neo độc lập và bằng chứng đóng gốc của đúng generation. Fixture tự sinh chỉ chứng minh hành vi verifier.

Giữ toàn bộ guard Registry17 và các giới hạn 200/250 ms. Các giá trị OPEN, UNRESOLVED, pending, thiếu bản gốc, không khớp định danh, head cũ hoặc xuất hiện journal ngoài bộ dự kiến đều từ chối. Header rỗng, process kết thúc và kết quả cold boot không chứng minh thao tác CLOSE. Giữ nguyên lịch sử G107/G108/G109, source/candidate đóng băng và ENDURE.

Preflight chỉ đưa ra kết quả kiểm hồ sơ. Nếu đủ bằng chứng thật, dùng maintenance qua cổng gốc và đối chiếu receiver, registry và trạng thái sau restart trước khi tính quota. Chỉ mở Android–SITL ngắn sau khi quota đạt. Lượt 10 phút phụ thuộc lượt ngắn đạt.

Kiểm các ca all-direct CLOSED có nguồn, OPEN rỗng, UNRESOLVED, pending, nguồn/định danh sai, CLOSE tự tạo, head lùi và thiếu journal. Đối với lịch sử có OPEN không thể phục hồi bằng giao thức hiện tại, giữ bytes và quota, ghi rõ cổng chặn.
