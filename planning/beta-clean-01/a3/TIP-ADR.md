# WorkbenchRuntime đọc manifest từ ZIP

Candidate kế nhiệm giữ định danh ZIP riêng với đường dẫn APK và các tài nguyên
bất biến kế thừa từ R2. WorkbenchRuntime đọc lại ZIP trực tiếp bằng loader
đã niêm phong, đối chiếu byte của module đang chạy, rồi hợp nhất các pin nguồn.
Spec và slot phải khớp với candidate. Runtime đã nạp từ ZIP từ chối quay về
candidate thư mục. Đường đọc thư mục gốc tiếp tục qua kiểm hồi quy.

Admission máy thật đạt trong trần artifact 40 MiB với 5 MiB dự phòng.
Constructor tạo được đối tượng Workbench cho cả sáu slot theo đúng thứ tự.
Kiểm bootstrap dừng ở guard yêu cầu phiên audit đang hoạt động trong chính
tiến trình nhận. Launcher mới chưa thiết lập phiên tiêu thụ audit và bàn
giao durable cho đường chạy Android–SITL. Không mở slot thật trong lượt kiểm
constructor. Quyền khởi chạy từng bước còn chờ nghiệm thu.

Biên nhận máy thật ghi SHA của gói, kiểm Inventory dưới sáu khóa, số dư,
và lỗi bootstrap. Các test kiểm cả candidate thư mục và ZIP, từ chối SHA sai,
slot ngoài phạm vi, spec sai và việc đổi sang thư mục sau khi nạp ZIP.
