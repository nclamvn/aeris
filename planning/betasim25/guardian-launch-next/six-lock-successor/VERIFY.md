# Bàn giao m4901 và dung lượng candidate kế tiếp

Admission từ chối. Đã kiểm một supervisor với sáu khóa xuyên qua tiến trình Python và Node. Gói preflight chiếm 16 KiB trên đĩa. Nguồn phải giải ra để nạp vẫn vượt trần 52 KiB theo cấu trúc hiện tại. Guardian vẫn thiếu 632 KiB.

| Hạng mục | Kết quả |
| --- | --- |
| Sáu khóa | Một supervisor cấp sáu FD khóa và một FD liveness. Hai tiến trình dùng cùng các mô tả tệp đang khóa. Khóa bận ở từng vị trí hoặc inode đổi đều bị từ chối. |
| Mất supervisor | Sau EOF, Python và Node từ chối ingress mới. Kiểm danh tính FD và khóa cho drain vẫn đạt. |
| Quỹ Guardian | Cần 2.852 KiB từ quỹ chung sau tín dụng đúng mục đích, có 2.220 KiB. Thiếu 632 KiB. |
| Gói preflight | 12.939 byte nén, cấp phát 16 KiB. Kiểm SHA của gói, từng member và nguồn R2 trước khi dựng lại. |
| Bố cục runtime | Sáu object mới cần 88 KiB theo phép đo nén APFS thuận lợi nhất trong thử nghiệm, chưa tính manifest hoặc namespace. |

Bài mock đọc ledger, escrow, registry và bản ghi Guardian của m4901 để khóa dữ liệu đầu vào. Sáu đường dẫn khóa gốc chỉ được đối chiếu danh tính. Bài chạy dùng khóa fixture và mô phỏng PID đã vắng. Bảy lease với tổng 1.150.976 byte vẫn được cách ly. Không có bằng chứng bàn giao runtime ở bước này.

Cận 632 KiB dựa trên hồ sơ 21 bước và đỉnh 860 KiB. Chỉ riêng tổng phân bổ theo bước 2.192 KiB và lease console 516 KiB, sau khi trừ 200 KiB giữ đúng mục đích, đã cao hơn quỹ chung 288 KiB trong công thức hiện hành. Vì vậy phép kiểm không ghi nhận giảm 632 KiB bằng cách bỏ các khoản phụ của đỉnh, bỏ lease giữ console, hoặc tính lại lease lỗi thành số dư. Cận capture 500 KiB giữ nguyên.

Gói nén dùng để chạy preflight trên nền R2 đã khóa SHA. Trình nạp runtime hiện tại yêu cầu các tệp nguồn riêng ở đường dẫn candidate, cùng manifest và các biên nhận gốc. Chưa có kiểm chứng cho đường nạp runtime trực tiếp từ gói, và chưa có candidate được niêm phong để chạy. Preview R2 chạy chỉ đọc và từ chối tái sử dụng slot đã tồn tại. Android–SITL ở trạng thái `NOT_CHECKED`.

Ba ca kiểm mới và bảy ca regression đạt. Phép chạy Python và Node thực hiện riêng trên khóa fixture, gồm kiểm giữ đủ sáu khóa và kiểm EOF. Bốn danh mục bảo vệ khớp 12.799, 445, 220 và 28 mục. Candidate R2, ledger, escrow, pack Guardian và sáu đường dẫn khóa gốc đều qua đối chiếu chỉ đọc. Các thư mục tạm của khóa và nén đã được dọn.

Chạy lại preflight với SHA của biên nhận. Mã thoát 2 là từ chối admission.

```sh
python3 -I -S -B planning/betasim25/guardian-launch-next/six-lock-successor/rehearse.py \
  planning/betasim25/guardian-launch-next/six-lock-successor/successor-preflight.zip \
  --sha256 007a29d189493a8f674b2aafb33279d9a4b020195d72fb89267f063f5671b5d9
```

[Biên nhận byte, ngân sách và kết quả khóa](admission-probe.json)
