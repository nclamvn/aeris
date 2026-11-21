# Lưu console Guardian trong quỹ raw hiện có

**Mock đạt. Kiểm bàn giao thật đã chạy dưới sáu khóa. Admission từ chối.**

## Phạm vi triển khai

- Lưu nguyên byte console vào thư mục raw của ca đã đăng ký, có biên nhận đúng slot, run, candidate và SHA-256. Mock gọi đúng `Campaign.case` từ ZIP đã niêm phong để tạo biên nhận. Các vai trò thiếu ca raw tiếp tục giữ console trong gói Guardian.
- Đối chiếu dự phòng ArduPilot, tính block đã cấp cho cả raw và AP-state, tính chi phí file mới theo block và tính cả hai bản ledger tại thời điểm commit. Ca còn dự phòng AP bị từ chối. Mô-đun nhận bằng chứng đóng ca qua giao diện gọi rõ ràng, mock kiểm SHA của các file AP đã đóng.
- Đồng bộ file và thư mục, đọc lại console và metadata, rồi phục hồi đầy đủ từng pack V2 theo SHA gốc. Ledger chỉ thay bằng bản mới sau khi các kiểm này đạt. Khi gián đoạn sau ghi raw, lượt mock tiếp theo chỉ nhận lại file khớp byte và giữ inode. File sai SHA hoặc sai quota khiến ledger giữ nguyên.
- Bộ kiểm kê đóng băng của C0 tìm case receipt dưới `attempts/` ở các slot mới, trong khi writer từ ZIP tạo receipt ngay tại thư mục slot. Mô-đun cô lập đã kiểm đường liên kết bằng tên, slot, run và SHA của receipt thật do writer tạo trong fixture. C0 chưa dùng mô-đun này để kiểm kê hoặc cập nhật ledger runtime.

## Kiểm chứng

| Đối chứng | Kết quả |
| --- | --- |
| Khôi phục pack trên đúng mẫu ít lặp | 20/20 khớp từng byte |
| Console lưu raw | 13 vai trò, 1.320 KiB |
| Console giữ trong Guardian | 7 vai trò |
| Raw đo gồm console, dữ liệu mock hiện hữu và thư mục | 1.528 KiB |
| Guardian tại đỉnh commit ledger | 348 KiB trên cận 1.560 KiB của đối chứng |
| Ca từ chối hoặc lỗi tiêm | 10, gồm tràn quỹ, sai receipt, sửa file AP, đổi byte console và gián đoạn trước ledger |
| Bàn giao `m4901` và C0 `m5001` | Inventory đọc dưới 6 khóa gốc, escrow và ledger khớp trước/sau, 5 PID tiền nhiệm vắng |
| R1, R2, ENDURE | SHA/mode/size khớp các manifest bảo vệ, kiểm thêm 223 đầu vào R2 |
| Tích hợp vào C0 và SITL | NOT_CHECKED |

Cận 348 KiB thuộc mẫu đóng ca mock. Trong lượt kiểm thật, cận Guardian tuần tự của C0 vẫn thiếu 248 KiB, cùng với cổng dung lượng toàn chiến dịch từ chối. Biên nhận cold ghi số byte đĩa tại thời điểm đo. Registry chưa phát hành và ledger thật ghi nhận 0 byte giảm quỹ. Các gói R1, R2, bằng chứng ENDURE và guard được giữ nguyên.

[Biên nhận mock](raw-console-mock.json) · [Biên nhận sáu khóa và admission](raw-console-cold-receipt.json)
