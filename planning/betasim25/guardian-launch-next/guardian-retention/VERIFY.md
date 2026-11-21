# Nén lossless log Guardian đã đóng

**Đã có bộ nén và phục hồi kiểm qua mock. Admission từ chối.** C0 `m5001` tiếp tục dùng cận đã niêm phong. Quỹ Guardian chưa được ghi nhận khoản giảm.

## Quyết định thiết kế

Prototype lưu cấu trúc các frame gốc, từng member và bảng biến thiên của bản ghi audit theo loại. Trình phục hồi tái tạo chính xác pack V2, kiểm dung lượng và SHA. Điều này giữ các tham chiếu prefix, thứ tự bản ghi, metadata và dấu hiệu đóng. Bộ nén từ chối pack thiếu member, pack chưa đóng và pack có dấu lỗi. Log đang ghi và đuôi log lỗi tiếp tục đi qua writer và lease hiện hành.

Thay bộ lưu trong runtime cần giao dịch đóng có thể phục hồi sau gián đoạn. Ledger chỉ được ghi nhận dung lượng mới khi bản nén đã ghi bền vững và phép phục hồi so được với SHA gốc. Quỹ cũng phải đủ ở thời điểm cả hai biểu diễn còn tồn tại và trong các pha giữ log của vai trò đang chạy. Prototype không thay đổi đường admission hoặc ledger.

## Kiểm mock và phản ví dụ

| Mẫu 20 vai trò trước `integrated` | Pack gốc | Pack nén | Kết quả |
| --- | ---: | ---: | --- |
| Audit giả lập được chọn để từng pack nằm trong cận vai trò cũ | 1.648 KiB | 896 KiB | Khôi phục đúng byte của mọi pack |
| Audit giả lập 330 giây cho mỗi vai trò | 2.160 KiB | 1.120 KiB | Đo block trên đĩa và đối chiếu từng byte. Tổng pack đầu vào vượt cận cũ của cả nhóm vai trò. |
| Console khó nén, từng pack gốc nằm trong cận vai trò cũ | Trong cận | 1.648 KiB | Khôi phục đúng byte, vượt mục tiêu 1.560 KiB thêm 88 KiB |

Một ca console riêng giữ đủ 500 KiB dữ liệu khó nén. Bộ đọc từ chối ba ca hỏng và bộ nén từ chối pack có dấu lỗi. Các fixture được dọn sau kiểm. Các số dung lượng của mẫu trong cận thông thường dùng làm tròn block. Các số của mẫu 330 giây và cohort khó nén dùng block được cấp phát thực tế.

Phản ví dụ chỉ ra rằng phương án nén này chưa chứng minh được cận mới cho toàn bộ đầu vào cho phép. Ledger giữ khoản giảm ở 0 byte. Cận tuần tự được chứng minh bằng nguồn hiện hành vẫn thiếu 248 KiB.

## Bàn giao

Sau mock, lượt kiểm thật dùng C0 `m5001` và chạy inventory trong tiến trình con dưới sáu khóa gốc. Escrow và ledger `m4901` khớp ở hai đầu. Năm PID cũ đều vắng. R1, R2 compact và ENDURE khớp các danh mục bảo vệ. Registry chưa được ghi. SITL `NOT_CHECKED`.

[Biên nhận mock](retention-mock.json) · [Mẫu trong cận vai trò](within-caps-mock.json) · [Biên nhận kiểm dưới sáu khóa](cold-receipt.json)
