# Đường nạp ZIP trước khởi chạy polygon

Launcher kế nhiệm nạp trực tiếp ZIP bất biến đã niêm phong ở A1. Loader kiểm
SHA của ZIP, bản nền R2, nội dung các mô-đun, APK kế thừa, guard và sáu cặp
vai trò với slot. Bộ đọc writer kiểm hợp đồng nguồn trong cùng tiến trình.
Các driver được đối chiếu với nguồn đã ghim trước khi kiểm Admission.
Launcher mới dùng một block, cùng mức cấp phát với launcher A1.

Launcher A2 dùng để kiểm nguồn, quyền và ngân sách trước khi ghi. Phép gọi
WorkbenchRuntime chỉ đọc tái hiện lỗi khác tại candidate.json. Runtime vẫn
mở manifest qua API dành cho candidate dạng thư mục. Trước khi tiêu một lượt
slot, cần thống nhất hợp đồng đọc candidate giữa launcher, WorkbenchRuntime và
các tiến trình con, đồng thời nối writer đã cấp với chính tiến trình nhận.
Các lần từ chối không tạo registry hay slot.

Bằng chứng gồm biên nhận Admission trên máy thật, sáu kiểm tra nguồn driver,
ca SHA sai và vai trò ngoài phạm vi bị từ chối, và lỗi constructor của runtime.
