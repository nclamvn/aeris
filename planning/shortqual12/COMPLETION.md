# SHORTQUAL12

Source và mock của qualification sáu bước đã triển khai. Chưa hoàn tất qualification runtime: cổng dung lượng artifact trước đóng gói từ chối. Không phát hành candidate, APK hay permit mới, chưa chạy Android–SITL. Không gọi đây là beta hoàn chỉnh.

## Phạm vi và quyền

Chuỗi duy nhất, đúng thứ tự:

1. fresh-install: cài mới/genesis và kiểm TAR, registry, chưa mở Activity trái phép.
2. sdk-first: cold boot SDK thứ nhất, đóng bình thường exit 0.
3. sdk-second: cold boot SDK thứ hai, đóng bình thường exit 0.
4. native-gate: khảo sát → preflight → Fly mock → review trên APK development đã có.
5. unused-maintenance: archive có kiểm chứng hai journal unused đúng kế hoạch. Không xóa byte, không archive journal lỗi hoặc khôi phục quyền.
6. polygon: AUTO polygon 180 giây trên Android–SITL sau các cổng trước đạt.

Không bao gồm corridor, link-loss, AP reboot, native restart, retry, 10 phút hoặc full beta G0–G4. Không tự mở rộng phạm vi sau bước 6.

Source overlay tại `source/` buộc config và polygon execution-role reader chỉ chấp nhận sáu vai trò với scope `SHORT_NATIVE_SITL_QUALIFICATION_V1`. Control publication context gắn đúng cặp role/slot, catalogue có 24 nghĩa vụ control; codec hỗ trợ 13 trạng thái active/closed của chuỗi sáu bước. Giữ decoder 15/21 bước lịch sử để xác minh bằng chứng cũ, không cấp quyền thực thi các vai trò đó. API `require_funded_execution_role` dùng guard membership thực của runtime, không dựa vào một danh sách mô tả chỉ để hiển thị.

Resource model tính future ledger/control file theo số vai trò được khai báo và kiểm nguồn, không nhân ngân sách cũ 15 bước. Các trần owner, counter, metadata, đóng lỗi, frame/fsync, speedup/cap500ms, HostHealth100ms, writer200ms, freshness250ms, inventory2s, nguồn và đĩa vẫn giữ nguyên.

Source chưa được chọn bởi một candidate đã niêm phong. Các thay đổi này chưa áp dụng vào APK/candidate cũ. Launcher/Guardian/Node/backend trên một bundle đã ký SHA và Android thật vẫn cần nghiệm thu sau khi có package hợp lệ; không dùng mock hoặc source code có mặt để tuyên bố đã tích hợp hết.

## Mock và chứng minh nguồn tiền

`mock.json` ghi kiểm qua các hàm config/role/permission/assessor/codec thật của source overlay, với ranh giới mock rõ, không cấp authority:

- Phủ các role ngoài phạm vi, tên giả/repair/forensic và thiếu permit.
- Kiểm thứ tự đúng, từ chối sai thứ tự, scope bị đổi, thêm bước và freshness bị nới.
- 13 round-trip escrow active/closed, Context và Catalogue control sáu bước, từ chối catalogue publication 7 bước.
- Sáu phép đánh giá vector owner theo phần chuỗi còn lại, dùng cùng số dư và 29 lease lỗi; không ghi thêm tiền, không hoàn quỹ.

Guardian net cần 536.576 byte, hiện có 1.523.456 byte: dư 986.880 byte trong phạm vi sáu bước. Bảng normal role 15 bước lịch sử và guard profile cũ không bị hạ để ép kết quả. Chỉ workload được phép chạy đã thu hẹp theo yêu cầu mới.

Đây là chứng minh phần ngân sách owner và cấu trúc source/control, không phải chứng nhận đủ mọi tài nguyên hoặc hành trình native đã chạy. Kiểm mẫu source overlay cùng tác giả, không có review độc lập.

## Cổng trước đóng gói

`prepackage-admission.json` được tính từ Inventory/allocated-artifact reader hiện hữu dưới sáu khóa thật, giữ toàn bộ artifact cũ và dự phòng:

