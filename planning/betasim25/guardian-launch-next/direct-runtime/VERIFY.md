# Nạp trực tiếp từ gói và kiểm ngân sách Guardian

Admission từ chối. Gói nạp trực tiếp dùng 48 KiB trên đĩa, trong dư địa 52 KiB. Guardian thiếu 632 KiB tại thời điểm xét cấp phát. Bài Android–SITL có trạng thái `NOT_CHECKED`.

| Hạng mục | Kết quả |
| --- | --- |
| Đóng gói | ZIP 46.225 byte, cấp phát 49.152 byte, gồm bootstrap, bảy mô-đun Python và một mô-đun Node. |
| Nguồn runtime | Python biên dịch byte đã kiểm SHA từ ZIP. Node kiểm SHA rồi import byte trực tiếp. Mock chạy hai ca bootstrap Guardian và đối chiếu SHA của 51 mô-đun kế thừa từ R2. |
| m4901 | Một supervisor giữ sáu khóa fixture qua hai tiến trình. Cả hai chặn thao tác mới sau EOF và vẫn giữ khóa cho drain. Bảy lease với 1.150.976 byte vẫn được cách ly. |
| Giữ log | Bài mock ghi và đọc lại đủ 500 KiB log có độ nén thấp, gồm cả phần ghi sau khi chuyển sang nhánh lỗi. |
| Cấp phát | Một lần ghi console chỉ được tính vào phần chồng lấp nếu hai prefix trên đĩa, danh tính lease và cả hai khoản trừ khớp nhau. Bài mock ghi nhận đúng 16 KiB và từ chối số trừ sai hoặc bản ghi lỗi. |

Trước khi khởi động, chưa có prefix mới đã commit để tính chồng lấp. Toàn bộ lease console có cận 516 KiB. Kể cả giả định ghi nhận được hết khoản này, công thức hiện hành vẫn thiếu 116 KiB. Bài kiểm giữ cận console 500 KiB và dùng cùng công thức admission, owner cap, khoản giữ đúng mục đích và cách ly của m4901. Phần thiết kế cấp phát mới chưa bù đủ 632 KiB cho lượt thật.

Gói chạy mock dựa trên nguồn R2 bất biến và hạ tầng fixture hiện có. Việc chọn candidate qua manifest sản phẩm và bàn giao quyền chạy thật vẫn chưa qua kiểm. Mock chỉ đọc danh tính sáu đường dẫn khóa gốc và mô phỏng PID cũ đã vắng. Không cấp quyền runtime từ kết quả mock.

Bốn danh mục bảo vệ R1 và ENDURE qua đối chiếu SHA, mode và dung lượng. Candidate R2, ledger, escrow và pack Guardian qua kiểm chỉ đọc. Các thư mục fixture được dọn sau khi kiểm.

```sh
python3 -I -S -B planning/betasim25/guardian-launch-next/direct-runtime/test_direct_runtime.py
python3 -I -S -B planning/betasim25/guardian-launch-next/direct-runtime/archive_runtime.py mock \
  planning/betasim25/guardian-launch-next/direct-runtime/successor-runtime.zip \
  5ed47d79499dc66e4617545decf8cb6964d51c7af749efbac2e16637be72966d
```

Mã thoát 2 cho biết admission từ chối. [Biên nhận admission](admission-probe.json)
