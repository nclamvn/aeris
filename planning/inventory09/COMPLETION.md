# INVENTORY09

Inventory đã đạt hạn 2 giây trên lượt Guardian thật: tám lần quan sát từ 444 đến 566 ms. Mock và admission đạt, SDK/emulator đã được mở. Lượt cài mới dừng ở vòng đời capture lệnh Android, nên chưa mở các cổng cold-boot/native và Android–SITL ngắn.

## Đo trước khi sửa

Kiểm kê readonly toàn bộ cùng dữ liệu mất khoảng 435–500 ms. Phép đo theo tầng ghi artifact union khoảng 179 ms, trong đó namespace nativejournal17 có 8.782 entry. CPU profiler ghi hơn 419.000 phép so sánh Path; việc phân loại `root in retained_roots` nằm trong visitor, bị lặp cho từng entry dù root không thay đổi trong lượt duyệt.

Số đo này không tái hiện trực tiếp lỗi lịch sử 2,089 giây trên host nhàn. Nó xác định công việc CPU thừa để sửa, không chứng minh toàn bộ độ trễ cũ chỉ do vòng lặp đó hoặc do một tiến trình host cụ thể.

## Thay đổi

Đưa hai phép phân loại historical/shared của root ra ngoài visitor. Bỏ `.absolute()` dư ở callback artifact vì nguồn callback là walker trên các artifact root tuyệt đối đã xác minh; giữ nguyên khóa Path và kiểm ownership. Không cache stat, không bỏ file/cây lịch sử, không đổi domain, không dùng snapshot cũ hoặc giả định dung lượng cố định. Mỗi entry vẫn được stat nofollow, giữ directory identity, SHA/membership, hardlink accounting, codec allocation và deadline như cũ.

Đồng thời giải quyết dự toán nguồn trong trần hiện có: sau thất bại m5801, số dư Guardian còn 1.552.128 byte, thiếu 4.352 byte so với forecast cũ. Đã đối chiếu mã gọi và kiểm đường `_query` thực tế bằng fixture: hai query sau prime đều `maximum=128`, reservation mỗi query là 12.544 byte. Cận forecast 20 KiB vẫn bảo thủ. Chỉ hai ô forecast launch-query/live giảm 32→20 KiB, peak dự toán 248→236 KiB. Preparation ADB vẫn 32 KiB; API query, reservation thực, normal role total 1.472 KiB, member/counter/pool và mọi hard cap không thay đổi. Còn dư general Guardian 7.936 byte theo forecast; thiếu một byte vẫn bị từ chối. Không hoàn bất kỳ lease nào.

## Kiểm chứng

| Phép kiểm | Kết quả |
| --- | --- |
| Toàn bộ counter/result trước và sau | Khớp tuyệt đối trên cùng filesystem |
| 10 lượt publication sau patch | Đều dưới 2 giây |
| 10 lượt từ ZIP niêm phong | Đều dưới 2 giây, chậm nhất 1,395 giây dưới tải GIL thử |
| Fault fixture | 4 ca từ chối đúng: symlink, lỗi I/O được tiêm ở visitor, thay inode directory, deadline |
| FD cleanup | Không rò FD trong fixture |
| Query-bound source/operation | Reservation giữ nguyên, forecast bảo thủ, thiếu một byte bị chặn |
| Chuỗi predecessor | Đủ 24 lease / 3.268.864 byte, hoàn quỹ 0 |
| Manifest/pins/closed contract | PASS, 53 source entry, 32 delta |
| Admission thật | PASS, sáu khóa, không blocker |
| Inventory Guardian thật | 8/8 dưới 2 giây, min 444.384.000 ns, max 565.503.875 ns |

Ở cặp đo ban đầu, mean idle 443,78→416,82 ms; mean dưới tải thử 1.216,86→1.131,07 ms. Cả bản trước lẫn sau đều đạt các lượt readonly; không gọi đây là bằng chứng bản cũ luôn fail. Tải thử là thread Python bận 4 ms/nghỉ 2 ms, không giả là tải Guardian thật. Recheck từ ZIP là cùng ma trận, không cộng thành tình huống mới. Đây là finite qualification, không cam kết hard real-time với mọi host scheduling/I/O.

Publication token của benchmark là fixture chỉ đọc trên observer không có writer/ledger attach; không cấp quyền actor. Lượt runtime sau admission dùng quyền thật. Verify cùng tác giả, không phải review độc lập.

## Candidate và ngân sách

ZIP `runtime/polygon-capsule.zip`, SHA-256:

`d0dd9865aabd75bcbd5aeae5d68c60b94b19aace81f553d5b488ac35a9c54912`.

ZIP logic 36.441 byte; ZIP và hai bootstrap chiếm 57.344 byte allocation. Tổng artifact, gồm mọi candidate cũ và dự phòng, là 42.291.200 / 42.356.736 byte. Giữ dự phòng 5.242.880 byte, còn 65.536 byte ngoài dự phòng. Metadata projected tại admission 104.828.928 / 105.906.176 byte.

