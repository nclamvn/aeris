# Một định danh ZIP và quyền ghi tuần tự

Dùng SHA ZIP làm định danh runtime ở supervisor, tiến trình Guardian và đầu vào driver. APK và mã gốc được tái sử dụng theo pin R2. Bộ nạp chỉ áp delta đã kiểm từ nguồn đóng băng. Không dựng lại APK, không sửa R1/R2 và ENDURE. Không cấp quyền cho bước kế nếu thiếu escrow đóng hợp lệ, còn PID writer cũ hoặc thay candidate, profile, slot hay registry.

Đo cả gói và wrapper trước khi có thể ghi registry một lần. Kiểm tiến trình con thật với sáu descriptor khóa, rồi thử đọc đóng và nhận quyền qua từng vai trò trong thư mục thử. Cửa chạy thật chỉ mở khi tất cả đường gọi, gồm các tiến trình con của driver, dùng được cùng hợp đồng. Giữ nguyên cap, freshness 250 ms, guard 100/200 ms, nguồn, đĩa và quy tắc không retry.

## Kết quả kiểm

Candidate ZIP SHA-256 `4f32ab8c97b57f2d8e8bc50a4e2bf103fa9ab8df7613c214066b1cd8cdd0e7a5`. Gói cấp phát 36 KiB và hai wrapper 16 KiB. Giữ trần artifact 40 MiB gồm 5 MiB dự phòng.

| Mục | Kết quả và phạm vi |
| --- | --- |
| Guardian | Sáu tiến trình con đọc cùng ZIP/SHA và cùng APK, mỗi tiến trình giữ sáu descriptor khóa gốc. Thiếu khóa hoặc registry bị chặn trước khi mở Android. |
| Driver | Cả sáu cấu hình nạp đúng byte gốc, kiểm SHA, profile và argv rồi biên dịch phần dẫn xuất trong candidate. Cả sáu từ chối đường dẫn thư mục đi cùng SHA ZIP và từ chối dispatch ngoài phiên writer. |
| Writer | Launcher trên host giữ sáu khóa và ghi registry thử. Audit được tiêu thụ trong cùng tiến trình. Marker bị sửa làm reader và gate thực thi từ chối. Admission đọc đạt 40 MiB artifact và 105.365.504/105.906.176 byte metadata. |
| Thứ tự cấp quyền | Đọc sáu checkpoint escrow dạng gốc bằng thư mục mock. Từ chối bỏ bước, sửa terminal và chạy lại bước đã đóng. Các biên nhận mock không cấp quyền. |
| Tiến trình đi kèm | Node preload của native/flight còn kiểm SHA manifest dạng thư mục, tái hiện `PRODUCT_LOADER_H9_R2_LOGICAL_MANIFEST_SHA` với SHA ZIP. Runtime quản lý backend/AP cũng từ chối cặp thư mục APK/SHA ZIP tại `CANDIDATE_DIGEST_SCHEMA`. Cả hai kiểm diễn ra trước khi mở tác vụ. |
| Bảo toàn | 13.492 mục khớp SHA, kích thước và quyền tệp. Năm ZIP nháp và các thư mục kiểm tạm đã được dọn. |

Nghiệm thu thật **chưa đạt**. Đường khởi chạy các tiến trình đi kèm còn chặn nghiệm thu toàn chuỗi. Chưa mở slot m5001, AVD hay Android–SITL. Các phép kiểm do cùng tác giả thực hiện.

[Biên nhận cả chuỗi](chain-rehearsal.json) · [Writer trên host](writer-rehearsal.json) · [Đối chiếu bảo toàn](preservation.json)
