# Bàn giao G110 recovery: code và mock

Quyết định của anh: **Bàn giao code/mock, chưa chạy Android.** Thay thế trạng thái chờ duyệt trong báo cáo trước. Trần artifact giữ nguyên 24 MiB; không có quyền nâng lên 25 MiB trong lần bàn giao này.

## Đã bàn giao

- Nguồn cô lập: `planning/betaandroid06/`. Gồm core phục hồi, boundary Android, adapter kiểm JVM, driver có giới hạn, wrapper, receiver đọc lại TAR và các bộ kiểm.
- Bộ nối runtime trong staging: `planning/betaandroid01/runtime/source/aeris_runtime/recovery06.py`, cùng các thay đổi domain context, role và kiểm kê đã ghi trong source gate. Chưa đóng vào candidate mới.
- Helper đã biên dịch: `planning/betaandroid06/recovery06.jar`, 14.493 byte; SHA256 `6dcad27c5e56d8a38dfb2b451984c1a0fb643795536954a4bf3874bcb7aa26eb`.
- 65 kiểm mock/replay/JVM đạt: `evidence/betaandroid06/tests04.json`. Có kiểm tranh chấp khóa giữa tiến trình host, gián đoạn ghi, TAR trước/sau, nguồn sai và các hạn thời gian. Không phải chứng cứ thực thi Android.
- Build lại helper khớp từng byte: `evidence/betaandroid06/helper-build02.json`.
- Báo cáo kỹ thuật và giới hạn: `delivery/COMPLETION-BETA-ANDROID06-RECOVERY.md`.

## Trạng thái thực tế giữ nguyên

Không tạo candidate hoặc slot m2505, không khởi động Android/SITL, không cài hoặc ký APK. Journal g110 vẫn OPEN theo bằng chứng nguội m2405; chưa thêm CLOSE, archive, reset hay khôi phục quyền.

Giữ HostHealth100ms, writer/UI200ms, freshness250ms, metadata100MiB, artifact24MiB, sàn đĩa10GiB và các guard khác. Source/candidate cũ, ENDURE và bản bàn giao trước được giữ nguyên. Kiểm bảo toàn trong phạm vi candidate giữ lại:49 manifest,9.647 tham chiếu khớp. Đây không phải kết luận toàn checkout sạch.

## Cách kiểm mock

Từ thư mục gốc AERIS, dùng Python3 và OpenJDK17 hiện có trên máy phát triển:

```sh
python3 -B planning/betaandroid06/test_recovery.py
python3 -B planning/betaandroid06/test_binding.py
python3 -B planning/betaandroid05/test_domain.py
python3 -B planning/betaandroid05/test_journal.py
python3 -B planning/betaandroid05/test_capture.py
```

Các ca kiểm tạo và thu hồi thư mục scratch nhỏ bên trong betaandroid06. Không cần emulator hoặc thiết bị. Không chạy `driver.py` ở bước bàn giao này. Chưa có gói chạy Android đã được admission cho nguồn phục hồi mới.

Khi tiếp tục sau này, cần quyết định rõ ngân sách artifact, đóng gói nguồn giữ lại, kiểm admission thực tế rồi mới thử một lượt phục hồi có khóa. Sau đó kiểm nguội và qualification đúng candidate; chỉ mở G1/SITL khi đủ bằng chứng. Không tự áp dụng quyết định tương lai từ tài liệu này.

Quyết định gốc được lưu ở `evidence/betaandroid06/handoff-decision01.json`. Các báo cáo và fingerprint trước được giữ như lịch sử; tài liệu này chốt disposition hiện tại.

## Bản lưu Git

Milestone được lưu trên repo private `nclamvn/aeris`, nhánh `integration/beta-sim`. `planning/betaandroid06/verification/` chứa bản sao đúng byte của các receipt kiểm được chọn và quyết định bàn giao, kèm manifest SHA256. Dữ liệu Android gốc, SDK/AVD, binary runtime và các candidate giữ lại vẫn nằm riêng trên host theo chính sách repo. Clone chỉ có source không thay thế gói bằng chứng riêng; các kiểm replay cần đúng dữ liệu gốc theo anchor. Không đưa các đường dẫn đang thiếu ngoài phạm vi milestone thành thay đổi xóa trong commit.
