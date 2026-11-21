# A8 · Tách định danh candidate khỏi kho artifact

Candidate A8 dẫn xuất từ ZIP A7 đã ghim SHA. Sáu driver nhận ZIP và SHA trên argv. Cùng một hàm xác minh ZIP và trả thư mục R2 cho các reader cũ. Biến lưu đường dẫn kho luôn trỏ vào thư mục R2 đã xác minh. A8 dành sáu slot mới và profile riêng, giữ registry, profile, log và các byte A7 tại chỗ.

Cổng trước quyền chạy gọi điểm vào --inspect của chính các driver sẽ thực thi. Mỗi điểm vào chạy qua kiểm tham số, nguồn và đường preview10 thật tới bộ kiểm kê filesystem. Ghi bằng chứng riêng về kho artifact, ZIP và SHA. Kiểm từ chối trực tiếp khi thiếu permit. Trình tự escrow, quyền archive, bằng chứng cold boot, gate native và các điều kiện sau kiểm kê tiếp tục do luồng thực thi kiểm.

Giữ trần 40 MiB gồm tối thiểu 5 MiB dự phòng, metadata 101 MiB, hạn 100/200/250 ms, nguồn, đĩa, pacing và một lượt chẩn đoán đã duyệt. Đo tài nguyên và hồ sơ lượt A7 trước khi xét quyền ở namespace mới.

## Kết quả kiểm

A8 SHA-256 `eef5c582768da62ff051e1f1c57e18a39671eae3edd607b0632dc7169d13a026`. Cả sáu điểm vào thật `fresh-install → sdk-first → sdk-second → native-gate → unused-maintenance → polygon` đã chạy qua parser, nguồn đã ghim và bộ kiểm kê filesystem. Từng driver trả cùng SHA A8, đường ZIP và thư mục R2 riêng. Sáu ca truyền thư mục R2 vào tham số ZIP và sáu ca đòi chạy thiếu permit đều bị chặn. Profile chưa tồn tại được đọc qua bằng chứng vắng mặt gắn với vai trò và sáu khóa. Bằng chứng chỉ đọc này không giảm dự phòng dung lượng hay cấp quyền writer.

Admission trên host giữ sáu khóa và trả `REFUSED`. Pool R1/R2 chiếm 36.646.912 byte, A7 và A8 mỗi gói cùng hai wrapper chiếm 53.248 byte và dự phòng chiếm 5.242.880 byte. Tổng 41.996.288 byte vượt trần 40 MiB đúng 52 KiB. Lượt A7 đã dùng một lượt chẩn đoán được cấp và giữ 16 KiB log vật lý. Metadata dự toán 105.439.232/105.906.176 byte.

Sáu slot mới, profile AVD và registry A8 vẫn trống. Chưa kiểm cold boot, archive thực hay Android–SITL với A8. Đã đối chiếu 13.492 mục R1/R2 và ENDURE theo manifest hiện hành, cùng 33 tệp A7 và hồ sơ lỗi theo SHA, kích thước và mode. Đã dọn hai ZIP nháp dùng để kiểm, giữ bản ZIP A8 đã đối chiếu. Phép kiểm do cùng tác giả thực hiện.

[Biên nhận sáu driver](driver-entry.json) · [Admission trên host](admission.json) · [Dấu vân tay A7](a7-preservation.json)

## Lượt A8 sau khi được cấp ngân sách

Trần artifact của A8 được nâng thêm 52 KiB và có một lượt chẩn đoán 148 KiB riêng. Gói thực thi SHA-256 `762c57d46eaf15ede9bc6dc1a7da830f08d3b471a91e604a2f736146b27670a6`. Admission đạt ở 41.996.288 byte, đúng trần đã duyệt và gồm đủ 5 MiB dự phòng. Metadata dự toán 105.443.328/105.906.176 byte. Cả sáu điểm vào chỉ đọc đã qua kiểm trên đúng SHA này. Supervisor cũng chạy lại sáu điểm vào dưới khóa trước khi phát hành quyền. Supervisor A8 tái sử dụng mã A7 đã ghim SHA.

Lượt thật đã mở `m5101`, tạo cấu hình AVD và nhận writer qua registry. Driver đi qua lỗi đường dẫn A7 và dừng ở `POLYGON_FRESH_NAMESPACE_DRIFT` trong lúc chuẩn bị ghi sổ metadata. Không có escrow hay ledger đã ghi. Android và SITL chưa khởi động. Năm bước sau chưa được cấp quyền. Tiến trình đã thoát, raw stderr và kết quả đóng đều khớp SHA. Lượt chẩn đoán mới đã được sử dụng, giữ nguyên 16 KiB log vật lý.

Đã dùng bộ đọc gốc của A8 để tái hiện trên APFS. Tạo thư mục slot hiện tại làm số liên kết của thư mục cha tăng từ 2 lên 3, dù inode, mode và sự vắng mặt của slot kế tiếp vẫn đúng. Guard đang so sánh cả số liên kết trong lần kiểm lại. Phép thử trước khi cấp quyền đi tới kiểm kê, nên chưa bao phủ thay đổi thư mục hợp lệ trong lúc writer bắt đầu giao dịch.

Chuỗi cần một phép thử xuyên suốt từ preflight qua nhận quyền, tạo slot và ghi sổ trong namespace thử. Phép thử đó cần chấp nhận thay đổi đã khai báo và từ chối thư mục lạ, alias hoặc thay inode. A7, R1/R2, ENDURE và toàn bộ bằng chứng lượt A8 được giữ.

[Admission được duyệt](admission-authorized.json) · [Sáu điểm vào cùng SHA](driver-entry-authorized.json) · [Lượt thực tế và phép tái hiện](attempt-authorized.json)
