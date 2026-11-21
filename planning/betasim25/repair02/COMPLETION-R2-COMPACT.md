# R2 | Đóng gói, bàn giao và kết quả cài mới

R2 đã đóng gói candidate `99a987c3efafb146bdd3c241787602e4b4d305ead11ce1e6a21164b9f735656d` và qua admission theo đúng SHA. Lượt thực đã mở Guardian và emulator tại `m4901`, sau đó dừng trước khi xác nhận Android khởi động. Cả hai bài Android–SITL chưa chạy.

## Đóng gói và kiểm mock

Bản lưu chỉ giữ phần thay đổi của bảng pin so với bản R1 đã khóa SHA. Python và Node dựng lại cùng một manifest logic và đối chiếu SHA của tất cả bảng. Bộ kiểm quyền ghi dựng lại danh sách điểm ghi, chủ sở hữu và giới hạn rồi so SHA của cả hợp đồng. Sáu object nguồn mới dùng nén APFS. Phép đo tính cả fork và thuộc tính tệp của các object mới. Dung lượng thư mục tạm được đo sau mỗi lượt nén, với đỉnh 147.456 byte đã tính phí. Thư mục tạm đã được dọn.

Kho artifact tăng 335.872 byte lên 36.646.912 byte. Trần 40 MiB còn 5.296.128 byte, tức 5 MiB + 52 KiB. Manifest lưu 11.372 byte và dựng lại 179.167 byte. Candidate dùng lại APK development đã khóa SHA. Đã chạy 19 kiểm mock cho đóng gói, reader, quyền ghi, bàn giao, đường khởi động và các ca từ chối. Kiểm riêng loader Node trên candidate đã đóng gói cũng đạt.

Bàn giao đối chiếu 473 tệp gốc của hai lượt trước, giữ đủ bốn khóa và cách ly 282.624 byte từ các lease cũ. Registry được tính 20.480 byte. Quỹ campaign còn 978.944 byte trước baseline. Khi baseline đã được ghi và kiểm biên nhận, chỉ nghĩa vụ tương lai của đúng baseline được giảm. Admission của candidate xác nhận dự toán metadata 105.189.376 byte dưới trần 105.906.176 byte và dung lượng đĩa 45.450.887.168 byte trên mức cần 35.197.598.080 byte.

## Kết quả lượt thực

Registry bàn giao đã ghi ba pha và nối vào ledger `m4901`. Baseline được ghi, Guardian PID 77490 mở emulator PID 77999, và bộ giám sát nhận được socket sức khỏe. Khi khởi tạo `GuardianClient`, bộ đọc gọi `lstat` trên `guardian/launch.json` và nhận `FileNotFoundError`. Writer lưu bản ghi này dưới dạng member đã niêm phong trong `guardian/normal-evidence.pack`. Đã đọc lại đúng prefix được tham chiếu bởi ledger và xác minh SHA của member 1.249 byte. Kiểm mock khởi động dừng ở ranh giới nguồn điện hoặc tiến trình, nên đã bỏ sót đường đọc member khi Guardian chạy thật.

Bộ giám sát ghi exit 1 của lượt cài mới và giữ toàn bộ 3.831 byte stderr. Guardian ghi đóng ngoại lệ, SDK exit -6, AP chưa mở và 0 lệnh bay. Escrow giữ `m4901` ở trạng thái lỗi, 0 vai trò hoàn tất. Quỹ chẩn đoán đang dùng đúng trần 1.646.592 byte. Không có lần chạy lại. Android cold boot, bài SITL ngắn và bài 10 phút đều chưa có kết quả kiểm.

Đối chiếu SHA, kích thước và mode của các bộ file bảo vệ sau lượt chạy cho kết quả khớp, gồm 301 file ENDURE và các bộ file nguồn, ledger và bằng chứng R1.

- [Candidate và dung lượng thực tế](r2-compact-packaged.json)
- [Admission theo SHA candidate](r2-compact-selected-admission.json)
- [Kết quả đọc lại bằng chứng lượt thực](r2-compact-runtime-verification.json)
- [Đối chiếu R1 và ENDURE](r2-compact-preservation.json)