Dùng transaction nén APFS trong suốt đã kiểm trên ba nhóm source/CAS đủ điều kiện để tiết kiệm 98.304 byte. Cả chuỗi và allocation tạm được tính trước, staging dưới 2 MiB; giữ mọi pathname, plaintext, mode và mtime. Có thay inode/compression flag được ghi rõ. Không nén/chuyển log, receipt, APK, manifest hoặc ledger để giấu dung lượng. Không tăng trần hoặc dùng khoản dự phòng 5 MiB.

Giữ HostHealth 100 ms, writer 200 ms, freshness 250 ms, publication 2 giây, đủ frame/fsync, speedup 1/cap 500 ms, nguồn và sàn đĩa. Thay đổi forecast được phân biệt với giới hạn thực thi, không gọi hai thứ là một.

## Lượt thực m5901

Guardian qua prime 15 giây từ dữ liệu host thật, ghi admission và launch, mở SDK PID 23212. Có tám inventory row hợp lệ dưới deadline. Toàn bộ audit 26.956 byte giữ đủ và semantic prefix xác minh: 49 disk, 78 power, 8 inventory; không có lỗi semantic prefix. Đây là bước tiến so với m5801 bị chặn trước prime.

Đường cài mới tới `AndroidDevice.prepare_content_reader`, trước khi dispatch lệnh `adb root`, gặp `FAILURE_RESERVED_NO_REENROLLMENT` ở `CapturedOperation.__init__ → register_failure_producer`. Guard từ chối đăng ký lại object identity hoặc lease. Stack chưa đủ phân biệt hai nguyên nhân, không kết luận một nguyên nhân bộ nhớ chưa đo. Có bốn command đã ghi trước đó; chưa nghiệm thu cài native hoặc hai cold boot.

Root stderr 6.912 byte và capture Guardian giữ đủ theo receipt/offset/SHA/EOF. Lỗi chính của Root là lifecycle capture; closure Guardian ghi lỗi drain thứ cấp `DRAIN_FAILURE_NO_NORMAL_IO`. Một lỗi cleanup `RESOURCE_NO_ACTOR_MONITOR_LEASE_UNKNOWN_OR_PRESENT` được giữ nguyên trong owner terminal, không che khuất hoặc biến thành đóng bình thường.

SDK exit quan sát bằng 0 trong nhánh disposal sau lỗi, `requestAttempts=0` và `forcedDisposal=true`. Không dùng exit 0 đó làm chứng nhận normal shutdown. Root, controller, Guardian, power-helper, SDK và process group SDK đã kết thúc. Không AP, ARM hoặc lệnh bay, không mở slot sau, không tự retry. Android–SITL ngắn là NOT_CHECKED vì fresh-install gate chưa đạt.

24 lease cũ giữ nguyên; năm lease mới / 811.008 byte tiếp tục giữ, không hoàn quỹ. Không reset/archive journal hoặc khôi phục quyền. Ledger m5801 và closure m5801 ghi hai lỗi khác nhau (`PUBLICATION_TOTAL_DEADLINE` / `INVENTORY_INFLIGHT_STALE`); cả hai đã được xác minh độc lập từ byte gốc, không sửa cho giống nhau.

## Toàn vẹn và bước tiếp

13.583 file bảo vệ cùng fingerprint các hồ sơ STORAGE06, LOCK-CONTRACT07, SOURCE-ZIP08 khớp SHA. Mọi candidate cũ, log, lease lỗi và ENDURE giữ nguyên nội dung. Không build/ký APK, commit/push, tạo dependency/venv/Docker image hay bản sao dự án trong /tmp. Fixture trong checkout đã gỡ; transaction và bằng chứng được giữ.

Bước tiếp là đo lifecycle capture thành công/thất bại qua đúng `prepare_content_reader`, xác định va chạm object identity hay dùng chung lease. Chỉ cho retire producer đã có bằng chứng đóng thành công đúng nguồn; giữ tuyệt đối producer/lease thất bại hoặc chưa rõ. Mock nhiều command liên tiếp và lồng operation trước candidate mới, không bỏ guard chống reenrollment.

Hồ sơ: `baseline-profile.json`, `cpu-profile.json`, `benchmark.json`, `sealed-benchmark.json`, `fault-fixtures.json`, `query-bound-proof.json`, `query-bound-mock.json`, `handoff-readonly.json`, `storage-plan.json`, `storage-result.json`, `qualification.json`, `release-lock.json`, `admission.stdout`, `runtime-inventory-measurements.json`, `completion.json`, `integrity.json`.

Bản gốc runtime ở `evidence/betarc01/m5901` và `evidence/betarc01/reports/inventory09-*` từ repo root. Không dọn hay chạy lại tại chỗ.
