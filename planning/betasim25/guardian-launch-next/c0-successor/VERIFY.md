# C0 kế nhiệm và quỹ Guardian

**C0 preactor đã niêm phong. Admission `REFUSED`.** Slot đầu là `m5001`. Bàn giao `m4901` đã kiểm dưới sáu khóa, dừng trước ghi registry. SITL `NOT_CHECKED`.

## Quyết định và phạm vi

C0 ràng buộc ZIP runtime, APK development kế thừa, bộ kiểm nguồn, guard plan, escrow tiền nhiệm và toàn bộ thứ tự 21 vai trò. Cấu hình Android giữ SDK, ADB, bộ đối số và SHA cấu hình gốc. Cấu hình kế nhiệm thay đường dẫn profile và tính lại SHA của AVD index cho đúng profile. C0 được ghi độc quyền, đồng bộ file và thư mục, rồi đọc lại theo SHA. C0 và ZIP chiếm 52 KiB, dùng hết phần còn lại của trần artifact 40 MiB khi đã giữ 5 MiB dự phòng.

Bộ chọn preactor xác nhận danh tính kế nhiệm và quan sát các namespace trống. Luồng vận hành còn cần nạp candidate ZIP qua cùng bộ chọn trong các tiến trình con, ràng buộc `Inventory` với C0 mới và ghi registry bằng đường admission đủ điều kiện. C0 hiện chưa cấp quyền runtime.

## Kiểm Guardian

| Khoản cùng owner | KiB |
| --- | ---: |
| Quỹ chung dùng được | 2.220 |
| Quỹ bảo vệ đóng thường và cleanup | 200 |
| Lease lỗi cách ly | 624 |
| Đã chi | 28 |
| Tổng trần Guardian | 3.072 |

Kiểm phân bổ nối ledger gốc với cửa sổ từng pha của nguồn. Cận hiện hành cần 2.852 KiB từ quỹ chung, thiếu 632 KiB. Mô hình tuần tự thuận lợi bỏ các vai trò sau lỗi và không cộng khoản chi thường của chính vai trò đang chạy. Ở `integrated`, 1.808 KiB của các vai trò trước cộng đỉnh 660 KiB sau khi tính khoản giữ cùng mục đích cần 2.468 KiB, vẫn thiếu 248 KiB. Chỉ giữ lease console 516 KiB cùng 1.808 KiB đã cấp cho các vai trò trước vẫn thiếu 104 KiB. Đây là kiểm cận ngân sách theo thiết kế, dựa trên cận của vai trò, không phải số đo log SITL hay kết quả cấp quyền.

Ca kiểm ledger xác nhận lease lỗi không trở lại quỹ chung. Cận console 500 KiB và đường ghi đuôi log lỗi giữ nguyên. Bằng chứng đọc lại đúng byte của ca 500 KiB khó nén thuộc lượt replay Guardian trước đó. Muốn thay bộ cấp phát cần chứng minh giảm cận lưu bền vững hoặc cận cấp phát đồng thời tại nguồn trong khi vẫn giữ cận log. Lượt này chưa chứng minh được khoản giảm cần thiết.

## Bằng chứng

Ba ca mock đạt cho ghi C0 một lần, sai slot/digest, slot đã có trên đĩa và cách ly quỹ lỗi. Mock supervisor kế thừa sáu khóa qua Python và Node. Phép kiểm thật giữ đồng thời sáu khóa gốc, xác nhận năm PID cũ vắng ở hai đầu phiên, đối chiếu ledger/escrow/pack, và xác nhận 25 đường dẫn kế nhiệm vẫn chưa tồn tại. R1, R2 compact và ENDURE khớp danh mục bảo vệ. Fixture tạm đã được dọn.

[C0](candidate-c0.json) · [Biên nhận niêm phong](seal-receipt.json) · [Biên nhận kiểm dưới sáu khóa](cold-receipt.json) · [Replay log Guardian](../pipeline-successor/console-replay.json)
