# LOCK-CONTRACT07

Đã thống nhất hợp đồng sáu khóa và kiểm được trên hai tiến trình thật, sau đó trên lượt Guardian thật. Mock và admission đạt. G1 vẫn thất bại vì lỗi băm source trong ZIP, chưa khởi động emulator hay Android–SITL.

## Thay đổi

Root và Guardian cùng gọi `failed_owner.fence_contract()`. Hàm này dựng đúng bốn khóa source từ asset đã pin, cộng khóa ledger và escrow của predecessor từ proof/plan đã pin SHA. Không nhận danh sách khóa do descriptor bên phát tự chỉ định. Hai phía tự quan sát cùng một bộ danh tính filesystem, giữ thứ tự, sáu inode phân biệt, đúng parent và OFD đã khóa. Kiểm liveness pipe, FD, symlink và write-end leakage không thay đổi.

Predecessor hiện là m5601. Đã kiểm lại bằng chứng gốc của Root, Guardian, escrow, registry và producer đã mất; nối tiếp chuỗi m4901, m5301 và m5401. Giữ đủ 16 lease / 2.560.256 byte đã thất bại, không hoàn quỹ hoặc đặt lại số dư/counter. Không sửa các file proof, candidate hoặc ledger cũ.

Phần sửa runtime gồm `failed_owner.py`, `admission_supervisor.py`, `runtime_zip.py` và proof/plan trong candidate kế nhiệm; cập nhật namespace, pins và inventory để tính đủ m5601 cùng bản C6 giữ lại.

## Kiểm chứng

| Cổng | Kết quả |
| --- | --- |
| Hai tiến trình thật, source chưa niêm phong | PASS |
| Hai tiến trình thật từ ZIP niêm phong | 10 ca PASS |
| Chuỗi predecessor dưới sáu khóa thật | PASS, đủ 16 lease, hoàn quỹ 0 byte |
| Manifest/pins/closed contract | PASS, 53 source entry, 32 delta, không nới giới hạn loader |
| Admission thật | PASS, không blocker, nguồn AC, đĩa đủ |
| Bàn giao Root–Guardian trên slot thật m5701 | PASS; Guardian nhận quyền pack và ghi dữ liệu chuẩn bị ADB/audit |
| Qualification G1 | FAILED trước khi mở emulator |
| Hai cold boot / native / Android–SITL ngắn | NOT_CHECKED vì G1 chưa đạt |

Mười ca gồm bộ khóa hợp lệ trên các đường dẫn bảo vệ thật; fixture hợp lệ; cặp khóa predecessor cũ; sai parent; đảo thứ tự; thiếu FD; thay inode; supervisor EOF; proof/plan sai phạm vi; tranh chấp khóa. PIDs, pipe, flock và FD là thật. Proof/asset/repository của fixture được đánh dấu mock, không cấp quyền actor. Ca sử dụng sáu khóa bảo vệ thật không tiêm fixture. Các lần recheck cùng ca không cộng thành nhiều tình huống độc lập.

Một tác giả thực hiện Builder và Verify, không phải review độc lập. Admission chỉ chứng minh đủ điều kiện khởi chạy, không phải nghiệm thu bay.

## Candidate và ngân sách

ZIP: `runtime/polygon-capsule.zip`.

SHA-256: `6658d8f4a7760f2374e6cad9a1a6e4a91237b0270ad9b20491d9d63a27a0675b`.

ZIP logic 30.882 byte; allocation của ZIP và hai bootstrap 53.248 byte. Tổng artifact, gồm mọi bản cũ và dự phòng, là 42.274.816 / 42.356.736 byte; còn 81.920 byte ngoài dự phòng 5.242.880 byte. Metadata projected tại admission: 104.964.096 / 105.906.176 byte.

Đã dùng lại transaction nén APFS trong suốt đã kiểm của STORAGE06 trên bốn nhóm source/CAS đủ điều kiện, tiết kiệm 118.784 byte theo bộ tính allocation hiện hành. Chốt cả chuỗi trước khi áp dụng; ở từng bước, cả hai inode tồn tại tạm vẫn nằm trong dung lượng đã tiết kiệm, không dùng dự phòng. Staging dưới cận 2 MiB sẵn có. Giữ toàn bộ pathname, byte, mode và mtime; có thay inode/compression flag đã khai báo. Không nén APK, log, receipt, ledger hoặc manifest; không bỏ byte khỏi inventory.

