# Kiểm bộ log đối chứng Guardian

**Giảm 16 KiB, còn vượt cận 96 KiB trên đúng mẫu đối chứng. Admission từ chối.**

## Định dạng và kiểm mock

Codec lưu console dưới dạng byte gốc, dùng một luồng XZ chung cho metadata của 20 pack. Bộ đọc tái tạo từng pack V2 rồi kiểm SHA-256, vai trò, slot và danh tính nguồn theo biên nhận đầu vào. Bản mock đồng bộ file và thư mục trước khi đọc lại. Cả 20 pack được khôi phục đúng từng byte. Năm ca sửa console, sửa metadata, cắt file, nối dữ liệu thừa và sai SHA kỳ vọng đều bị từ chối.

| Khoản đo trên cùng một mẫu | KiB |
| --- | ---: |
| Định dạng nén chung trước | 1.672 |
| Định dạng mới, gồm 4 KiB tính cho thư mục | 1.656 |
| Console gốc của 20 pack | 1.648 |
| Cận Guardian | 1.560 |

## Cận lossless tại lớp pack

Giữ nguyên độ dài console của từng vai trò và mọi member khác. Thay từng byte console độc lập vẫn tạo một pack V2 hợp lệ ở lớp codec. Kiểm dùng cận raw fallback của V2, gồm header, footer SHA, làm tròn block và 4 KiB cho thư mục, để xác nhận mọi giá trị console cùng độ dài đều vừa cận vai trò cũ.

Họ đầu vào này có 256 lũy thừa 1.687.552 khả năng. Một codec khôi phục đúng byte phải phân biệt mọi khả năng. Nếu trình đọc còn biết trước 20 SHA-256 của pack gốc, 640 byte đó cũng được tính là thông tin có sẵn. Vẫn có đầu vào cần ít nhất 1.686.912 byte lưu trữ, hơn cận Guardian 89.472 byte trước phí metadata và thư mục. Cận này áp dụng cho họ đầu vào codec được kiểm, với console là byte tùy ý và không có nguồn nội dung bên ngoài kho Guardian.

Prototype chưa có cận 1.560 KiB để cấp quỹ runtime. Ledger ghi nhận 0 byte tiết kiệm.

## Kiểm bàn giao

Sau mock, supervisor giữ đồng thời sáu khóa gốc khi kiểm inventory của C0 `m5001`. Ledger và escrow `m4901` khớp ở hai đầu phiên, năm PID tiền nhiệm đều vắng. R1, R2 compact và ENDURE khớp danh mục bảo vệ. Registry chưa được ghi. SITL `NOT_CHECKED`.

[Biên nhận mock và cận từng vai trò](console-mock.json) · [Biên nhận kiểm dưới sáu khóa](console-cold-receipt.json)
