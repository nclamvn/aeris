# BETA-SIM25 · Kiểm nguồn ZIP và quỹ Guardian

**NOT READY.** Bộ kiểm nguồn toàn pipeline đã qua mock và kiểm nguội trên host. Bàn giao m4901 dừng trước khi ghi registry. Android–SITL `NOT_CHECKED`.

## Quyết định kiến trúc và phạm vi

Trình kiểm cô lập lấy danh mục nguồn hợp nhất từ ZIP và R2. Byte từ ZIP được ràng buộc với SHA của cả gói và từng member. Byte kế thừa đến từ danh mục candidate R2 đã niêm phong. Bộ kiểm áp lại các predicate artifact/metadata gốc, đối chiếu mã đang thực thi, quét lại các điểm ghi và so digest toàn hợp đồng với seal riêng. Luồng inventory cũ gọi bộ kiểm này trong phép kiểm nguội. Adapter và seal nằm ngoài gói 48 KiB ở lớp preflight. Chưa có candidate vận hành kế nhiệm với C0, registry và slot mới.

Phần Guardian giữ nguyên cận log, cận từng pha, quỹ theo mục đích và cách ly các lease lỗi. Cổng khởi chạy vẫn sử dụng công thức nguồn hiện hành. Phép tính theo vai trò và pha dùng để kiểm tra phương án thay thế trước khi sửa công thức.

## Kiểm chứng

| Phạm vi | Kết quả |
| --- | --- |
| Hợp đồng ghi toàn pipeline | Khớp 201 mục nguồn, 323 điểm gọi có khả năng ghi, 14 nhóm ngân sách và 16 nguồn phụ đã khóa. 7 mô-đun ZIP được xác minh trong phép kiểm nguội. |
| Kiểm từ chối | 5 kiểm tự động đạt, gồm SHA member bị sửa, hàm đang chạy bị tráo, seal bị sửa và kiểm công thức Guardian. Ba ca regression của trình chọn gói và một ca lossless của pack cũng đạt. |
| Log Guardian | Ba ca replay dùng pipe, ledger, pack và bộ đọc đối chứng. Ca 500 KiB khó nén đi qua tràn ngân sách bình thường và khôi phục đúng byte từ lease đã giữ. Ca `fsync` bất định giữ bằng chứng pending và từ chối kết luận capture hoàn chỉnh. Tiến trình SDK và ánh xạ slot dùng fixture. |
| m4901 | Giữ đồng thời sáu khóa gốc. Năm PID tiền nhiệm vắng ở hai đầu phiên. Ledger, escrow và pack khớp bản gốc. Bảy lease, tổng 1.150.976 byte, vẫn cách ly. |
| Admission | Đĩa đạt tại thời điểm kiểm. Luồng inventory đi qua kiểm nguồn ZIP và dừng tại `IPC10_PREVIEW_NO_EXISTING_SLOT` vì ngữ cảnh R2 vẫn trỏ vào slot đã dùng. Trình kiểm trả `REFUSED` trước khi có registry hoặc quyền chạy. |
| Bảo toàn | Bốn danh mục R1 và ENDURE khớp 12.799, 445, 220 và 28 mục theo byte, mode và SHA. Nguồn R2 khớp 200 mục và 23 đầu vào thuộc bản compact cuối. Snapshot nháp R2 có 22 mục khác bản compact đã niêm phong. Đối chiếu bảo toàn R2 dựa trên bản compact và candidate gốc. |

## Quỹ Guardian còn thiếu

Cận hiện hành cần 2.852 KiB quỹ chung từ 2.192 KiB ngân sách lưu của 21 vai trò, đỉnh 860 KiB và 200 KiB đã giữ cùng mục đích. Ledger còn 2.220 KiB. Thiếu **632 KiB**. Ngay cả khi giả định toàn bộ lease console 516 KiB có thể ghi nhận như khoản trùng, vẫn thiếu 116 KiB. Phép chiếu tuần tự thuận lợi nhất theo cận đang áp dụng, cho phép bỏ toàn bộ chi phí thường của chính vai trò đang ở đỉnh và các vai trò sau đó, vẫn thiếu 248 KiB ở `integrated`. Cả hai phép chiếu chỉ dùng để bác bỏ cách cộng trùng đơn giản. Chúng không cấp quỹ.

Biên nhận [mock](mock-receipt.json), [kiểm nguội](cold-receipt.json), [replay console](console-replay.json) và [bảo toàn](preservation.json). Fixture được dọn sau khi chạy.
