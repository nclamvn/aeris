# Kiểm kê C0 m5001 và phân bổ Guardian

**Kiểm kê trước khởi chạy đạt với C0 m5001. Admission từ chối.** Tiến trình con xác minh ZIP và seal của C0, kế thừa sáu khóa rồi chạy bộ quét đĩa từ nguồn R2 đã khóa. Bộ quét dùng slot m5001 và bằng chứng AVD chưa tồn tại. Đường đọc gốc, phân loại file và cách tính block vật lý được áp dụng trong phép quét. Các file hỗ trợ mới được đưa vào danh mục nguồn tính phí metadata của phép kiểm.

Mock và kiểm thật đều quan sát 25 đường dẫn kế nhiệm trống, 0 file điều khiển của slot mới và 42.774.528 byte metadata tại thời điểm quét. Trần artifact đạt đúng 40 MiB khi cộng ZIP, C0 và dự phòng 5 MiB. Tiến trình con từ chối SHA C0 sai và từ chối chạy thiếu fence. Phần tích hợp hiện phục vụ kiểm kê trước khởi chạy. Các file hỗ trợ nằm ngoài seal C0 đã phát hành. Runtime có quyền ghi registry và luồng tạo actor vẫn chưa được nghiệm thu.

Trong phép kiểm thật, supervisor giữ đồng thời sáu khóa gốc xuyên suốt phép quét trong tiến trình con. Ledger, escrow và pack của m4901 khớp ở hai đầu. Năm PID tiền nhiệm đều vắng. R1, R2 compact và ENDURE khớp các danh mục bảo vệ. Fixture khóa đã được dọn.

## Phép tính Guardian

| Cận áp dụng ở bài tích hợp | Quỹ chung cần | Thiếu so với 2.220 KiB |
| --- | ---: | ---: |
| Mô hình tuần tự với cửa sổ hiện hành | 2.468 KiB | 248 KiB |
| Giả định console riêng dùng đúng 500 KiB, giữ các cửa sổ khác | 2.452 KiB | 232 KiB |
| Giả định chỉ cần 500 KiB console, bỏ hết các cửa sổ đồng thời khác | 2.308 KiB | 88 KiB |

Cận 1.808 KiB của các vai trò trước là khoản phải giảm khi giữ nguyên các cửa sổ hiện hành. Mức cần chứng minh là tối đa 1.560 KiB. Hai phép chiếu console chỉ kiểm độ nhạy của phương án. Chúng cấp 0 byte cho ledger. Cận lưu 500 KiB khó nén đã có replay đọc lại từng byte ở lượt trước. Lượt này chưa có bộ cấp phát Guardian thay thế đủ quỹ. Registry chưa được ghi. SITL `NOT_CHECKED`.

[Biên nhận mock](mock-receipt.json) · [Biên nhận thật dưới sáu khóa](cold-receipt.json) · [Replay log Guardian](../pipeline-successor/console-replay.json)
