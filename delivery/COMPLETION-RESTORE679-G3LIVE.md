# G3LIVE: hoàn tất phục hồi 679 đường dẫn

08/11/2026. **Đã phục hồi và kiểm độc lập đủ 679/679 đường dẫn được duyệt. Chưa chạy emulator hoặc Android–SITL.**

Đúng một lượt thực thi theo kế hoạch đã duyệt, không tự thử lại: 643 bản sao độc lập và 36 alias chỉ đọc dùng chung inode với 4 bản gốc đã tính dung lượng. Tất cả 679 đích đúng SHA256, kích thước, mode và loại file khi đọc kiểm độc lập sau phục hồi. Nhật ký lưu đủ 679 INTENT + 679 COMMITTED đúng thứ tự, đồng bộ bền vững trước/sau ghi. Không ghi đè file đang có; không còn file tạm của lượt phục hồi. Các bộ kiểm trước ghi gồm 25 kiểm Builder và các nhóm đối kháng QA riêng, không được cộng thành số chuyến bay.

Nguồn G3 cũ 210 file và bộ chuẩn bị mới 218 file vẫn giữ nguyên byte. HEAD và index không đổi, toàn bộ 143 trạng thái Git báo xóa lúc vào việc đã hết, không commit các đường dẫn thiếu thành thay đổi xóa. Không chỉnh sửa guard, build/sign APK, đóng gói candidate, tạo AVD hay ghi lại receipt lịch sử. Tệp APK/SITL cũ chỉ được phục hồi đúng byte gốc, không được thực thi.

72 đích trước thiếu thông tin quyền đã đối chiếu biên bản cũ, mode 0644. Chính sách mode có 367 đích dựa trên ghi nhận sau phục hồi trước, 48 đích có mode khai báo trong plan, 264 đích lấy mode từ donor hiện tại đã xác minh. Không khẳng định đã quan sát được mode khi tạo file lần đầu cho mọi đích. 36 alias bất biến giữ mode 0444; nội dung, inode và quyền của donor không đổi, số link/ctime chỉ thay đổi theo các liên kết được cho phép.

Dung lượng artifact trước/sau đều 25.952.256 byte, dưới trần 32 MiB; không tăng quota hoặc loại lịch sử khỏi phép tính. Admission đã vượt lỗi membership mất artifact: ba dự toán disk/artifact/metadata đều đạt. Status thật là `WHOLE_CAP_FORECAST_ONLY_FRESH_NATIVE_ADMISSION_REQUIRED`; đây chưa phải nghiệm thu runtime hoặc quyền vượt các cổng native.

Kiểm toàn kho đọc 68.626 đường dẫn: không còn issue candidate, không có sai lệch nội dung mới. Các đường dẫn ENDURE thuộc manifest đã được kiểm không thiếu/đổi SHA, không viết lại lịch sử và không suy ra hiện diện liên tục. Hai khác biệt README/ROADMAP có từ trước được giữ nguyên.

**Vẫn còn một mục nằm ngoài 679 đường dẫn được duyệt:** `research/gcs34/__pycache__/capture.cpython-314.pyc`. Chưa có nguồn đúng SHA, không tái biên dịch hoặc tạo thay thế. Vì vậy báo cáo kiểm toàn kho vẫn FAIL cho đúng mục này; không chuyển thành PASS giả. Nghiệm thu native/helper OPEN/AP reboot và Android–SITL chưa chạy, vẫn phải qua đủ cổng hiện có.

Hồ sơ: `evidence/betasim-g3-live/recheck-20261108/restore679-post/completion01.json`; nhật ký từng đích: `restore679-prep/restore679-attempt01/rows.jsonl`; kiểm độc lập: `restore679-post/qa/verification01.json`; toàn kho: `restore679-post/protected01.stdout`; admission: `restore679-post/admission01.stdout`.
