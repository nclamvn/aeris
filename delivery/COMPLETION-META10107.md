# META10107: metadata 101 MiB và qualification thực

09/11/2026. **NOT READY. Admission đạt; lượt Guardian đầu tiên lỗi trước khi khởi động Android emulator. Chưa chạy SDK qualification, native G1, SITL ngắn hoặc 10 phút.**

## Phần đã triển khai và kiểm

- Tăng riêng metadata của bản cô lập từ 104.857.600 lên 105.906.176 byte. Resource policy cộng đúng 1 MiB vào các tổng dự toán liên quan; không giảm sàn hay dự phòng đĩa.
- Giữ 14 owner, CLOSURE và subcap, artifact 40 MiB cộng dự phòng phiên bản 6 MiB, export 192 MiB, HostHealth 100 ms, writer 200 ms, freshness 250 ms, speedup 1, cap 500 ms, đầy đủ frame và fsync trước sensor.
- Source kế tiếp tại `planning/betasimrc02/g3meta101/`, 182 file runtime, 325 pin, 244 read input. Không sửa DRAIN06, candidate cũ, slot cũ hoặc ENDURE.
- 52 kiểm mock kết hợp đạt. QA độc lập có 10 kiểm riêng (8 caller/giao thức và 2 kiểm thay đổi cap), rồi 4 kiểm storage/fault; 27 kiểm core/caller chạy lại trong báo cáo QA không tính thành kiểm mới. Đây là bằng chứng scoped mock, không phải bootstrap thực hoàn chỉnh.
- Giữ nguyên APK development SHA256 `6ead6b3d0173d94a35c77d60748225bf10fb337fc1ed60eee389f1e3c7b8d20f`. Không build hoặc ký APK mới.

Để giữ quỹ diagnostic cũ 1 MiB, kết quả checker và byte stdout/stderr gốc được lưu trong bundle gzip có kiểm giải mã, độ dài và SHA. Admin journal ghi từng khối nhận được, có framing và fsync, không chờ đến cuối mới lưu. Raw capture vẫn giới hạn tổng 128 KiB. Dự toán tính tối đa một lượt lỗi rồi dừng chuỗi, không cộng tình huống lỗi cho tất cả các lượt không thể cùng xảy ra.

Seal QA01 trước cải tiến storage được giữ nguyên và được thay thế về phạm vi bằng QA02. Không dùng seal cũ để đóng gói source đã thay đổi.

## Admission và candidate

| Cổng trước chạy | Kết quả |
|---|---|
| Metadata cả chiến dịch, gồm quỹ diagnostic còn lại | 105.205.760 / 105.906.176 byte: đạt |
| Điện | AC, pin 100% |
| Đĩa và artifact, có dự phòng gốc | Đạt |
| Prefix 7 vai trò đến hai lượt ngắn | Đạt sau tính cả QA và publication |
| Thẩm quyền thực thi | Capsule riêng cho `fresh-install`; một lần, không retry |

Candidate mới: `e5f114f0379935dd4828e94425cd60bf2a4fd8749f6778d67015730272f2b2b2`, label `betasim-g3-meta101-qualification`. Label là candidate để qualification, không phải chứng nhận đã qualification. Artifact thực sau đóng gói 29.372.416 byte; cộng dự phòng 6 MiB vẫn dưới trần 40 MiB. Các object tái sử dụng giữ đúng byte và mode.

## Lượt thực và nguyên nhân lỗi

Chỉ mở một lượt, slot `m3201`. Root PID 28120, Guardian PID 28737. Thời gian wrapper ghi nhận 117,843 giây, không phải thời gian bay.

**1. Lỗi chính: contract namespace Inventory không đồng bộ.**

`inventory.py:98–99` của candidate chỉ chấp nhận các thư mục release lịch sử đến `release-g3-life`, chưa chấp nhận `release-g3-meta101`. Preview khi thư mục mới chưa tồn tại đã qua; Escrow sau đó tạo thư mục này. Guardian gọi Inventory thật tại `real_health_prime` và từ chối:

`HOSTDIAG11_UNDECLARED_PRELUDE_ROOT:release-g3-meta101`

Root ghi nhận tiếp `PRODUCT_RUNTIME_GUARDIAN_DIED_BEFORE_ENDPOINT`. Đây là lỗi phần mềm xác định, không phải bằng chứng thiếu điện, thiếu đĩa, metadata vượt 101 MiB hoặc deadline 100/200/250 ms bị vượt. Mock trước đó chưa dựng đúng trạng thái filesystem sau khi Escrow tạo release root, nên bỏ sót ca này.

**2. Nhánh xử lý lỗi còn gọi IO bình thường.**

