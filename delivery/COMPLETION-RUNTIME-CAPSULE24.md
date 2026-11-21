# CAPSULE24: thống nhất phát–đọc capsule trước slot mới

Ngày11/11/2026. **Đã hoàn tất sửa source và kiểm hợp đồng qua publisher/file/reader thật trong fixture host. Chưa tạo candidate, profile hay slot mới; chưa chạy Android–SITL.**

## Kết quả sản phẩm

Một builder/validator chung trong `control_publications.py` sở hữu toàn schema authorization: format, version, status, candidate/role/slot/plan SHA, cờ user-resumed/no-retry/no-restoration và hostQualificationRef. Cả bốn điểm gọi thật đều dùng hợp đồng này:

1. Supervisor tạo và phát host/capsule qua `supervisor_publish_control` và publisher no-replace hiện có.
2. Observer metadata đối chiếu capsule qua cùng validator, rồi kiểm liên kết tới original host.
3. `release_plan_h13.require_execution` dùng cùng validator và giữ các cổng candidate/role/host/hash/slot gốc.
4. Reader chẩn đoán `_intent_original` dùng cùng validator và tiếp tục đối chiếu intent/argv/source/original SHA.

Status chuẩn chỉ còn một literal trong code active. Không thêm fallback nhận status cũ, không sửa capsule hoặc source của lượt LIFECYCLE23 bị lỗi. Một document hợp lệ chỉ là DATA; việc phát/đọc nó không tự cấp quyền Android hay bay.

## Kiểm qua đường thật

Contractor chạy lại một suite gồm **30 phương thức riêng biệt:30/30 PASS,51,291 giây**. Gồm22 kiểm lifecycle kế thừa,3 kiểm Builder và5 kiểm QA độc lập mới; không cộng các lần chạy lặp vào số này.

- Tái hiện lỗi cũ bằng đúng host/capsule LIFECYCLE23 được giữ lại. Reader cũ trả bốn dòng INVALID cùng nguyên nhân `PUBLICATION_TYPED_status`. Capsule gốc SHA256 `107677c46bf3b067e120ebe2adda7e4752d9e830ba95a285c485561411a60418` không bị đổi. Schema mới đọc được document này dưới đúng danh tính lịch sử để phân tích, nhưng từ chối khi dùng nó cho candidate/slot/plan mới.
- Test gọi chính publisher mà supervisor production sử dụng. Publisher ghi file và fsync; reader mở original và kiểm canonical bytes/SHA. Không tự viết một capsule “đúng” thay cho bộ phát trong ca nghiệm thu vòng ghi–đọc.
- Bao phủ chưa phát, chỉ có host sau gián đoạn, host+authorization, handoff trước consume, consumed marker và observation closed dạng DATA. Required mask0/3/7/15 giữ đúng: dữ liệu tương lai chưa phát là UNPUBLISHED và còn hold; thiếu dữ liệu bắt buộc hoặc dữ liệu sai là INVALID.
- `Inventory/read_cut` thật chạy trước và sau phát capsule. Sau phát, current tăng8192 byte và future giảm đúng8192 byte; total không đổi, không còn lỗi status cũ. Không dùng stub trả PASS cho observer, claim hoặc admission.
- Ca âm từ chối status cũ/không biết, int thay bool, trường thừa/thiếu, sai candidate/role/slot/plan/source/ref SHA/length/path, thiếu host, symlink, sửa marker và PID không khớp.
- `H._Session` thực tạo handoff/consume qua publisher thực. Consume lại, sai tiến trình, marker đã sửa và không có session hiện tại đều bị từ chối. Đọc lại một original hợp lệ vẫn được phép; chống dùng lại quyền nằm ở session/producer/consume/slot, không ở việc cấm đọc file lần thứ hai.

Ranh giới phép kiểm: thư mục namespace, danh tính C0 và eligibility/OS inputs trong fixture là DATA tổng hợp; không phải candidate được phát hành hoặc chứng cứ SDK/native. Các bộ ghi/đọc, kiểm kiểu, original SHA, observer, session marker, Inventory/cold-cut và arithmetic đều là code thật. Phần observer `completed=1` trong fixture là kiểm DATA, không thay cho xác minh closed owner của runtime.

