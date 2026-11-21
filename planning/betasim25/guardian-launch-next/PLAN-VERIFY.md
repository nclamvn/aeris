# GuardianClient: bản nguồn kế tiếp và quỹ chẩn đoán

**SOURCE_ONLY · MOCK PASS · ANDROID–SITL NOT_CHECKED.** Bản nguồn kế tiếp dùng R2 làm nền đã niêm phong và thay duy nhất `aeris_runtime/host_health.py`. [Định danh nguồn](source-revision.json) ghi SHA-256 của R2, bản vá, file trước và sau khi vá, cùng release plan đang dùng. Chưa tạo candidate chạy được, chưa cấp quyền mở slot.

`GuardianClient` ở slot dùng gói đọc tham chiếu `launch.json` đã commit trong ledger của đúng case. Nó xác minh member đã niêm phong và prefix gốc trong `normal-evidence.pack`, rồi mới đi qua các kiểm nguồn, PID, thời điểm khởi động, ngân sách và socket hiện có. Slot cũ vẫn đọc tệp riêng theo release plan của nó.

Hai ca mock gọi `WorkbenchRuntime.bootstrap()` với đúng module kế tiếp. Ca hợp lệ đi qua khởi tạo Guardian, đọc member niêm phong và tới RPC đầu tiên được mô phỏng. Ca làm hỏng prefix bị chặn trước truy vấn PID, RPC và sự kiện `GUARDIAN_READY`. Tiến trình, IPC và admission dùng mock. Tám ca bổ sung qua constructor thật, gồm replay pack gốc `m4901`: member 1.249 byte từ prefix 7.231 byte, SHA-256 `3003e8aa5eeb75e8f9a5248da5767e4ec2e5310d459a6f20c820008267d1b500`.

```sh
python3 -I -S -B planning/betasim25/guardian-launch-next/test_startup.py
python3 -I -S -B planning/betasim25/repair02/postflight-guardian-launch/test_guardian_launch_member.py
```

Đối chiếu theo SHA-256, kích thước và mode: bốn danh mục bảo vệ khớp lần lượt 12.799, 445, 220 và 28 mục, gồm 301 mục ENDURE trong danh mục gốc. Candidate R2 xác minh 200 file nguồn và 486 pin nguồn sản phẩm. 200 file trong bản nguồn staging R2 cũng khớp. Ledger và pack `m4901` khớp SHA gốc. 117 tệp chẩn đoán lịch sử qua kiểm giữ nguyên tại chỗ. Thư mục mock tạm đã được dọn.

### Phương án ngân sách cho một lượt tiếp theo

Quỹ chẩn đoán hiện dùng **1.646.592 / 1.646.592 byte (1.608 / 1.608 KiB)** và đã dùng hết ba lượt theo chính sách hiện hành. Số đo là byte cấp phát vật lý từ `lifecycle.physical()`. Cận ghi lấy từ `factored_control.bounds()` cho đủ 21 vai trò. Dưới trần đang áp dụng, chỉ tiếp tục kiểm nguồn bằng mock/replay, không mở slot mới.

| Khoản cho một lượt đầy đủ | Cận vật lý |
| --- | ---: |
| Bản ghi điều phối | 16 KiB |
| Vùng lưu raw | 128 KiB |
| Bản ghi kết thúc độc lập | 4 KiB |
| Tổng cấp thêm tối thiểu | **148 KiB** |
| Tổng trần nếu sau này cấp đúng một lượt | **1.756 KiB (1.798.144 byte)** |

Nếu sau này cấp thêm đúng một lượt, gắn riêng quỹ với candidate, profile và slot mới trước khi mở bất kỳ tiến trình nào. Tính cả byte cũ và phần mới vào trần metadata 101 MiB và ngân sách đĩa. Giữ nguyên raw, bộ đếm và lượt lỗi. Không tái sử dụng slot, hoàn quỹ hay tự chạy lại. Phương án này chưa sửa chính sách hoặc cấp quyền chạy.

Quỹ chẩn đoán chỉ là một điều kiện. Chiếu `startup_budget.assess()` trên ledger lỗi R2 cho thấy quỹ campaign còn 966.656 byte so với 978.944 byte cần dùng, thiếu **12 KiB** trước chi phí registry kế tiếp. Quỹ chung Guardian còn 2.273.280 byte so với 2.928.640 byte cần dùng sau khi tính phần đã giữ đúng mục đích, thiếu **640 KiB**. Phần đang cách ly của các lượt lỗi không được tính là số dư. Artifact đã cấp phát 36.646.912 byte, chỉ còn **52 KiB** dưới trần 40 MiB sau khi giữ dự phòng 5 MiB. Chưa đo kích thước một gói kế tiếp và chưa cấp chỗ cho gói đó.

Trước khi đề xuất mở lại, cần chứng minh trong cùng một dự toán: bàn giao quyền ghi từ lượt lỗi có kiểm chứng, chi phí registry và Guardian cho toàn vòng đời, kích thước vật lý gói mới, tổng metadata và sàn đĩa. Nếu thiếu ở bất kỳ quỹ nào thì dừng trước khi tạo slot. Khi các điều kiện này đạt và lượt chạy được cấp quyền, kiểm Android–SITL ngắn trước, rồi mới xét bài 10 phút. Hạn 100/200 ms, freshness 250 ms và các guard khác giữ nguyên.
