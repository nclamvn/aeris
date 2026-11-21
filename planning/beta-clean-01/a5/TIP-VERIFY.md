# Định danh profile AVD và campaign của candidate ZIP

## Phạm vi và thiết kế

Candidate A5 dẫn xuất từ A4 đã niêm phong. Profile được xác nhận từ cả role plan, cấu hình và index trong ZIP, SHA của spec trên đĩa và bằng chứng file AVD gốc. Trình đọc profile trước Guardian và kiểm profile của fresh transport dùng cùng nguồn. Android SDK, APK, cấu hình phần cứng, cổng 5582 và mọi giá trị guard tiếp tục theo pin cũ. Campaign lưu đường dẫn và SHA của ZIP vào hồ sơ attempt. Thư mục APK kế thừa chỉ cung cấp byte ứng dụng và phụ thuộc. Đường chạy candidate dạng thư mục ở R2 vẫn thuộc package R2.

Artifact tính đủ gói, hai bộ đọc/launcher đã chọn và dự phòng 5 MiB. Các hạn 100/200/250 ms, metadata 101 MiB, chẩn đoán 148 KiB, khóa và mức sàn đĩa giữ nguyên. Phạm vi khởi chạy là sáu bước từ fresh-install đến polygon. Registry thật chỉ được ghi khi có thể tiếp tục qua các đường chạy thực của candidate đang chọn.

## Kiểm chứng

Candidate SHA-256 `7066bd9cd4a1c4b572089dca6a89925e1014afbccf79c44bb824df929a2a6937`.

- Bộ đọc spec và index đã đọc ZIP thật, đọc lại đúng config/index fixture trên hệ thống file, dùng SDK gốc. Kiểm SHA của ADB, emulator, system image, properties và userdata seed khớp pin. Thay argv, đổi index hoặc thêm userdata vào hồ sơ mới đều bị từ chối.
- Campaign đã ghi và đọc lại attempt trong thư mục thử. Hồ sơ gắn đúng ZIP/SHA. SHA sai, ZIP ở đường dẫn khác, đường dẫn APK đi với SHA ZIP và attempt trùng đều bị từ chối.
- Handoff được chạy lại qua launcher A5 trên host thật với sáu khóa. Dùng registry fixture ghi và đọc thật trong cùng PID, audit chuyển CONSUMED và bốn hồ sơ control khớp Inventory. Sửa marker làm reader và gate thực thi từ chối. Admission đọc đủ 42,64 GiB so với 21,53 GiB cần, nguồn AC, 40 MiB artifact gồm 5 MiB dự phòng và 105.365.504/105.906.176 byte metadata.
- Lối vào tiến trình Guardian hiện dùng loader thư mục của R2. Phép thử CLI `--help` dừng ngay tại `CANDIDATE_DIGEST_SCHEMA`, trước khi parse lệnh hoặc mở Android. Kiểm đối số gốc của cả sáu bước cũng từ chối ZIP với `DRIVER_LOADER_EXACT_CANDIDATE_ARGV_SCOPE`.
- Thiếu cổng chuyển quyền từ launcher ZIP sang tiến trình con và từ bước đã đóng sang writer của bước kế tiếp. Sau khi xử lý hai bộ đọc, lỗi còn lại nằm ở hợp đồng khởi chạy và cấp quyền cho chuỗi. Các guard từ chối đúng. Chưa tạo registry thật hay dùng slot m5001. Chưa chạy Android–SITL.

Kiểm R1/R2 và ENDURE đọc lại 13.492 mục theo SHA, mode và kích thước. Ba ZIP nháp và thư mục fixture đã được dọn. Các biên nhận mang phạm vi tự kiểm.

[Kiểm profile, campaign và sáu đường khởi chạy](ingress.json) · [Writer fixture trên host](writer-rehearsal.json) · [Bảo toàn](preservation.json)
