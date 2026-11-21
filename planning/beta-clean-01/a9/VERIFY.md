# A9 · Kết quả ghép guard và admission

**Guard và launcher đạt trong phạm vi thử. Admission host REFUSED.**

A9 SHA-256 `252a18fa2ce461d94cdc32d3b059bccd29b2710deea74b8a4886e5295c53efad`. ZIP chứa delta trên đúng A8 và kiểm SHA hợp nhất của toàn bộ nguồn được chọn. ZIP chiếm 12 KiB vật lý và hai wrapper chiếm 20 KiB. Tổng 32 KiB nằm trong giới hạn riêng 52 KiB của mỗi capsule.

- **13/13 kịch bản qua launcher A9**. Launcher nạp đúng ZIP và mã guard niêm phong. Giao dịch thử dùng đường dẫn và actor fixture tại biên host, ghi registry, audit, ledger và escrow thật trong cây thử. Sau khi producer thoát, bộ đọc xác nhận đúng `sdk-first` và giữ bước kế chưa được cấp quyền. Đối chứng A8 tái hiện lỗi nlink. Các ca sai quyền, sai namespace hoặc hồ sơ chưa đóng toàn vẹn đều bị từ chối.
- **6/6 điểm vào driver chỉ đọc** chạy parser và inventory được chọn. Mỗi điểm vào kiểm ZIP riêng với thư mục artifact R2, kiểm từ chối nhầm đường dẫn và thiếu writer. Phép kiểm này không mở actor.
- **Admission thật** chạy launcher ở chế độ chỉ đọc, giữ sáu khóa, tính cả A7/A8 và 5 MiB dự phòng. Artifact dự toán 42.029.056 byte, vượt trần 41.996.288 byte đúng 32.768 byte. Lượt A9 cần 151.552 byte chẩn đoán riêng. Quyền một lượt của A8 đã dùng. Metadata, dung lượng và nguồn đạt.
- **Bảo toàn** đối chiếu 13.492 mục lịch sử, 33 tệp A7 và 29 tệp trong phạm vi A8, gồm đối chiếu 7 tham chiếu SHA của hồ sơ lượt lỗi A8. Sáu slot A9, profile, registry và escrow thật vẫn vắng. Đã dọn cây thử và gói nháp.

Đã giữ trần và dự phòng, các hạn 100/200/250 ms, pacing, sàn đĩa và quy tắc cấm retry. Android–SITL chưa chạy. Phép kiểm do cùng tác giả thực hiện.

[ZIP A9](polygon-capsule.zip) · [13 ca qua launcher](launcher-regression.json) · [Sáu driver](driver-entry.json) · [Admission host](host-admission.json) · [Đối chiếu bảo toàn](preservation.json)

## Lượt A9 được cấp ngân sách

A9 được niêm phong lại theo quyền cấp mới, SHA-256 `8b466a64e6a32f6eda692240b2c4e9fb9027efda5d15bc7e2e7de5e50421e1b8`. Gói vẫn chiếm 32 KiB vật lý, thay đúng gói xem trước A9 chưa thực thi. Biên nhận xem trước và các hồ sơ A7/A8 được giữ. Admission đạt dưới sáu khóa ở 42.029.056/42.029.056 byte artifact, gồm dự phòng 5.242.880 byte. Metadata dự toán 105.492.480/105.906.176 byte. Quyền chẩn đoán 151.552 byte áp dụng một lượt. Giao dịch fixture chạy lại trên SHA này đạt; supervisor thật xác minh sáu điểm vào chỉ đọc cùng SHA.

Supervisor mở đúng `m5201`, ghi registry COMMITTED, tiêu thụ audit và tạo hai tệp cấu hình AVD. `fresh-install` dừng ở `PUBLICATION_TOTAL_DEADLINE` trong `metadata_campaign.Escrow.claim`, sau các lần kiểm dữ liệu đọc lại và trước khi tạo escrow. Lỗi xảy ra tại cổng công bố 2 giây hiện hành. Bản ghi chưa có số đo từng chặng để xác định đoạn chiếm phần lớn thời gian. Slot chỉ có khóa metadata ledger. Android, SITL và năm vai trò kế chưa khởi động. Bộ đọc nguội từ chối `sdk-first` vì số bước đóng bằng 0.

Mã thoát root là 1. Cả producer và supervisor đã thoát, SHA của stdout/stderr khớp biên nhận kết thúc. Lượt chẩn đoán đã dùng, giữ 16 KiB vật lý và không chạy lại. Đã đối chiếu lại 13.492 mục lịch sử, 33 tệp A7, 29 tệp A8 và SHA supervisor A8.

[Admission được cấp quyền](host-admission-authorized.json) · [Giao dịch fixture sau cấp quyền](activated-transaction.json) · [Biên nhận supervisor](supervisor-screen-authorized.json) · [Lượt thật](attempt-authorized.json)
