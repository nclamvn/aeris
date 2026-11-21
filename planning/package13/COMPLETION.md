# PACKAGE13: SHORTQUAL12 packaging and admission

Đã xử lý chặn đóng gói trong trần hiện có và đạt admission thật. Qualification sáu bước vẫn NOT READY: lượt đầu đã bàn giao writer, mở Guardian và emulator Android, nhưng dừng do timeout HostHealth tại client receive dưới hạn 100 ms. Chưa nghiệm thu APK, hai cold boot hoặc bay SITL. Không tăng trần hoặc deadline.

## Kết quả chính

| Phần | Kết quả |
|---|---|
| Giữ mọi candidate cũ, log và 29 lease gốc | PASS, SHA/mode cũ khớp |
| Nén lưu trữ có rollback | PASS, tiết kiệm 204.800 byte |
| Candidate sáu bước, delta32/ZIP52KiB | PASS, niêm phong |
| Artifact cùng dự phòng 5MiB | 42.344.448 / 42.356.736 byte, dư 12.288 byte |
| Mock từ ZIP và các từ chối sai scope/producer/SHA | PASS trong phạm vi ghi rõ dưới đây |
| Admission thật, sáu khóa và quyền sáu bước | PASS |
| Bàn giao writer/registry thật | PASS trên slot m6201 |
| Guardian + SDK/emulator thật | Đã mở; không phải nghiệm thu cold boot |
| Fresh native installation qualification | FAIL do timeout health, chưa tới install |
| sdk-first/sdk-second/native-gate/archive/polygon | NOT_CHECKED |
| Beta đầy đủ | Không thuộc phạm vi, không tuyên bố đạt |

Bản cuối: `planning/package13r2/runtime/polygon-capsule.zip`.
SHA-256: `386b3997360e3168039dd04164035612afa26562e2cc5d771d5e972c3f532864`.
Supervisor: `planning/betarc01/shortqual12r2-supervisor.py`, SHA-256 `866cfc735de536b44d5af72f377fc0702217ccf5b8bda829724c4dcd168531da`.

Candidate trước đó và lỗi đều giữ nguyên. Không dùng lại receipt hoặc namespace lỗi. Không build/ký APK mới, không triển khai production.

## Tối ưu lưu trữ thực sự

Phép nén alias source trước đây cần hai inode cùng tồn tại trong artifact roots nên không vừa headroom 4KiB. Hướng được kiểm ở đây là manifest candidate readonly có đúng một link. Atomic replace chuyển artifact union thẳng từ allocation cũ sang allocation mới. Bản rollback inode gốc chỉ nằm trong staging có trần 2MiB, disk floor vẫn kiểm. Không bỏ charge của một artifact đang hoạt động, không đổi `charged_bytes`, không mượn dự phòng.

Năm ca mock trên file/JSON reader/APFS thật kiểm commit, rollback tại BACKUP/REPLACED/VERIFIED và staged bytes sai. Các checkpoint artifact đều trong cap. Bốn transaction manifest thực tiết kiệm tổng 204.800 byte. SHA, JSON canonical, mode và mtime giữ nguyên, single link giữ nguyên; inode và compression flag thay đổi và được ghi rõ. Tính đủ ResourceFork/xattr theo reader hiện hữu.

Các manifest lịch sử có cùng kết quả từ chối khi kiểm bằng validator của phiên bản hiện hành trước và sau nén (`PRODUCT_INPUT_EXACT_TRANSITIVE_GRAPH_OR_ASSET_DRIFT`). Không lấy điều đó để tuyên bố các phiên bản lịch sử hỏng hoặc đã được requalify. Byte/JSON gốc không đổi; base candidate hiện dùng được load và kiểm đầy đủ trước/sau mỗi transaction. Toàn bộ 13.583 file baseline và các manifest fingerprint cũ đã đối chiếu lại.

Scratch probe và rollback link của transaction đã gỡ sau commit, transaction record được giữ. Không xóa log, lease, candidate hoặc dữ liệu người dùng. Không tạo project copy/venv/dependency trong /tmp.

## Các lỗi nối scope được phát hiện và giữ nguyên hồ sơ

1. Candidate PACKAGE13 đầu được niêm phong nhưng admission từ chối do cold reader còn hai vòng `range(31)` trong khi chuỗi sáu bước có 13 checkpoint. Bản kế nhiệm dùng `2*len(context.roles)+1`, kiểm qua chính `_read_cut` với filesystem boundary giả lập. Catalogue và lifecycle cùng 692.224 byte. Không mở Android trong lượt này.
2. PACKAGE13R1 qua admission, publisher tạo receipt `shortqual12-*`, nhưng receiver tìm `package13r1-*`. Root thoát trước bàn giao writer; không có slot m6101, registry/SDK hay lease mới. Giữ cả hai receipt, capture EOF/SHA và terminal lỗi.
3. PACKAGE13R2 lấy prefix sinh supervisor từ `control_publications.PREFIX` của source đã niêm phong, không lấy từ tên thư mục gói. Dùng namespace/slot mới, không chép/đổi tên receipt cũ. Mock qua receiver thật với writer boundary giả lập từ chối sai PID, candidate và SHA. Sau admission thật, chỉ mở lượt mới đã đủ điều kiện. Lượt này bàn giao writer và tới emulator trước khi lỗi health.

