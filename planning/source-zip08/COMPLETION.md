# SOURCE-ZIP08

Đã sửa băm source Guardian trong ZIP, kiểm qua đúng bước khởi động bằng mock, đóng gói và đạt admission thật. Lượt G1 dừng ở guard kiểm kê inventory trước khi mở emulator. Android–SITL ngắn chưa được chạy.

## Thay đổi và phạm vi

Thay cả bốn `sha(__file__)` trong Guardian: admission, health binding, launch và phase-timing sau lỗi. Hàm mới `guardian_source_sha()` dùng `writer_contract_adapter.original` sẵn có để lấy byte của module đã chọn. Adapter giữ kiểm origin loader, source bytes và predicate `_caps` đang thực thi; SHA được tính trên đúng source, không trên một file trích xuất thay thế hoặc đường dẫn ảo.

Giữ nguyên hàm SHA file gốc và mọi lần kiểm binary/config/AVD. Không bỏ SHA, sửa `__file__`, mở fallback nhận source chưa pin hoặc sửa loader/giới hạn ZIP. Phần này được triển khai trong candidate ZIP cô lập; không tuyên bố đã nghiệm thu một cơ chế loader mới cho mọi dạng phân phối khác.

Sửa thêm hai caller audit ở nhánh normal/failure để truyền nguyên `storageLayout`, `logicalPath`, `logicalReference` cho verifier đã có. Không đổi parser, giới hạn, SHA, sequence, owner, clock hay yêu cầu đủ ba loại quan sát. Đây là lỗi mất thông tin logical/physical đã quan sát ở m5701.

## Kiểm thử có bằng chứng

| Kiểm | Kết quả |
| --- | --- |
| Tái hiện source cũ qua `emulator.run()` | Đúng lỗi FileNotFound trước admission, không tới SDK spawn |
| Source mới qua cùng `run()` | Ghi admission đúng SHA, tới seam SDK spawn, ghi chẩn đoán sau lỗi đúng SHA |
| Loader trả sai byte | Từ chối, không admission/SDK |
| Predicate `_caps` bị thay | Từ chối, không admission/SDK |
| Lặp bốn ca từ chính ZIP niêm phong | PASS |
| Replay readonly audit m5701 | Đủ 9.912 byte, 36 record: 2 disk, 30 power, 4 inventory; semantic prefix đạt |
| Chuỗi predecessor dưới sáu khóa thật | Đủ 20 lease / 2.920.704 byte, hoàn quỹ 0 byte |
| Manifest/pins/closed writer contract | PASS, 53 source entry, 32 delta |
| Admission thật | PASS, sáu khóa, không blocker |
| Supervisor inspect đúng driver | 15 nhánh kiểm, chưa phải 15 lần vận hành |
| G1 trên m5801 | FAILED tại real_health_prime, trước emulator |

Mock gọi hàm Guardian `run()` thật, không chép lại đoạn băm vào một test riêng. Budget/ledger, loader, hashing, quá trình ghi admission/cleanup, pipe và child process là thật. Quyền actor của budget mock, campaign clock, ADB, power/health, inventory và seam Popen SDK được tiêm rõ là mock. Ca source mới cố ý dừng tại SDK spawn seam; không mở emulator và không phải chứng cứ cold boot. Bốn ca recheck là cùng bốn tình huống, không cộng thành tám.

Hồ sơ đầu của harness gặp lỗi đọc kết quả từ stdout: dữ liệu đã được giữ trong emergency suffix chứ không ở normal prefix. Đã sửa harness để đọc và kiểm cả prefix/suffix theo receipt, giữ `startup-evidence/baseline` cùng các lượt sau, không bỏ hồ sơ lỗi. Không thay code runtime để làm test xanh.

Replay m5701 là đọc bằng chứng failure-only lịch sử bằng reader đã sửa, không sửa closure gốc hoặc công bố m5701 đóng bình thường. Verify cùng tác giả, không phải review độc lập.

## Candidate và admission

ZIP: `runtime/polygon-capsule.zip`.

SHA-256: `714d0b505b3ab5791f2ed2755f731add44d1341a626dadfeb980794a68099b29`.

ZIP logic 34.394 byte; ZIP và hai bootstrap chiếm 57.344 byte allocation. Tổng artifact gồm toàn bộ candidate cũ và dự phòng: 42.332.160 / 42.356.736 byte. Giữ dự phòng 5.242.880 byte, còn 24.576 byte ngoài dự phòng. Không tối ưu lại hay sửa lưu trữ candidate cũ trong lượt này.

