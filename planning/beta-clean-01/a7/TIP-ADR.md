# Candidate ZIP xuyên suốt tiến trình host và Linux

Supervisor, Guardian, Node, backend và AP dùng SHA của cùng capsule làm định danh phiên. APK và các module kế thừa tiếp tục qua bộ kiểm SHA R2. Node dùng bootstrap có nguồn trong capsule, giữ kiểm nguồn và alias gốc, rồi ràng buộc descriptor với SHA của ZIP. Backend và AP nhận cấu hình từ cùng byte đã kiểm SHA. Container đọc ZIP qua mount chỉ đọc. Host vẫn đo cấp phát APFS trước khi chạy. Linux đối chiếu nội dung và metadata cấp phát do host giữ.

Thử đường nạp thực trên host và Linux trước khi xét slot một lần. Sáu mốc, audit, kế nhiệm và toàn vẹn cần biên nhận riêng. Không mở m5001 khi bất kỳ đường gọi thật nào còn không tương thích.

## Kết quả

Candidate SHA-256 `14864504580ee7b1dc156f882b946dac00ee374e3d16895c3b53414baf20b85e`. ZIP dùng 33.317 byte logic và 36 KiB cấp phát. Launcher và bộ nạp dùng 16 KiB. Giữ trần artifact 40 MiB và dự phòng 5 MiB.

| Hạng mục | Phép kiểm và kết quả |
| --- | --- |
| Node | Lấy argv từ `WorkbenchRuntime.start_companion`. Tiến trình Node thật đọc cùng ZIP, kiểm sáu descriptor khóa và pipe của supervisor. Từ chối SHA sai, thiếu fence và descriptor của candidate khác. Descriptor đúng SHA đi tiếp tới cổng owner gốc. Argv 3.549/4.096 byte. |
| Backend và AP | Kiểm argv từ `SimulationLauncher` rồi gọi hai điểm vào thật ở chế độ probe trên macOS và Linux ARM. Hai tiến trình xác nhận cùng SHA ZIP, cấu hình và APK. Host từ chối SHA cấu hình và PID cha sai. AP qua kiểm trước khi spawn với binary, clockprobe, tham số và state gốc. Dùng image ARM có sẵn `rtr-aeris-sim32-trace-builder:local` qua digest cố định cho phép thử chỉ đọc. |
| Sáu bước | Sáu tiến trình Guardian giữ sáu khóa gốc. Sáu driver kiểm và biên dịch từ nguồn đã ghim. Kiểm thứ tự qua sáu trạng thái đóng trong escrow fixture. Bỏ bước, sửa terminal và phát lại bước đã đóng đều bị từ chối. |
| Admission chỉ đọc | Host đạt nguồn AC, 42,42 GiB trống so với 21,53 GiB cần, artifact 40 MiB đã gồm dự phòng và metadata 105.365.504/105.906.176 byte. Sáu khóa được giữ, năm PID m4901 đã vắng và không hoàn quỹ lượt lỗi. |
| Bàn giao writer | Phiên nhận writer thật chạy với registry thử và bốn hồ sơ điều khiển fixture. Audit được tiêu thụ trong cùng PID nhận. Marker bị sửa và yêu cầu mở bước sau khi chưa có đóng hợp lệ đều bị từ chối. |
| Bảo toàn | 13.492 mục trong bốn manifest khớp SHA, kích thước và mode, gồm 301 mục ENDURE. Năm ZIP nháp và thư mục kiểm tạm đã được dọn. Docker không thu hồi byte nào. |

**Chưa nghiệm thu mở m5001.** Launcher A7 có đường đọc admission, nhận writer và xác minh các tiến trình con. Đường phát hành biên nhận host và quyền thực thi từ supervisor cũ chưa nối với ZIP A7 cho sáu vai trò. Chưa có bàn giao writer trên registry thật. Các slot, profile Android và escrow A7 vẫn trống. Các phép thử do cùng tác giả thực hiện. Guard 100/200/250 ms, nguồn, đĩa, quota, pacing và R1/R2, ENDURE được giữ.

[Biên nhận chuỗi](chain-rehearsal.json) · [Biên nhận writer](writer-rehearsal.json) · [Đối chiếu bảo toàn](preservation.json)