Không coi ba phiên bản là ba lần qualification thành công. Mỗi file/candidate/lỗi giữ nguyên tại chỗ, không sửa lịch sử để che thất bại.

## Phạm vi mock

- Năm ca storage transaction thực qua filesystem với fault injection.
- 15 nhóm scope/budget của SHORTQUAL12, gồm 13 round-trip escrow, quyền và thứ tự sáu bước; cùng cohort được chạy từ các ZIP kế nhiệm, không cộng trùng thành tình huống độc lập.
- 12 ca capture lifecycle qua command/pipe/ledger thật với đầu ra ADB tổng hợp. Không coi là Android thật.
- Cold reader thật với physical filesystem observation được mock, kiểm catalogue 13 state + 13 commit và ngân sách khớp, không cấp actor authority.
- Sáu từ chối qua CLI supervisor/Guardian ngoài scope.
- Receiver transaction: bốn ca đường publisher/receiver, PID/candidate/SHA; launcher/writer boundary được mock. Không dùng mock này để tuyên bố đã chuyển writer thật.

Writer thật sau đó được kiểm từ registry/ledger m6201: candidate/source/registry head khớp; lineage giữ nguyên 29 lease / 4.079.872 byte, refund 0. Đây là bằng chứng runtime riêng.

Kiểm cùng tác giả, không có reviewer độc lập. Có fixture harness được chỉnh để khớp protocol `None` của receiver trước khi mở lượt thực; không thay guard để fixture xanh.

## Lượt thật m6201

- Root PID 73801, controller PID 73554, Guardian PID 74370, SDK PID 74611, power helper PID 74505.
- Guardian qua admission/prime và mở emulator-5582 từ profile cô lập, argv/pins SDK được giữ trong member `launch.json`.
- Có hai command Android, chưa có lệnh install, bootstrap native, backend/AP hoặc lệnh bay.
- Root gặp `TimeoutError` khi `_receive` chờ phản hồi HostHealth, deadline vẫn 100ms. Chưa xác định vì sao server/host trễ từ riêng stack này; có trace client/server và sample host, không kết luận do một tiến trình ngoài cụ thể.
- Ledger ghi `OSError:[Errno 57] Socket is not connected`; Guardian closure ghi `RuntimeError:HOST_HEALTH_CLOSING_NO_NEW_ACCEPTANCE`. Đây là các bản ghi nguồn khác nhau trong nhánh lỗi/đóng, không sửa cho giống Root primary `timed out`.
- Secondary cleanup `RESOURCE_NO_ACTOR_MONITOR_LEASE_UNKNOWN_OR_PRESENT` được giữ, không che khuất.
- SDK exit quan sát 0 trong forced failure disposal, `requestAttempts=0`, `durablyDrained=false`. Không công nhận normal shutdown hoặc cold boot từ exit 0 này.
- Root/controller/Guardian/helper/SDK đều đã vắng; SDK process group đã kết thúc. Shared ADB server không bị dừng tùy tiện.

Sáu lease mới / 861.954 byte tiếp tục giữ. Cùng 29 lease gốc, tổng giữ 35 lease; không hoàn quỹ hoặc khôi phục quyền. Case/AVD/bằng chứng giữ nguyên. Không chạy sdk-first hoặc các role sau sau khi gate đầu thất bại.

## Bàn giao và điểm dừng

Đầu ra task đóng gói đã dùng được cho admission, nhưng chưa là sản phẩm qualification xong. Lỗi còn lại nằm ở đường phục vụ HostHealth khi runtime đã mở, không phải thiếu artifact hay prefix receipt. Không tăng hạn 100/200/250ms, không tăng cap và không chạy lại m6201.

Các hồ sơ chính:

- `planning/package13/storage-mock.json`, `storage-result.json`, `manifest-plan-*.json`: storage và checkpoint cap.
- `planning/package13r1/storage-result.json`: transaction bổ sung; `admission.*`, capture R1 và receipt lỗi giữ nguyên.
- `planning/package13r2/release-lock.json`, `admission.*`: package/pins và actual host admission.
- `planning/package13r2/receiver-transaction-mock.json`, `sealed-cold-reader-mock.json`, `scope-mock.json`, `sealed-mock.json`, `cli-denial.json`: mock và phạm vi.
- `evidence/betarc01/m6201/` và `evidence/betarc01/reports/shortqual12r2-*`: nguồn runtime/capture/registry thật.
- `planning/package13/integrity.json`: SHA/EOF, registry, lease, nguồn, process absence và trạng thái tổng.

Kiểm chỉ đọc từ repo root: `python3 -B planning/package13/finalize.py`. Không chạy lại builder/compact/supervisor như một lệnh resume; lượt lỗi không có quyền tự phục hồi. Không commit/push trong task này.
