# OPEN-FENCE13. Kiểm khóa ghi theo primitive của Android

Mục tiêu là xác minh nguồn producer G107 theo dữ liệu Android gốc và thử primitive khóa thật trên đúng AVD aeris-beta-m1, serial emulator-5582. Dùng một helper chẩn đoán cô lập, không thay APK, source/candidate đã đóng băng hay ENDURE.

- Replay bản ghi STATUS, boot và định danh producer G107. Phân biệt kết thúc kernel đời cũ, PID tái sử dụng, process chưa xác định và trạng thái CLOSE.
- Dùng đúng đường dẫn guard.lock của Registry17, UID ứng dụng và khóa độc quyền toàn file bằng FileChannel. Từ chối alias hoặc file khác inode. Không tạo hoặc ghi file khóa. Thử ba quá trình độc lập gồm giữ khóa, cạnh tranh bị từ chối trong khoảng giữ, và lấy lại sau release. Giữ hạn acquire 100 ms của primitive. Giới hạn cửa sổ giữ khóa và hoàn tất không dùng thiết bị điều khiển.
- Mock/JVM trước. Android cần launcher/role đã ghim, host admission thật và lệnh/helper hợp lệ. Chỉ quan sát thiết bị thuộc lượt được sở hữu, cổng 5582, package và boot đúng. Không dùng slot cũ sai mục đích hoặc lấy hồ sơ G109 thành lượt thất bại. Không làm yếu hạn 200/250 ms.
- Nếu chứng minh được xung đột trên Android, chỉ kết luận phạm vi các writer cùng dùng guard.lock và khoảng thời gian đã đo. Cần chứng cứ riêng cho hai lần đọc và commit hồ sơ phục hồi dưới cùng fence. Không đổi journal OPEN thành CLOSE hay trả quota từ kết quả kiểm primitive.
- Archive vẫn theo verifier Registry17. SITL ngắn chỉ khi quota đạt, lượt 10 phút phụ thuộc lượt ngắn đạt.
