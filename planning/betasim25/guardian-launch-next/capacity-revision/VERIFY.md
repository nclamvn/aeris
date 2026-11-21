# Chi phí bản kế tiếp và bàn giao m4901

**Admission REFUSED.** Đã triển khai ba phần giảm chi phí trong bản nguồn cô lập. Đủ ngân sách campaign theo cấu trúc registry tham chiếu. Guardian và cách đóng gói candidate chạy được vẫn chặn lượt mới.

| Khoản | Kết quả theo nguồn đã kiểm |
| --- | --- |
| Campaign | Giảm 84 KiB cho 21 bước. Cần 892 KiB gồm 20 KiB dự toán registry, còn dư 52 KiB. |
| Guardian | Đỉnh cấp phát giảm từ 868 xuống 860 KiB. Quỹ chung vẫn thiếu 632 KiB. |
| Gói nguồn | 2.983 byte, cấp phát thực tế 4 KiB. Giải ra đúng SHA-256 của cả bốn file thay đổi trên nền R2. |
| Candidate chạy được | Cách đóng gói hiện tại dự toán 152 KiB cho nguồn đã có, thiếu 100 KiB so với dư địa 52 KiB. Dự toán này chưa gồm đầu vào niêm phong và bàn giao mới. |
| Metadata và đĩa | Còn 528 KiB dưới trần metadata theo các đầu vào đã biết. Đĩa đạt mức tham chiếu của toàn lượt R2 lúc đo. |

Campaign xác định biên nhận attempt theo đúng đường dẫn candidate, SHA, ordinal và cận số của ba mốc thời gian. Writer kiểm kích thước trước khi ghi. Dữ liệu biên nhận, ngưỡng cũ 8 KiB, giới hạn số lượt, bộ đếm và dự phòng giữ baseline lỗi vẫn được bảo toàn. Nếu cận theo đường dẫn vượt 4 KiB, dự toán và writer cùng dùng lại cận 8 KiB.

Guardian tách phần giữ quỹ cho truy vấn PID và phần ghi `launch.json` theo thứ tự thực thi. Client từ chối truy vấn khi stage ghi launch còn hoạt động. Cận capture console 500 KiB, lease cấp trước 516 KiB, audit, raw, đóng lỗi và các cận mỗi bước giữ nguyên. Kết quả giảm 8 KiB là cận theo luồng nguồn, chưa phải số đo runtime.

Gói delta chỉ phục vụ lưu và chuyển nguồn offline. Bộ đọc kiểm hash của bản sửa đổi và từng file trước/sau khi giải. Candidate hiện vẫn cần các object vật lý và namespace riêng theo đường nạp R2. Dự toán gói chạy được dùng định dạng manifest thu gọn, tái dùng object đúng SHA và tính chi phí block cho file mới. Kết quả 152 KiB là phép chiếu theo cách đóng gói thường, không phải phép đo của một candidate đã tạo.

Mock bàn giao đọc ledger, đầu escrow, registry R2, Guardian pack và replay raw chẩn đoán của `m4901`. Bảy lease với tổng 1.150.976 byte tiếp tục cách ly. Kiểm nguồn từ chối khi hash ledger sai. Trình kiểm dùng sáu khóa fixture và mô phỏng quan sát PID. Khóa bận hoặc producer còn hiện diện đều bị từ chối. Bộ fence chạy thật hiện chỉ hỗ trợ nhóm hai hoặc bốn khóa và chưa có đường kế nhiệm đã niêm phong để giữ cả sáu khóa qua một lần bàn giao.

Bảy ca kiểm bản kế tiếp và tám ca GuardianClient trước đó đạt. Bốn danh mục bảo vệ R1/ENDURE khớp 12.799, 445, 220 và 28 mục. Candidate R2, ledger, escrow và Guardian pack được đối chiếu với nguồn đã khóa. Các guard thời gian, đĩa và trần lưu trữ giữ nguyên. Khoản chẩn đoán 148 KiB đã cấp vẫn chưa dùng. Android–SITL ở trạng thái `NOT_CHECKED`.

```sh
python3 -I -S -B planning/betasim25/guardian-launch-next/capacity-revision/test_capacity.py
python3 -I -S -B planning/betasim25/guardian-launch-next/capacity-revision/verify_capacity.py
```

Số byte, hash và lý do từ chối nằm trong [admission-projection.json](admission-projection.json). Gói delta và [source-revision.json](source-revision.json) đi cùng nhau.
