# Dự toán chung cho bản GuardianClient kế tiếp

**Admission chưa đạt.** Phần cấp thêm 148 KiB đủ cho đúng một lượt 21 bước. Quỹ campaign, quỹ Guardian và dung lượng đóng gói vẫn thiếu trong trần hiện tại.

| Khoản | Dư có thể dùng hoặc trần | Cần theo dự toán | Chênh lệch |
| --- | ---: | ---: | ---: |
| Chẩn đoán cho một lượt mới | 148 KiB | 148 KiB | 0 |
| Campaign, tính registry theo cấu trúc R2 | 944 KiB | 976 KiB | −32 KiB |
| Quỹ chung Guardian, sau khi tính phần giữ đúng mục đích | 2.220 KiB | 2.860 KiB | −640 KiB |
| Artifact, sau dự phòng 5 MiB | 52 KiB | 116 KiB | −64 KiB |
| Artifact nếu áp dụng mức nén APFS đo trên file đã vá | 52 KiB | 84 KiB | −32 KiB |
| Tổng metadata theo các đầu vào hiện có | 101 MiB | 100,48 MiB | +528 KiB |
| Đĩa, theo ngân sách toàn lượt của R2 lúc đo | 40,19 GiB | 32,78 GiB | +7,41 GiB |

148 KiB đã được ghi nhận trong dự toán, gồm 16 KiB điều phối, 128 KiB raw và 4 KiB cho bản ghi kết thúc. Trần dự toán cho lượt kế tiếp là 1.756 KiB, gồm 1.608 KiB đã dùng. Phần cấp mới còn nguyên, chưa gắn với candidate hay slot. Các bộ ghi R1/R2 vẫn áp dụng chính sách gốc. Tổng metadata đã gồm byte chẩn đoán cũ trong kiểm kê và cộng đúng một lần phần cấp mới.

Ledger và đầu escrow gốc `m4901` khớp SHA và ghi 0 bước hoàn tất. Quỹ campaign đã thiếu 12 KiB ngay cả khi chưa tính registry. Phần registry 20 KiB dùng cận của R2 làm tham chiếu và cần đo lại khi có bản bàn giao kế tiếp. Các khoản giữ riêng của Guardian chỉ trừ vào nghĩa vụ cùng mục đích. Các lease bị cách ly, hồ sơ lỗi và chi phí ghi đã phát sinh tiếp tục được tính theo mô hình nguồn.

Dự toán gói dùng cấu trúc manifest nén gọn của R2 và kiểm khả năng dùng lại 202 object bất biến, gồm 199 file nguồn và 3 object Android. Phép thử APFS sao chép duy nhất `host_health.py`, kiểm nguyên byte sau nén và tính cả phần cấp phát của fork và thuộc tính nén. File đã vá được tính 32 KiB khi nén, so với 64 KiB theo quy tắc cấp phát thường. Danh sách nén của bộ đóng gói R2 chưa chứa file này. Hai con số trong bảng chỉ tính nguồn đã có, chưa tính các đầu vào bàn giao và điều khiển cần bổ sung để niêm phong candidate mới.

Dư địa tổng metadata và đĩa là số liệu theo nguồn R2 ở thời điểm kiểm. Các số đó không bù được các thiếu hụt theo chủ sở hữu hoặc trong trần artifact. Cổng gốc vẫn từ chối `m4901` vì slot đã tồn tại. Để xét admission cho slot mới, cần cùng lúc chứng minh bàn giao quyền ghi, đủ quỹ theo từng chủ sở hữu và một bản đóng gói thực tế vừa 52 KiB sau dự phòng. Việc đo này không tạo quyền chạy.

Đối chiếu R1, R2 và ENDURE đạt trong phạm vi danh mục bảo vệ, candidate đã niêm phong, ledger và escrow gốc. Đã chạy lại hai ca mock khởi động và tám ca replay GuardianClient. Không còn thư mục thử nén. Candidate mới và Android–SITL vẫn ở trạng thái `NOT_CHECKED`.

```sh
python3 -I -S -B planning/betasim25/guardian-launch-next/forecast-budget.py
```

Biên nhận [forecast-budget.json](forecast-budget.json) giữ số byte gốc, hash nguồn và các lý do từ chối. Chương trình xuất dự toán ra stdout, với `admission: REFUSED` trong JSON.