Metadata projected tại admission: 104.894.464 / 105.906.176 byte. Không tăng trần artifact, metadata, Guardian, chẩn đoán hoặc pool khác. Giữ 100/200/250 ms, publication 2 giây, frame/fsync, speedup 1/cap 500 ms, nguồn và sàn đĩa.

## Lượt thực: điều đã đạt và chưa đạt

Supervisor nhận writer trên m5801. Guardian nhận quyền pack, chạy ADB preparation và bắt đầu real health prime. Lỗi gốc là `TimeoutError:HOST_REQUIRED_INVENTORY_INFLIGHT_STALE`; Root báo ngoài `PRODUCT_RUNTIME_GUARDIAN_DIED_BEFORE_ENDPOINT`.

Chẩn đoán gốc bắt được inventory publication đang đi qua `candidate.py:descend/check` đến `inventory.py:_check_scan_deadline`. Bracket ghi nhận 2.088.721.959 ns, vượt hạn publication 2.000.000.000 ns. Guard giữ nguyên và dừng đúng. Stack/bracket chỉ định vị phép scan quá hạn; chưa đủ để quy nguyên nhân độ trễ cho một tiến trình hay tải host cụ thể. Không sửa hoặc tăng deadline để chạy tiếp.

Nhánh phase-timing sau lỗi đã băm source thực tế từ ZIP thành `9a89a9019a260b803cd250a58d9432b7bf68404440005009e680d3dd740a428e`, khớp đúng source trong candidate. Đây là bằng chứng runtime cho helper băm source. Bước ghi admission Guardian trên lượt thực chưa tới vì real health prime thất bại trước nó; bước đó đã được kiểm bằng mock.

Giữ đủ Root stderr 4.930 byte và mọi stdout/stderr Guardian theo receipt, kiểm SHA/offset/EOF. Closure là failure-only. Audit giữ đủ 6.478 byte, nhưng semantic verifier từ chối `HOST_AUDIT_PREFIX_EXACT_SEQUENCE_AND_DISK_POWER_REQUIRED` vì prefix chưa đủ quan sát cần thiết. Không coi byte drain thành semantic acceptance. Cận ring thời gian phụ trợ vẫn như cũ, không tuyên bố toàn bộ ring đã được giữ ngoài cận đã khai báo.

Giữ nguyên 20 lease cũ và bốn lease mới / 348.160 byte. Không hoàn quỹ, tự archive/reset hoặc khôi phục quyền. Các tiến trình Root, controller, Guardian và power-helper của lượt đã kết thúc. Không mở slot sau, không tự retry. Không emulator, cold boot, Activity, AP, ARM hay nhiệm vụ SITL; không có nghiệm thu beta trong lượt này.

## Bảo toàn và bước tiếp

Đã kiểm 13.583 file bảo vệ và fingerprint của cả hồ sơ STORAGE06, LOCK-CONTRACT07; không thiếu, không đổi nội dung. Proof predecessor kiểm lại 35 file đúng SHA/mode và chuỗi escrow/registry gốc. Candidate cũ, log, lease lỗi và ENDURE giữ nguyên. Không build/ký APK, không commit/push.

Fixture trong checkout đã được gỡ, hồ sơ kết quả giữ lại. Không có bản sao dự án trong /tmp, dependency/venv/Docker image mới hay file cache lịch sử bị dọn.

Bước tiếp nên đo từng phần của phép scan artifact namespace đang vượt 2 giây, tách chi phí duyệt lịch sử bất biến khỏi quan sát runtime trên cơ sở SHA/namespace đã xác minh. Cần fault/replay chứng minh không bỏ file, không ghi nhận dung lượng giả hoặc chấp nhận snapshot cũ. Chỉ sửa nguyên nhân đã đo; giữ nguyên deadline và tất cả guard trước lượt mới.

## Hồ sơ

`TIP-ADR.md`, `source-pins.json`, `mock-startup.json`, `sealed-startup.json`, `startup-evidence-r1`, `sealed-startup-evidence`, `audit-replay.json`, `handoff-readonly.json`, `release-lock.json`, `qualification.json`, `admission.stdout`, `closure.json.readback.json`, `phase-timing.json.readback.json`, `completion.json`, `integrity.json`.

Bản gốc lượt thực: `evidence/betarc01/m5801` và `evidence/betarc01/reports/source-zip08-*` tính từ repo root. Không dọn hoặc chạy lại các đường dẫn này tại chỗ.
