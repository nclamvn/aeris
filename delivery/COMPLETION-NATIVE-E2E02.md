# NATIVE-E2E02: APK path integration

Trạng thái: bản sửa đã tích hợp, niêm phong và qua kiểm bộ đọc thật. Admission toàn chuỗi chưa đạt; chưa chạy Android–SITL.

## Kết quả đã kiểm

WorkbenchRuntime giữ thư mục nguồn tương thích trong `candidate`, còn ZIP thực thi nằm trong `candidate_archive`. Cả bộ cho phép lệnh cài đặt và Contract kiểm APK nay cùng lấy đường dẫn từ `candidate_archive.parent / digest / native.apk`. Nhánh candidate dạng thư mục vẫn dùng đường dẫn cũ phù hợp với loại đó.

Candidate kế nhiệm:

- ZIP: `planning/native-e2e02/runtime/polygon-capsule.zip`
- SHA-256: `557965382eb930487daae8b3732043cc0b2e43431dab79792ae8581b17868522`
- APK development được tái sử dụng đúng byte, SHA `6ead6b3d0173d94a35c77d60748225bf10fb337fc1ed60eee389f1e3c7b8d20f`; không ký hoặc build APK mới.

QA độc lập chạy trong Python mới, qua ZIP đã niêm phong: khởi tạo WorkbenchRuntime thật, đọc APK bằng Contract thật, kiểm transport chấp nhận đúng đường dẫn và từ chối đường dẫn cũ hoặc cài lặp. Kiểm profile bằng `avd_gate.rehearse` và cả sáu chương trình driver qua đường `--inspect` thực tế đã đạt. Đây là kiểm chỉ đọc, không phải nghiệm thu Android hay chuyến bay. Các trường chứng thư/boot của ca constructor và đầu vào không dispatch của ca inspect được ghi rõ là dữ liệu thử trong báo cáo.

## Ngân sách và bảo toàn

Một giao dịch nén không mất dữ liệu cho đúng hai alias QA receipt tiết kiệm 36.864 byte. SHA, byte logic, mode và mtime giữ nguyên; inode/flags vật lý thay đổi có chủ đích. Lượt đầu rollback vì kiểm sai phần staging tạm; hồ sơ rollback được giữ lại. Lượt sau tính đầy đủ các inode tạm trong quỹ staging 2 MiB hiện có và commit thành công.

Artifact mới chiếm thực tế 28.672 byte. Tổng theo guard, gồm đủ dự phòng 5 MiB và phụ phí bảo thủ 4 KiB kế thừa, là 42.352.640 / 42.356.736 byte, còn 4.096 byte. Không tăng trần và không dùng dự phòng.

Kiểm độc lập 13.583 file bảo vệ: 0 thiếu, 0 thay đổi byte/SHA/mode. Candidate cũ, ENDURE, log và 45 lease chưa chắc chắn, tổng 6.563.842 byte, được giữ; hoàn quỹ 0 byte. Hai slot lỗi m6801/m7001 vẫn là metadata hiện hành, không được chuyển thành lịch sử để giảm phí.

## Chặn admission còn lại

| `child_output` đồng thời cho polygon | Byte |
| --- | ---: |
| AP và backend | 2.080.768 |
| Console emulator SDK | 528.384 |
| Cần có | 2.609.152 |
| Hiện khả dụng sau khi giữ lease lỗi | 2.080.768 |
| Thiếu | 528.384 |

Đây là quỹ con của pipeline, không phải dung lượng đĩa host hoặc quỹ artifact. `raw_retention.retain` hiện chỉ sao chép console sau khi đã chứng minh đóng bình thường và không hoàn quỹ; nó không cấp vốn cho console trước khi mở SDK.

Không tạo C0, registry, slot, AVD hoặc Activity cho candidate này. Chưa chạy SDK qualification, nhiệm vụ SITL hay lượt 10 phút. Guard HostHealth 100 ms, writer 200 ms, freshness 250 ms, inventory 2 giây, đủ frame, fsync trước sensor, speedup 1 và cap 500 ms được giữ.

Bước tiếp cần giải quyết hợp đồng cấp phát và đóng console SDK đang sống, với capture đầy đủ và ngân sách chứng minh trước actor. Không tiếp tục mở lượt lỗi hoặc tăng trần nhỏ giọt để vượt chặn này.

## Bằng chứng và công cụ

- `planning/native-e2e02/release-lock.json`: SHA, pins, guard và trạng thái niêm phong không cấp quyền actor.
- `planning/native-e2e02/ADMISSION.md`: phân tích chặn và phạm vi.
- `planning/native-e2e02-qa/sealed-consumers-result.json`: kiểm tám nhóm bộ đọc trên ZIP thật, gồm sáu driver.
- `planning/native-e2e02-qa/sealed-funding-result.json`: kiểm ngân sách trên ZIP thật dưới sáu khóa thật, xác nhận từ chối polygon trước actor.
- `planning/native-e2e02-qa/READONLY-ATTEMPTS.json`: giữ lần từ chối thiếu source context và lỗi đường dẫn Node của harness QA đã sửa; không coi là thành công runtime.
- `planning/native-e2e02-qa/storage-post-independent.json`: kiểm alias và baseline sau commit.
- `planning/native-e2e02-budget/final-sealed-budget.json`: tính all-forks, candidate cũ, dự phòng và phụ phí kế thừa.
- `planning/native-e2e02-budget/committed-storage.json`: giao dịch storage và các checkpoint.

Không commit/push trong tác vụ này. Không tạo bản sao dự án hoặc scratch ngoài repository.
