# Nghiệm thu giao dịch khởi chạy trong namespace thử

Chạy lại từ checkout AERIS bằng lệnh dưới đây. Mỗi kịch bản dùng một cây thư mục mới trên cùng APFS, sáu khóa thật riêng, một tiến trình producer riêng và một lần đọc nguội sau khi producer thoát. Chương trình thu dọn toàn bộ cây thử sau mỗi ca.

```sh
python3 -I -S -B planning/beta-clean-01/launch-transaction/test_transaction.py
```

## Hành vi kiểm

| Yêu cầu | Điểm kiểm |
| --- | --- |
| Nhận quyền đúng nguồn và một lần | ZIP A8 đúng SHA. Bộ đọc quyền kiểm SHA, vai trò, slot và hồ sơ host thử. Writer xuất ba pha registry, tiêu thụ audit đã đọc từ nguồn ghim, kiểm biên nhận tại chỗ và từ chối tiêu thụ lần hai. |
| Chấp nhận thay đổi được khai báo | Tạo registry, hai biên nhận audit, profile, slot hiện tại và escrow theo thứ tự. Kiểm lại danh sách mục nhập và định danh thư mục. Ledger được ghi, đọc lại và kích hoạt sau khi baseline đã bền vững. |
| Từ chối thay đổi ngoài phạm vi | SHA sai bị chặn trước khi tạo registry. Thêm thư mục lạ, alias ở slot sau, thay thư mục cha, alias ở đường cha và thay slot đã tạo đều bị chặn trước cam kết ledger. |
| Chứng minh hồi quy A8 | Trích nguyên vòng so sánh từ ZIP A8. Tạo đúng slot làm nlink thư mục cha tăng một trong khi dev/inode/mode giữ nguyên và slot sau vẫn vắng mặt. Vòng cũ từ chối ở `POLYGON_FRESH_NAMESPACE_DRIFT`. |
| Xác nhận đúng bước kế | Reader từ chối khi chưa đóng escrow, còn PID producer, sai nguồn/candidate, nhảy vai trò, ledger hoặc terminal bị sửa, hoặc còn phiên bản ledger pending. Ca hợp lệ đóng ledger và escrow bằng bộ ghi được chọn; reader lạnh xác nhận đúng `sdk-first` sau khi producer thoát. |

Phép thử dùng các hàm của ZIP A8 cho xác thực quyền, phiên audit, writer, ghi và đóng ledger/escrow, và đọc chuỗi. Adapter thử định tuyến phần ghi vào namespace riêng, cấp hồ sơ host thử, quan sát dung lượng của cây thử và dữ liệu xác nhận kết thúc từ tiến trình Python thoát 0. Phần kiểm toàn kho của production, admission trên host, driver thiết bị và việc cấp permit cho `sdk-first` nằm ngoài kết quả này. Guard namespace đề xuất chỉ nằm trong bộ thử. Phép kiểm do cùng tác giả thực hiện.

[Biên nhận từng ca](verification.json) · [Đối chiếu bằng chứng bảo vệ](preservation-result.json)

## Kết quả

13/13 kịch bản đạt kết quả mong đợi. Ca hợp lệ xác nhận đúng bước kế và 12 ca đối chứng xác nhận lý do từ chối hoặc tái hiện lỗi A8. Hai lần kiểm của owner đi qua trước khi ledger kích hoạt. Bộ đọc nguội so SHA ledger và terminal với bản ghi escrow đã cam kết. Đã dọn tất cả cây thử.

Đối chiếu đủ 13.492 mục lịch sử trong các manifest đã ghim và 33 tệp A7. Bảy tham chiếu SHA của lượt A8 khớp hồ sơ gốc và 29 tệp quan sát trong phạm vi A8 khớp trước/sau lượt kiểm cuối. Slot thật `m5101` vẫn chỉ có khóa ledger của lượt lỗi. Năm slot kế chưa được tạo. Git báo 141 đường dẫn thiếu từ trước và số này giữ nguyên qua phép thử.