| Đại lượng | Byte |
|---|---:|
| Artifact cũ + dự phòng 5 MiB | 42.352.640 |
| Trần artifact hiện hành | 42.356.736 |
| Headroom ngoài dự phòng | 4.096 |
| Bootstrap draft | 20.480 |
| ZIP draft, allocation upper bound | 40.960 |
| Tổng tăng theo draft | 61.440 |
| Thiếu so với draft | 57.344 |

Bản nháp được nén và băm hoàn toàn trong RAM, không ghi ZIP/loader thành artifact mới. ZIP nháp khoảng 39,5 KiB, delta catalogue vẫn 32 mục và giới hạn logical ZIP vẫn 52 KiB. Nó chưa được nạp qua loader niêm phong hoặc kiểm retention checker cuối cùng nên chưa là candidate hợp lệ. Kích thước có thể thay đổi khi hoàn thiện tích hợp; ngay phần bootstrap đã lớn hơn headroom 4 KiB. Không lấy kích thước nháp làm chứng nhận runtime.

Kết quả: `PREPACKAGE_ADMISSION_REFUSED_ARTIFACT`. Chưa có supervisor admission cho candidate mới vì chưa có package đủ điều kiện. Không chạy lại supervisor của bản cũ rồi gọi đó là nghiệm thu source mới.

## Thử giảm lưu trữ trong trần

Đã kiểm thêm phương án nén APFS trong suốt trên source/CAS readonly, với kiểm SHA, mode, mtime, closed alias set, staging và headroom. Các probe tạo bản nén riêng trong checkout; không đổi original. Tool chọn cả source nhỏ hơn 16 KiB để tìm khả năng tạo khoản tiết kiệm đầu tiên; trần staging/đĩa/runtime không đổi. Không có transaction nào đủ điều kiện áp dụng:

- Một inode nén mới tối thiểu phải tính cả resource fork và metadata theo `artifact_storage.charged_bytes` hiện hành, không chỉ `stat.st_blocks`.
- Các alias set đã kiểm cần thêm tối thiểu lớn hơn 4 KiB trong giai đoạn thay thế. Probe không tiết kiệm hoặc không vừa headroom bị từ chối trước apply.
- Không thay cách tính charge, không mượn dự phòng, không bỏ metadata xattr hoặc chuyển artifact ra ngoài quota để tạo credit giả.

Tiết kiệm thực áp dụng: 0 byte. Mọi scratch probe đã gỡ. Không sửa inode/flag/byte/mode của original. `storage-first-no-change.json` và `storage-result.json` giữ kết quả hai phương án; không có archive/xóa bằng chứng.

## Trạng thái nghiệm thu và điểm dừng

| Cổng | Trạng thái |
|---|---|
| Scope và quyền ở source overlay | Implemented, mock kiểm âm/dương đạt |
| Guardian cùng 29 lease lỗi | Đủ cho phạm vi sáu bước, không refund |
| Cấu trúc escrow/control | Mock đạt |
| Dung lượng artifact trước đóng gói | REFUSED |
| Bundle niêm phong, manifest/pins/launcher thực | NOT_CHECKED |
| Admission supervisor source mới | NOT_CHECKED, chưa đủ điều kiện đóng gói |
| Hai cold boot/native/Android–SITL | NOT_CHECKED |
| Beta đầy đủ | Không thuộc phạm vi, không tuyên bố đạt |

Không phát sinh lượt runtime lỗi hay lease mới. Không đổi ENDURE/candidate cũ; giữ nguyên 29 lease / 4.079.872 byte. Không build, ký APK, chạy emulator, Docker hoặc gửi lệnh bay; không commit/push.

Bước còn thiếu là một phương án đóng gói/lưu trữ thực sự vừa artifact cap hiện tại, chứng minh cả allocation tạm và bản cuối. Scope mới đã sửa được bài toán Guardian, nhưng không tự giải phóng artifact. Không tự tăng trần hoặc tiêu dự phòng 5 MiB. Cho đến khi có phương án lưu trữ được kiểm chứng, mốc này vẫn NOT READY, không mở vòng runtime tiếp theo.

Hồ sơ chính: `TIP-ADR.md`, `source/`, `mock.json`, `package_plan.py`, `prepackage-admission.json`, `storage-result.json`, `integrity.json`. Chạy kiểm chỉ đọc `python3 -B planning/shortqual12/verify.py` từ repo root. Không rerun source/storage builders hoặc gọi chúng như lệnh cài Android.
