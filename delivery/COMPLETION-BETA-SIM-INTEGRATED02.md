# BETA-SIM INTEGRATED02

Trạng thái: **NOT READY**. Đã chốt và triển khai runtime 15 vai trò, ngân sách toàn mốc và kiểm G0. Hai lượt thực đều dừng tại bootstrap. Chưa nghiệm thu Android–SITL, nhiệm vụ AUTO hoặc 10 phút bay tích hợp.

## Kết quả theo cổng

| Cổng | Kết quả | Bằng chứng và giới hạn |
| --- | --- | --- |
| G0: nguồn, kiến trúc và ngân sách | PASS trong phạm vi kiểm nguồn/đọc thật và mock | 15 vai trò cùng manifest; toàn chiến dịch vừa các trần đã duyệt; supervisor thật kiểm đủ 15 driver; giữ sáu khóa |
| G1: cài mới, hai cold boot, hành trình native | FAIL/PARTIAL | Đã bàn giao writer thật, commit baseline/ledger/attempt và khởi chạy Guardian cùng emulator; dừng ở quyền ghi evidence pack. Chưa đạt cài APK, cold boot hoặc hành trình native |
| G2: polygon/corridor cùng video/payload | NOT RUN | G1 chưa đạt |
| G3: mất link, AP reboot, app restart | NOT RUN | Chưa mở các slot tương ứng |
| G4: 600 giây bay liên tục, đóng và receiver | NOT RUN | Không dùng thời gian chờ hoặc mock để thay chuyến bay |

## Bộ phần mềm đã khóa

- Candidate cuối: `planning/beta-sim-integrated02/runtime-r2/polygon-capsule.zip`, SHA-256 `a83f7c6983f7cf53bc44d9f5d7505489464458a968e8ee4066ea5c6e2c9c6cf2`.
- Base lịch sử: `99a987c3efafb146bdd3c241787602e4b4d305ead11ce1e6a21164b9f735656d`.
- APK development nguyên byte: `6ead6b3d0173d94a35c77d60748225bf10fb337fc1ed60eee389f1e3c7b8d20f`. Không build hoặc ký APK mới trong lượt này.
- Host supervisor: `planning/betarc01/beta-sim-integrated02-r2-supervisor.py`, SHA-256 `98bc5446a92fcec8f0cb7a5b6d78ab87e19a78a7198735019efc9cc9853ba0ac`.
- Profile: SHA-256 `23794c132bd2d379f961be55989c83d2c7e1feed5f02d1c4c661cc10c2ecee31`.
- Bộ khóa đầy đủ: `planning/beta-sim-integrated02/release-lock-r2.json`.

Các tên runtime-r1/runtime-r2 là revision của mốc mới, khác với hai candidate R1/R2 lịch sử được yêu cầu đóng băng.

## Thay đổi đã thực hiện

1. Đồng bộ 15 vai trò vào manifest, scope quyền, Inventory, retention, schema escrow, lịch journal và mô hình ngân sách. Bộ đọc vẫn đọc đúng context lịch sử 21 bước; write authority của mốc mới buộc khớp 15 bước. Các ca lặp polygon/corridor đã được bỏ theo quyết định của người dùng.
2. Tách chuẩn bị cold cut khỏi phần consume trước commit. Packet gắn Budget, PID, thread, source epoch và toàn namespace filesystem, tiêu thụ một lần; sai lệch hoặc quá hạn phải từ chối. Hạn publication vẫn 2 giây.
3. Ghép cả sáu loại driver vào cùng ZIP, bao gồm quan sát AP sau reboot. Kiểm đường inspect chạy trước các receipt chỉ có sau chuyến bay, còn đường thực thi vẫn bắt buộc receipt hợp lệ.
4. Sửa Campaign ghi attempt để dùng cùng bộ xác minh ZIP với Workbench. Mock mở rộng gọi Campaign.create/attempt thật sau admit, ghi/đọc lại attempt rồi đóng escrow và kiểm bước kế.
5. Thống nhất counter theo vai trò với đường continuation. Counter lịch sử và ledger gốc được giữ nguyên, gắn SHA trong lineage; giới hạn nguồn vẫn giữ nguyên. Không sửa native journal hoặc khôi phục quyền cũ. Bộ kiểm vẫn từ chối counter 4.201 khi trần là 4.200.
6. Kiểm chứng bàn giao số dư từ lượt lỗi m5301, không hoàn quỹ. Tám lease / 1.400.832 byte tiếp tục bị cách ly. Producer/controller cũ phải vắng, escrow/registry và các file gốc phải khớp SHA. Không đóng giả hay archive escrow OPEN.

