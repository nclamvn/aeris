# Một hợp đồng capsule cho bộ phát, bộ đọc và kiểm quyền

Ngày11/11/2026. LIFECYCLE23 đã vượt admission trước phát hồ sơ nhưng bị từ chối sau khi capsule thật xuất hiện. Bộ phát và hai bộ kiểm dùng status SELECTED_COLD_CHAIN_ROLE; observer metadata vẫn yêu cầu HOST_QUALIFIED_ONE_FRESH_CASE. Đây là lệch hợp đồng, không phải thiếu bộ nhớ hoặc bằng chứng cho phép nới ngân sách.

Chọn một builder/validator nhỏ trong module runtime hiện có cho toàn schema authorization. Bộ phát supervisor, observer hiện trạng, cổng thực thi và reader chẩn đoán đều dùng cùng hợp đồng. Hợp đồng chỉ tạo/kiểm DATA; quyền thực thi vẫn cần toàn bộ host/hash/source/C0/PID/phase/consume và các cổng gốc. Không chấp nhận cả hai status, không sửa capsule hoặc source đã đóng dấu của lượt lỗi.

Kiểm tích hợp phải đi qua chính publisher có ghi file, fsync, readback và reader/FilesystemCut của runtime; các trạng thái chưa phát, đã phát, handoff và consume phải được kiểm riêng. Fixture đặt trong thư mục sở hữu của bài kiểm và không tạo slot thật. Test xanh của schema không được gọi là nghiệm thu Android hoặc bay.

Giữ mô hình ngân sách toàn vòng đời LIFECYCLE23 và mọi guard. Quỹ chẩn đoán hiện đã đầy1191936 byte sau khi giữ lỗi, vì vậy task này sửa source và chứng minh hợp đồng trước slot mới, không tạo một pool khác hoặc tự hoàn quỹ để chạy. Admission tương lai phải công khai điểm chặn này. Phần source/mock có thể hoàn tất độc lập với quyền mở runtime.
