# OPEN-RECOVERY12. Phục hồi hồ sơ khi producer mất

Thiết kế và thử mock cơ chế giữ được journal OPEN sau khi producer mất, dựa trên replay G107 và G109. Kết quả yêu cầu là một hồ sơ phục hồi và bản sao đúng byte có thể đọc lại sau lỗi giữa chừng. Phạm vi mock đầu tiên chỉ gồm AJ02 đủ header, 0 record, chuỗi registry nguyên vẹn và không có giao dịch pending.

- Khóa theo đúng generation và định danh producer gồm boot, PID, thời điểm bắt đầu, process epoch và key. Cần chứng cứ độc lập về producer đã mất, chặn producer mới nhận quyền ghi và quan sát hai lần đọc dưới cùng fence. Chốt đúng head cuối, TAR gốc và highwater. Mất fence, nhận dạng lẫn, thiếu chứng cứ hoặc đổi byte đều từ chối.
- Ghi PREPARE, giữ bản sao nguyên byte, đối chiếu lần nữa rồi mới COMMIT hồ sơ phục hồi. Thử restart ở giữa các bước, đọc lại, trùng yêu cầu, thay đổi head, hỏng bản sao và mất fence. Trạng thái cuối là INTERRUPTED_PRESERVED. Journal nguồn vẫn OPEN và vẫn tính quota theo Registry17.
- Phân biệt dữ liệu gốc và sự kiện giả lập. Không tạo CLOSE, không khôi phục quyền, không tạo archive plan hoặc mở thiết bị từ mock. Giữ toàn bộ guard 200/250 ms, source/candidate đóng băng và ENDURE.
- Sau mock, dùng replay chỉ đọc để phân loại hồ sơ thật. Chỉ dùng archive gốc khi mọi bằng chứng và cổng hiện có đạt. Chỉ mở SITL ngắn nếu quota đạt và lượt 10 phút sau khi lượt ngắn đạt.