## Nguồn đã khóa và bảo toàn

Source mới nằm tại `planning/betasimrc02/runtime-capsule24`:194 file runtime,18 helper,381 pin,306 điểm ghi,14 owner. Không tạo module kiến trúc mới; schema chung dùng module có sẵn. Mọi SHA source/helper/pin/recipe/document đã được kiểm lại sau seal.

Manifest SHA256:

`66ecba823c38600555ff32f7d5c6c5e8be1dd3fac718925e1f5858c63d481aad`

Đối chiếu12.574 file đầu lượt trong22 vùng bảo vệ: không khác nội dung, mode hoặc tập đường dẫn. Gồm source LIFECYCLE23, candidate5d483192…, capsule/control/raw/terminal lỗi và các vùng ENDURE đã ghi nhận. Không tuyên bố mọi nguồn lịch sử ngoài tập này đều đầy đủ hoặc đã hiện diện liên tục.

Giữ nguyên metadata101 MiB, diagnostic1164 KiB, artifact40 MiB với6 MiB dự phòng, HostHealth100 ms, writer200 ms, freshness250 ms, speedup1/catchup500 ms, mọi owner/counter/raw/terminal/power/disk guard. Contractor đối chiếu7 nhóm hằng/owner maps và21 role metadata với LIFECYCLE23, không thay đổi. Profile contract29b giữ nguyên. Fixture đã dọn, hooks/signals/stdio/session đã được trả lại; không để bytecode, build cache, dependency hay scratch project mới.

## Admission thật và giới hạn

Một lần audit SOURCE_ONLY thực trên source cuối trả exit2:

| Miền | Quan sát |
| --- | --- |
|Metadata current + future|41.807.872 +62.783.488 =104.591.360 /105.906.176 byte|
|Artifact + dự phòng|34.152.448 +6.291.456 ≤41.943.040 byte|
|Đĩa tại audit|53.887.819.776 ≥35.197.598.080 byte|
|Chẩn đoán|1.191.936 byte đã giữ, bằng trần; lượt mới cần143.360 byte future|

Cổng tổng hợp báo `metadataSourceInventoryAdmitted` và `DIAGNOSTIC_OR_SOURCE_CUT_REFUSED`; flag metadata ở đây đã kết hợp điều kiện diagnostic, không có nghĩa phép cộng metadata vượt cap. `metadataInventoryFailure=null`. Nguyên nhân tài nguyên đã biết là quỹ diagnostic đầy sau lượt lỗi cũ, không phải lỗi status cũ còn tồn tại. Không hoàn quỹ, bỏ bằng chứng, mở pool khác, tăng trần hay cố mở slot mới.

Trạng thái: **hợp đồng/code/mock READY trong phạm vi trên; runtime mới NOT ADMITTED**. Không tạo candidate, AVD, authority capsule production hoặc slot thật; không ký APK hay chạy Android/SITL. Chưa có chứng cứ beta stable hoặc bay thật từ tác vụ này. Phương án ngân sách/retention toàn chiến dịch phải được giải quyết minh bạch trước lượt live tiếp theo, không xin tăng nhỏ giọt từ một lỗi cục bộ.

## Hồ sơ kiểm tra

- `planning/betasimrc02/runtime-capsule24/source-manifest.json`.
- `planning/betasimrc02/runtime-capsule24/qa/test_capsule_builder.py`, `test_capsule_independent.py` và22 kiểm kế thừa.
- `planning/betasimrc02/capsule24-verification/preservation-before.json`, `final-verification.json`.
- Audit nguyên văn: `planning/betasimrc02/capsule24-verification/admission24.json`, SHA256 `720765deaa83f657d5c32dd7b4af39eef1cdb25121bb8aa4928b4748ba455490`, kèm provenance.
- Phạm vi và quyết định: `delivery/TIP-RUNTIME-CAPSULE24.md`, `docs/ADR-RUNTIME-CAPSULE24.md`.

Không commit/push trong tác vụ này. Không chạy lại assembler `--seal` hoặc sửa các original của lượt lỗi để mở admission.
