# Nén chung 20 pack Guardian

**Đạt cận 1.560 KiB trên đúng bộ log khó nén đã dùng ở lượt trước. Admission vẫn từ chối.**

## Quyết định thiết kế

Codec lưu các phần đã chuẩn hóa của 20 pack trong cùng một luồng XZ để dùng chung từ điển nén. Mỗi pack giữ metadata khôi phục V2 riêng. Bộ đọc tái tạo từng pack, đối chiếu SHA-256 do bên đọc giữ và kiểm lại vai trò, slot cùng danh tính nguồn. Định dạng GCR1 riêng từng pack và các file lịch sử tiếp tục được đọc bằng codec đã có.

Mức cấp phát của file nén được đo sau khi ghi và đồng bộ xuống đĩa. Báo cáo tính thêm 4 KiB cho thư mục. Đầu vào là fixture từ replay trước, gồm 1.388.227 byte console khó nén trên 20 vai trò. Mock phục hồi toàn bộ pack theo đúng byte và từ chối bốn ca gói bị cắt, bị sửa, sai SHA kỳ vọng hoặc sai thứ tự vai trò.

| Mẫu | Dung lượng tính quỹ | Kết quả |
| --- | ---: | --- |
| Bộ log khó nén cũ, nén riêng từng pack | 1.648 KiB | Khớp baseline |
| Cùng bộ log, nén chung | 1.392 KiB | Giảm 256 KiB, dưới cận 168 KiB |
| Mẫu đối chứng có nhiều console riêng và ít dữ liệu chung | 1.672 KiB | Phục hồi đúng byte, vượt cận 112 KiB |

Các pack của mẫu đối chứng nằm trong cận theo vai trò cũ ở mức định dạng. Mẫu này kiểm codec bằng đầu vào tổng hợp, chưa đại diện cho một lượt Guardian thật. Kết quả chứng minh mức giảm trên bộ log được yêu cầu. Cận cho mọi đầu vào và giao dịch chuyển lưu trữ của runtime vẫn chưa được nghiệm thu, nên ledger ghi nhận 0 byte tiết kiệm.

## Bàn giao và kiểm bảo toàn

Sau mock, supervisor giữ đồng thời sáu khóa gốc khi kiểm C0 `m5001` và inventory trong tiến trình con. Ledger và escrow `m4901` khớp ở hai đầu. Năm PID cũ đều vắng. R1, R2 compact và ENDURE khớp danh mục bảo vệ. Các file fixture tạm đã được dọn. Registry chưa được ghi. SITL `NOT_CHECKED`.

[Biên nhận mock](cohort-mock.json) · [Biên nhận thật dưới sáu khóa](cohort-cold-receipt.json)
