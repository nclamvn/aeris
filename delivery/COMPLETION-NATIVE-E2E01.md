# NATIVE-E2E01: PARTIAL / NOT READY

Cập nhật 2026-11-17T14:05:09+07:00.

Mục tiêu mở cockpit native và nghiệm thu nhiệm vụ/video/payload/review/SAF chưa đạt.
Không đánh dấu DONE, không chứng nhận beta và không thay bằng browser mock.

## Phần đã có bằng chứng

- Contract tái xác nhận host đã được anh Lâm cho phép. Đã xác minh nguồn/bằng
  chứng, UUID volume và boot hiện tại, mã SHA, inode và all-fork allocation.
  Không giả mã filesystem cũ. Không khẳng định UUID volume lịch sử chưa được ghi.
- Đã đi qua admission thật, bàn giao writer thật và khởi động emulator theo đúng
  candidate, SDK và profile. Lượt m6801 và m7001 đều giữ đầy đủ capture và disposal.
- Tối ưu kiểm writer bằng chỉ mục AST và cache ràng buộc toàn bộ SHA đầu vào.
  357 entry đối chiếu bằng từng byte/field; không loại writer. Mẫu đo: 2,26 giây
  trước, 0,96 giây lần đầu mới, khoảng 14 ms khi đầu vào vẫn khớp SHA. Đây không
  phải kết quả FPS hay độ trễ điều khiển của sản phẩm.
- Candidate `e23325f97829dc4905fce3f7f60d4a6b20fcb32083ea1b9e0367f3e3afa85e69`,
  APK development `6ead6b3d0173d94a35c77d60748225bf10fb337fc1ed60eee389f1e3c7b8d20f`.
  Không build/ký APK mới, không ký production.
- Các kiểm có scope rõ cho nguồn ZIP, sáu khóa, journal/capture, receiver, cold
  reader, guard 100 ms, namespace thực tế, APK byte SHA và các đầu vào sai đã đạt.
  Một agent thực hiện tuần tự; không tuyên bố QA độc lập hay chứng nhận sản phẩm.

## Hai lượt runtime thực tế

| Lượt | Kết quả gốc | Credit |
|---|---|---|
| m6801 | FRESH_INSTALL_EXACT_CANDIDATE_APK_PATH | SDK đã mở, dừng trước install/Activity |
| m7001 | APK không tồn tại ở đường dẫn dưới candidates/<software-SHA>/native.apk | Dừng trước install/Activity |

Nguyên nhân thực của lượt hai: `WorkbenchRuntime.candidate` là thư mục source nền
để tương thích; `WorkbenchRuntime.candidate_archive` mới là ZIP thực thi. Kiểm mock
trước đó dùng một owner tự dựng với candidate là ZIP nên không bắt được sai lệch.
Đây là thiếu sót của cách kiểm trước, không phải guard pin/đĩa hay giới hạn 100 ms.

Bản sửa code/mock đúng ở `planning/native-e2e01/owner-contract-repair/` dùng
`candidate_archive` cho nhánh ZIP. Phép kiểm mới khởi tạo chính WorkbenchRuntime
với candidate đã niêm phong, tái hiện đường dẫn sai, rồi cho constructor và bộ đọc
APK thật kiểm đường dẫn đúng cùng byte gốc. Không enter owner context, không tạo
budget, không mở Guardian và không thay đổi SHA bằng chứng của m7001.

Bản sửa này CHƯA được tích hợp vào một candidate mới hoặc kiểm Android lại.
Không có Activity/ProductHost UI được nghiệm thu, không có native UI screenshot
được giả lập, không có nhiệm vụ AUTO, video/payload đồng thời, review/SAF hay lượt
10 phút được công nhận trong milestone này. SDK exit 0 trong disposal không phải
credit cold-boot qualification.

## Bảo toàn và ngân sách

- Bộ bảo vệ: 13,583 đường dẫn, thiếu 0, sai SHA 0.
  Chỉ nói về bộ được kiểm này; không suy rộng thành toàn bộ Git sạch.
- ENDURE và logical byte của source/candidate cũ giữ nguyên. Các giao dịch nén
  metadata trước đó giữ SHA/mode/mtime và có hồ sơ commit/rollback riêng.
- 40 lease trước và 5 lease chưa giải phóng từ m7001 được giữ nguyên. Không hoàn
  quỹ, không tự archive/reset, không tự khôi phục quyền, không chạy lại slot lỗi.
- Tất cả producer được quan sát ở hồ sơ đóng cuối: 92291:ABSENT, 92318:ABSENT, 92411:ABSENT, 92424:ABSENT, 92463:ABSENT.
- Artifact thực tế gồm dự phòng: 42,356,736/42,356,736
  byte. Dự phòng 5 MiB vẫn giữ, phần chưa cấp phát còn 0 byte. Không nâng trần.
- Metadata 101 MiB, HostHealth 100 ms, writer 200 ms, freshness 250 ms, inventory
  2 giây, guard nguồn/đĩa, đủ frame, fsync trước sensor, speedup 1/cap 500 ms giữ
  nguyên. Không bỏ guard để mở UI.

## Điểm dừng và bước tiếp

Dừng campaign tại lỗi startup đã ghi, không tiêu thêm slot/candidate chỉ để đổi
trạng thái ready. Việc tiếp theo phải là một sửa hợp đồng thống nhất, gồm:

1. CandidateHandle tách rõ ZIP thực thi, source nền tương thích, APK thực và spec;
   tất cả sáu driver dùng cùng adapter. Kiểm bằng chính owner/runtime thực tế.
2. Một registry thế hệ lỗi và footprint có kiểm chứng để chuyển owner, sáu khóa,
   counters và quarantine theo dữ liệu, không thêm một nhánh code cho từng lỗi.
3. Chứng minh lại toàn ngân sách candidate + bằng chứng + dự phòng trước đóng
   gói. Hiện không có chỗ cho successor trong trần đã giữ; không đề nghị tăng lẻ
   vài KiB, không tiêu dự phòng hay bỏ dữ liệu lịch sử để ép chạy.
4. Sau khi ba điều kiện trên đạt mới mở một fresh slot: install/genesis, hai cold
   boot exit 0, native UI và short SITL; chỉ sau đó mới xét 10 phút.

## Bằng chứng chính

- `planning/native-e2e01/final-integrity-and-disposal.json`
- `planning/native-e2e01/final-artifact-budget.json`
- `planning/native-e2e01/owner-contract-repair/actual-owner-mock.json`
- `planning/native-e2e01r4/admission-specfix.stdout`
- `planning/native-e2e01r4/release-lock-specfix.json`
- `planning/native-e2e01r4/product-manifest-specfix.json`
- `evidence/betarc01/m6801/reports/owner-terminal.json`
- `evidence/betarc01/m7001/reports/owner-terminal.json`
- `evidence/betarc01/reports/native-e2e01r4-supervisor.terminal`

Không có project copy hay venv ngoài repo. Các fixture tạm của phép kiểm đã dọn.
Không chạy Docker/build mới; không xóa cache, volume, dữ liệu hay ứng dụng khác.
Không commit/push vì lượt yêu cầu này không yêu cầu thao tác Git đó.