## Hai lượt thực và nguyên nhân dừng

### m5301: Campaign còn giả định candidate dạng thư mục

Candidate `5be822c7…` qua admission, writer handoff, audit consumption, baseline và ledger. Campaign nhận ZIP ở bước nạp nhưng bước kiểm đường dẫn attempt vẫn ép về thư mục `candidates/<digest>`, gây `CAMPAIGN_SELECTED_ATTEMPT_SOURCE_BOUND`. Guardian và emulator chưa được mở ở lượt này. Toàn bộ slot, registry, escrow và capture giữ nguyên.

### m5401: ownership của evidence pack chưa thống nhất giữa producer

Candidate `a83f7c69…` đã qua đường attempt ZIP và khởi chạy Guardian/emulator. Khi Root tạo GuardianClient, phép kiểm danh tính `ps` ghi `query-output.raw` qua MetadataBudget vào `guardian/normal-evidence.pack`. Pack đã do Guardian mở, trong khi object Budget của Root chưa có encoder sở hữu pack. Guard từ chối `MEMBER_NO_REATTACH_OR_UNCERTAIN_REUSE`.

```mermaid
flowchart LR
    R[Root: kiểm danh tính Guardian] --> RA[Budget/encoder riêng của Root]
    G[Guardian: recorder đang sở hữu pack] --> GB[Budget/encoder của Guardian]
    RA -->|writer thứ hai bị từ chối| P[normal-evidence.pack]
    GB -->|writer đang hoạt động| P
```

Đây là lỗi hợp đồng ghi giữa producer/tiến trình, không phải thiếu dung lượng hay vượt hạn freshness. Không được sửa bằng cách bỏ guard, mở encoder thứ hai hoặc coi pack cũ là an toàn để nối tiếp.

Đường đóng lỗi còn ghi nhận:

- `METADATA_CLOSURE_RESERVE_EXHAUSTED:command_receipts` khi Root cố đóng ngoại lệ.
- Closure của Guardian/emulator là failure-only, `exit=-6`, `durablyDrained=false`, `exceptionalPhysicalDisposal=true`. Chưa tách toàn bộ nguyên nhân đồng thời/hậu quả của quá trình đóng.
- Năm PID đã được ghi của controller, Root, Guardian, power helper và emulator đều vắng khi kiểm cuối. Điều này không thay cho normal closure hoặc exit 0.

Capture chính: `evidence/betarc01/reports/beta-sim-integrated02-r2-supervisor.{control,stdout,stderr,terminal}`. Stack đầy đủ được giữ. Bản đọc logical original từ pack nằm tại `planning/beta-sim-integrated02/r2-failure-*.json`, được gắn rõ failure-only. Không dùng chúng để phát hành acceptance.

## Kiểm đã chạy

- Baseline bảo vệ: 13.583 đường dẫn, kiểm SHA/size/mode. Đã phục hồi 57 đường dẫn cần thiết từ byte gốc; không ghi đè. Kiểm cuối xem `final-integrity.json`.
- Prepare/consume: 15 ca sai lệch, PASS.
- Giao dịch revision trước: 13 ca, cùng một ZIP bất biến, PASS. Giữ log lượt harness cũ đã bị lệch draft; không cộng nó vào kết quả cuối.
- Revision cuối: bốn ca có ảnh hưởng trực tiếp, gồm giao dịch bình thường với Campaign ZIP, sai authorization, sửa ledger và producer mất trước khi đóng. PASS bằng component thật và I/O fixture. Có seam đọc base thật; host/Inventory/actor vẫn là fixture.
- Counter: tái hiện từ chối khi đã ở 4.200, kiểm epoch mới tới 4.200 và từ chối 4.201. Dùng hàm tick thật, storage/authority fixture.
- Codec/lifecycle: 31 trạng thái mô hình, không thay cho archive/reboot thật.
- Đủ 15 CLI inspect chạy qua source thật trước actor; supervisor đã kiểm nguồn/SDK và admission trên pool thật.
- Một ca harness từng chạm hạn 60 giây. Lượt đối chứng cùng source chạy riêng đạt trước mốc dump stack 30 giây. Giữ timeout gốc; chưa kết luận nguyên nhân và không dùng lần chạy lại để tuyên bố runtime ổn định.

