# ARTIFACT-STORAGE06

Đã hoàn tất tối ưu artifact và đóng gói bản sửa Guardian trong trần hiện có. Admission thật đạt. Qualification runtime chưa đạt, chưa chạy Android–SITL.

## Kết quả có bằng chứng

| Hạng mục | Kết quả |
| --- | --- |
| Tiết kiệm artifact theo bộ tính dung lượng hiện hành | 65.536 byte |
| Candidate mới, gồm ZIP và hai bootstrap | 49.152 byte |
| Tổng artifact sau đóng gói, đã gồm dự phòng | 42.340.352 / 42.356.736 byte |
| Dự phòng giữ nguyên | 5.242.880 byte |
| Phần còn lại ngoài dự phòng | 16.384 byte |
| Kiểm bảo toàn lịch sử | 13.583 file, không thiếu, không đổi byte/mode |
| Mock lưu trữ APFS | 14 ca đạt, có fault/restart/rollback và từ chối sai lệch |
| Mock producer từ ZIP niêm phong | 9 ca đạt, dùng process/pipe/fsync thật; identity/inventory và quyền normal-drain của fixture là mock |
| Supervisor kiểm driver | 15 driver qua đúng nhánh inspect, chưa phải 15 lần vận hành |
| Admission host thật | PASS, sáu khóa, nguồn AC, đĩa đủ, không tăng trần |
| Lượt thực duy nhất | m5601 thất bại trước endpoint Guardian |
| Android–SITL ngắn | NOT_CHECKED vì prerequisite thất bại |

Candidate: `runtime/polygon-capsule.zip`.

SHA-256: `f5e5d77678c934a9773671d7a28a483b3ff30c8a9b4f10a70f2394070850b658`.

## Cách tiết kiệm

Kiểm kê trước cho thấy CAS đã dùng chung inode, không có thêm lợi ích từ dedup. Đã dùng codec nén APFS trong suốt và bộ tính `charged_bytes` sẵn có: hai object CAS single-link tiết kiệm 32 KiB, một nhóm android.py/CAS closed-alias tiết kiệm thêm 32 KiB. Tổng ba inode, bốn đường dẫn lịch sử được giữ nguyên nội dung, SHA, kích thước logic, mode và mtime. Inode và compression flag thay đổi là thay đổi lưu trữ đã khai báo; không gọi đó là giữ nguyên toàn bộ metadata filesystem.

Không nén hay sửa APK, manifest, receipt, log, ledger hoặc inode nén lịch sử đã pin allocation. Tất cả pathname cũ còn nguyên. Việc tính dung lượng dùng guard hiện hữu, bao gồm resource fork/xattr của file nén, không chỉ lấy `st_blocks`, không dùng tỷ lệ nén dự đoán hoặc bỏ byte khỏi inventory.

Nhóm alias có cận phát sinh tạm 28 KiB, nằm trong 32 KiB đã tiết kiệm trước, giữ nguyên dự phòng 5 MiB. Staging/rollback được đo trong cận staging 2 MiB có sẵn. Chỉ ghi nhận tiết kiệm sau khi kiểm SHA và commit; rollback link của công cụ được gỡ sau commit, không xóa đường dẫn bằng chứng gốc. Một kiểm validator dùng nhầm schema lịch sử đã khiến transaction rollback đúng inode gốc; hồ sơ transaction và giải trình được giữ lại.

## Lượt thực và nguyên nhân dừng

Mock, manifest/pins, closed contract và admission đều qua từ ZIP mới. Supervisor kiểm đủ 15 nhánh driver và nhận writer trên slot thật m5601. Guardian sau đó thoát với:

`POLYGON_GUARDIAN_EXACT_PARENT_AND_SIX_LOCKS`

Root báo lỗi ngoài: `PRODUCT_RUNTIME_GUARDIAN_DIED_BEFORE_ENDPOINT`.

Source cho thấy hai phía đang dùng hai cặp khóa lịch sử khác nhau: Root dùng m5401 và release-runtime-beta-sim-integrated02-r2; `runtime_zip.checked_inherited_fence()` vẫn yêu cầu m4901 và release-runtime-betasim25-repair02. Bộ khóa vẫn có sáu phần tử, nhưng danh tính không đồng nhất. Guard từ chối đúng; đây là lỗi hợp đồng phát/nhận, không còn là thiếu dung lượng artifact.

Root stderr 5.020 byte và Guardian stderr 1.720 byte đã được giữ đầy đủ, kiểm lại SHA/EOF theo receipt. Controller và child đều exit 1, không công bố nghiệm thu. Ledger mới ở FAILURE_DRAIN, chưa đóng bình thường. Hai lease mới giữ 274.432 byte; 14 lease cũ / 2.285.824 byte vẫn cách ly, hoàn quỹ 0 byte. Không có emulator hoặc AP được khởi động, không bay, không mở slot tiếp theo và không tự retry. Các PID của lượt đã kết thúc.

Bước xử lý tiếp cần thống nhất danh tính sáu khóa từ một hợp đồng có SHA cho cả Root và Guardian, kiểm bàn giao bằng hai tiến trình thật trước khi đóng gói lượt mới. Không bỏ kiểm parent, không chấp nhận một danh sách khóa tùy ý và không sửa candidate này tại chỗ.

## Bảo toàn và giới hạn

A7/A8/A9, R1/R2, C4, các pool cũ và ENDURE giữ nguyên nội dung. Ledger m5401 vẫn đúng SHA gốc. Không tăng trần artifact/metadata/Guardian; giữ 100/200/250 ms, giới hạn publication, frame/fsync, speedup và disk/power guard. Không build hoặc ký APK mới, không archive/reset journal, không xóa bằng chứng, chưa commit/push.

Đã dọn đúng 6 file nén staging do lượt này tạo nhưng không sử dụng và 10 file pyc do một lần import của lượt này phát sinh; có danh sách/checksum trong các file cleanup JSON. Không xóa cache lịch sử hay dữ liệu của người dùng. Fixture được tạo trong checkout và đã gỡ, không dùng bản sao dự án trong /tmp.

Đây là verify cùng tác giả, không phải review độc lập. Kết quả lưu trữ/đóng gói/admission đạt trong phạm vi đã kiểm; sản phẩm chưa được nghiệm thu beta ổn định.

## Hồ sơ

- `release-lock.json`, `qualification.json`: SHA, pins, guards và ngân sách candidate.
- `storage-result.json`, `alias-result.json`, `storage-plan.json`, `alias-plan.json`: phép đo và transaction lưu trữ.
- `mock-storage.json`, `mock-storage-recheck.json`, `sealed-mock.json`, `evidence/*`: mock và producer readback.
- `admission.stdout`, `supervisor-screen.stdout`: admission và kiểm 15 driver thật ở chế độ chỉ đọc.
- `completion.json`, `integrity.json`: tổng hợp và SHA của 23 file hồ sơ lỗi.
- `evidence/betarc01/m5601` và `evidence/betarc01/reports/artifact-storage06-*` tại repo root: bản gốc của lượt thực; không dọn hoặc chạy lại tại chỗ.