Không tăng bất kỳ trần nào. Giữ HostHealth 100 ms, writer 200 ms, freshness 250 ms, publication 2 giây, đủ frame, fsync trước sensor, speedup 1/cap 500 ms và các guard nguồn/đĩa.

## Lượt thực và lỗi còn lại

Supervisor kiểm các driver, nhận writer trên m5701, Guardian PID 10198 là child của Root PID 8300. Ledger có `memberPackWriter` đúng PID/parent/source; pack có kết quả chuẩn bị ADB, power-helper và 9.912 byte audit. Đây là bằng chứng qua được kiểm khóa và attach thật, không suy từ riêng mock.

Guardian sau đó gặp `FileNotFoundError` khi `emulator.py` gọi `sha(__file__)` với đường dẫn ảo `polygon-capsule.zip!/aeris_runtime/emulator.py`. Phép băm này vẫn dùng filesystem thay vì source bytes đã niêm phong. Lỗi xảy ra trong bước ghi admission của Guardian trước khi Popen emulator; không phải lỗi sáu khóa còn tồn tại. Root vẫn báo lỗi ngoài `PRODUCT_RUNTIME_GUARDIAN_DIED_BEFORE_ENDPOINT`.

Lượt dừng theo guard, không tự retry hoặc mở slot sau. Root stderr giữ đủ 4.975 byte. Guardian stdout 435 byte được giữ ở emergency suffix, stderr 0 byte; đã kiểm SHA, offset, EOF và receipt của cả normal prefix lẫn suffix. Ledger có failure-only closure, không được đọc như normal close. Audit giữ đủ 9.912 byte; semantic audit failure-drain còn báo `HOST_AUDIT_EXACT_OWNED_PATH`, nên không công bố semantic drain hay flight acceptance đạt. Ring thời gian phụ trợ vẫn giữ đúng cận cũ, không coi ring là toàn bộ log quan sát.

Bốn lease mới / 360.448 byte vẫn giữ, không hoàn. Các tiến trình Root, controller, Guardian và power-helper của lượt đã kết thúc. ADB preparation ghi nhận server đã ấm và không mở emulator; không tự dừng ADB dùng chung. Không AP, không ARM hay lệnh bay, không SDK cold boot và không SITL.

Bước sửa tiếp cần thống nhất toàn bộ phép đọc/băm source ở đường Guardian startup với source bytes đã xác minh trong ZIP, đồng thời kiểm reader của audit failure-drain theo logical reference. Cần mock qua đúng bước startup ghi admission trước candidate mới; không thay `__file__` bằng một file không được pin, không bỏ SHA hoặc chấp nhận normal close từ failure-only closure.

## Bảo toàn và bàn giao

13.583 file bảo vệ và 125 file của hồ sơ STORAGE06 vẫn khớp SHA; 32 file proof của predecessor kiểm đúng byte/mode. A7/A8/A9, R1/R2, C4/C6, log, lease lỗi, source/candidate cũ và ENDURE giữ nguyên nội dung. Không archive/reset journal, không build/ký APK, không commit/push.

Đã gỡ đúng 9 file nén staging không sử dụng do tác vụ này tạo; giữ transaction manifest và tất cả hồ sơ lỗi. Fixture trong checkout đã gỡ. Không tạo bản sao dự án ở /tmp, không cài dependency hay tạo Docker image.

Hồ sơ: `source-pins.json`, `mock-fence-recheck.json`, `sealed-fence.json`, `handoff-readonly.json`, `release-lock.json`, `qualification.json`, `storage-plan.json`, `storage-result.json`, `admission.stdout`, `completion.json`, `integrity.json`. Bản gốc runtime ở `evidence/betarc01/m5701` và `evidence/betarc01/reports/lock-contract07-*` tính từ repo root; không chạy lại hoặc dọn tại chỗ.