Các nhóm kiểm khác đơn vị/phạm vi, không cộng thành số chuyến bay hoặc tỷ lệ hoàn thiện sản phẩm. Cùng tác giả triển khai và verify; không có reviewer độc lập.

## Ngân sách và bảo toàn

Người dùng đã duyệt một lần: 15 vai trò, artifact tăng tối đa 320 KiB, tổng chẩn đoán 444 KiB và tối đa ba phiên bản. Mốc đã dùng đủ ba phiên bản, gồm một bản bị từ chối trước actor và hai bản chạy thực. **Không còn vòng sửa tự động trong mốc này.** Không mở slot mới hoặc tăng trần.

Dự toán cuối trước actor: artifact 42.311.680/42.356.736 byte, đã gồm 5 MiB dự phòng; metadata có dự phòng chẩn đoán và supervisor 105.304.064/105.906.176 byte. Đây là forecast, không phải chứng nhận toàn bộ producer đã chạy đủ chuỗi. Guardian 3 MiB và các trần owner vẫn giữ. Các hạn 100/200/250 ms, source/candidate lịch sử, ENDURE, speedup 1, cap 500 ms, fsync trước sensor và sàn đĩa 10 GiB giữ nguyên.

Sau m5401 còn sáu lease mới chưa giải quyết, tổng 884.992 byte, ngoài tám lease 1.400.832 byte đã cách ly trước đó. Cả 14 khoản phải tiếp tục được tính đủ ở kế hoạch tiếp theo. Không lấy lại snapshot m4901 hoặc m5301 làm quỹ chưa chi; dữ liệu ngân sách mới nhất là ledger m5401, vẫn ở FAILURE_DRAIN/OPEN.

Không tự dọn hồ sơ, không archive/reset journal, không commit đường dẫn thiếu thành thay đổi xóa. Không chạy HeraHub, SDK payload thật hoặc ký production.

## Công việc kế tiếp cần chốt

Chốt ownership ghi evidence ở bootstrap và failure drain trước mọi candidate mới. Root phải ghi chứng cứ kiểm danh tính trước khi tin Guardian vào stream riêng, hoặc một writer đã được xác minh phải nhận các publication có receipt. Mỗi pack vật lý chỉ có một owner; Root/Guardian không được tự reattach khi mất encoder. Bảo toàn đầy đủ log, byte/counter và reference để receiver kiểm lại.

Ca chặn phải được đưa vào phép kiểm hai tiến trình thực, dùng đúng MetadataBudget, pack và GuardianClient, chỉ thay actor emulator bằng stub có giới hạn. Phải kiểm cả bootstrap, đóng bình thường, lỗi trước/sau commit, producer mất và pack có sẵn không rõ nguồn. Đồng thời chứng minh đủ quỹ đóng lỗi command_receipts, không chỉ đủ đường bình thường. Sau khi cả chuỗi này đạt ổn định mới chốt phạm vi/vòng sửa tiếp theo, rồi chạy Android và các cổng G1–G4. Không chạy lại m5301 hoặc m5401.

## Giới hạn của phép kiểm trước actor

Bộ mock trước đã kiểm namespace, quyền và đóng ledger nhưng vẫn thay host/Inventory/actor bằng fixture. Nó chưa khởi tạo hai Budget qua hai tiến trình thật cùng dùng một pack. Sau đó việc gọi Campaign thật đã bắt được lỗi path ZIP, nhưng vẫn chưa chạm hợp đồng ownership pack ở GuardianClient. Vì vậy G0 PASS không được nâng thành G1 hoặc beta stable. Mốc sau phải kiểm giao dịch bootstrap đa tiến trình này trước khi phát hành candidate, thay vì tiếp tục chỉ thêm ca mock ở tầng dưới.
