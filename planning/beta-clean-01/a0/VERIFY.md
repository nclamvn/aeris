# A0: nghiệm thu cổng nhập cuộc

**Kết luận: NOT READY.** Đã sửa cách đóng gói và chứng minh ngân sách cho đúng
sáu bước đến polygon bằng nguồn đã xác minh. Cổng chạy thật vẫn từ chối. Không
mở Android/SITL, không tạo slot hay registry thật, không tiêu grant chẩn đoán.

| Cổng | Số đo trong lần kiểm cuối | Kết luận |
| --- | --- | --- |
| Gói | 27.292 byte logic, 28 KiB cấp phát, 19 tệp tái tạo từ R2 bất biến | Đọc lại và khớp SHA |
| Artifact | 39,98/40 MiB, gồm 5 MiB dự phòng, khi chọn một gói mới | Vừa, còn 24 KiB. Nếu vẫn nạp thêm ZIP/seal C0 cũ thì vượt 28 KiB |
| Metadata | 100,50/101 MiB, gồm control đủ 21 vai trò và 148 KiB dự toán chẩn đoán | Số học vừa, owner cũ vẫn lỗi |
| Guardian / campaign | 1.148/2.220 KiB; 332/924 KiB sau precharge registry | Vừa trong sáu vai trò |
| Đĩa | 20,04 GiB có, 21,53 GiB cần, thiếu 1,49 GiB | Từ chối. Cổng integrated hiện hành vẫn cần 32,78 GiB |
| Nguồn | Pin 29%, không AC | Từ chối theo ngưỡng bắt đầu 30% |
| Writer | Sáu khóa thật, 25 namespace vắng, năm PID cũ vắng ở hai đầu; lineage thử nghiệm 592 byte | Bảy lease, 1.150.976 byte, vẫn cách ly. Không cấp writer |

Cùng một candidate digest nối vào role plan, APK gốc, profile và escrow. Đường
đọc gói từ R2 không nạp ZIP/seal C0 cũ; trình dựng và đối chiếu bảo toàn vẫn đọc
chúng để chứng minh nguồn gốc. Gói giữ cả phần lưu console raw đã chuẩn bị.
Đã thực thi reader và đối chiếu 21 vai trò dưới sáu descriptor kế thừa.
Chín kiểm thử đạt, gồm digest sai, tên lặp, sai role, dữ liệu delta hỏng,
preimage lệch, lease lineage và các ngưỡng từ chối. Đóng gói lại tái tạo cùng SHA.
Các bản nháp ZIP do lượt này tạo trước khi xác minh thành công đã được dọn.

Kiểm tra độc lập trước khi làm: bốn manifest bảo vệ với 12.799, 445, 220 và 28
mục khớp; 200 pin nguồn và 486 pin sản phẩm của candidate R2 khớp. Cổng dưới sáu
khóa kiểm lại ledger, escrow, pack, namespace, số byte đã giữ và định danh khóa ở
hai đầu. Không sửa các bản R1/R2 và ENDURE.

**Điều kiện còn lại để cấp quyền:** nối reader gói với validator source-bound và
publisher trong cùng supervisor. R2 kiểm 21 vai trò ở nhiều ingress; sửa riêng
tham số CLI không thay đổi điều đó. Candidate mới phải giới hạn nhất quán ở đúng
sáu vai trò nếu tiếp tục lát cắt polygon, hoặc phải chứng minh đủ ngân sách
integrated. Publisher cần Inventory và chứng cứ AVD thật của chính candidate,
đọc lineage thế hệ mới từ các bản gốc dưới sáu khóa, rồi ràng buộc một grant
chẩn đoán với đúng lần chạy. Số 592 byte chỉ chứng minh dạng tham chiếu vừa bound
768 byte, chưa thay cho reader/writer của ledger. Không ghi live registry riêng
trong một lệnh kiểm: quyền kích hoạt một lần thuộc supervisor vừa hoàn tất fsync,
nên lệnh kiểm thoát ra sẽ để lại một slot không được tự mở lại.

[Biên nhận](cold-receipt.json) · [Hợp đồng A0](TIP.md)