Sau khi chuyển `FAILURE_DRAIN`, `persist_check_metrics` và phần kết thúc `DiagnosticJob.wait` vẫn gọi đường ghi bình thường. Guard từ chối đúng bằng `DRAIN_FAILURE_NO_NORMAL_IO`. Thiếu receipt đóng process Guardian; không được suy diễn đóng managed thành công chỉ vì PID không còn.

**3. Bộ lưu log quản trị phân loại sai traceback lỗi.**

Wrapper áp ngưỡng đóng gói bình thường 2 KiB khi đang nhận traceback lỗi, ghi `NORMAL_ADMIN_2K_PACKAGING_BOUND`, rồi gửi SIGTERM tới Root. Root kết thúc −15. Đây là lỗi thứ cấp của wrapper; không thay thế nguyên nhân Guardian đã ghi trước đó. Journal giữ đủ 1.776 byte stderr đã nhận, SHA256 `4598bad74ab4c14c51f6ad2e6cb20dbd3f5b4fc2d4a962694a16165c6020a192`. Không tuyên bố Root đóng bình thường từ EOF của pipe.

## Trạng thái giữ lại

- Emulator chưa được khởi động, không có emulator launch proof; profile mới chỉ có index/config. Không cài APK, mở Activity, khởi động AP hay gửi lệnh bay.
- Root, Guardian và hai helper được quan sát đều đã hết. Receipt helper nguồn ghi physical close/exit 0; điều này không phải SDK exit 0.
- Ledger `m3201`: `FAILURE_DRAIN`, `closed=false`, không inflight/lease còn lại. Escrow vẫn active tại `m3201`, `completed=0`. Không archive, reset, hoàn quota hoặc mở slot thay thế.
- Kiểm cuối: 605 file nguồn cũ, 182 file source DRAIN06, 324 pin DRAIN06, 209 file thuộc năm slot giữ lại và tám file ledger release cũ đều nguyên SHA/membership. Candidate mới 182 file và 325 pin cũng khớp QA02.
- Checker lịch sử thật vẫn giữ một cache thiếu và các khác biệt tài liệu đã biết, không có delta mới. `historicalCompleteness=INCOMPLETE_KNOWN_GAP`; checker gốc vẫn FAIL. Không sửa lịch sử ENDURE hoặc khẳng định hiện diện đường dẫn liên tục.

## Bước sửa cần làm trước lần qualification khác

Gom ba lỗi thành một contract bootstrap/failure duy nhất: registry chính xác cho release root được chọn và các root lịch sử giữ lại; IO đóng lỗi dùng đúng các đường khẩn cấp hữu hạn; wrapper chuyển sang quỹ capture lỗi khi nhận lỗi và giữ nguyên nguyên nhân gốc. Không nới Inventory bằng wildcard hoặc bỏ qua dữ liệu chưa biết.

Mock phải chạy chính chuỗi `Escrow tạo root → Inventory thật → Guardian prime`, gồm root hiện tại, root lỗi giữ lại và root lạ phải từ chối. Sau đó fault injection qua `Root lỗi → diagnostic close → terminal`, chứng minh không dùng normal IO, không mask nguyên nhân và không cấp quyền mới. Chỉ sau khi bộ contract này đạt mới đóng gói candidate khác và mở qualification theo các cổng hiện có. Không retry candidate/slot này.

## Hồ sơ

- Thiết kế: `delivery/TIP-META10107.md`.
- QA hiện hành: `evidence/betasim-g3-life/meta10107/qa/verification02.json` và `packaging-gate02.json`.
- Publication: `evidence/betasim-g3-life/meta10107/candidate-publication01.json`, SHA256 `c45344a9a8d4584e57415d3b85417a975fe77777f21d4535b77f89d6daa09f6f`.
- Log đầy đủ đã nhận: `evidence/betasim-g3-life/meta10107/roles.ajz07`; giải mã bằng `planning/betasimrc02/g3meta101/run_role.py` qua `existing_records()`.
- Lỗi gốc: `evidence/betarc01/m3201/guardian/failure.json`, `phase-timing.json`, `reports/owner-error.txt`, `reports/owner-terminal.json`.
- Kiểm cuối và fingerprint 22 file slot lỗi: `evidence/betasim-g3-life/meta10107/final-verification01.json`, SHA256 `f828fa5d8feff50d7d755a4242e200acd3b3d4ae60f3a1c02b6d42659b846ffd`. Quỹ diagnostic thực 790.528 / 1.048.576 byte.

Fixture kiểm tạm đã dọn. Không tạo bản sao toàn dự án, cài dependency, build Docker, ký phần mềm, commit hoặc push. Lượt lỗi và mọi bằng chứng được giữ nguyên.
