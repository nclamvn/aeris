# LIFECYCLE23: khôi phục58 và kiểm candidate lần đầu

Ngày11/11/2026. **Khôi phục58 đạt; admission trước chạy đạt; candidate đã đóng gói. Cổng cài mới thất bại trước khi tạo AVD. Chưa chạy Android–SITL.** Không tăng trần, sửa source đã khóa hay chạy lại lượt lỗi.

## Khôi phục theo quyền đã cấp

Plan SHA256 `e37663910c6727421daa6b2a7d1fc48ce643dcb56edf99d1f37f433a53f346d8`, đúng58 đích/hash được người dùng duyệt. Đã khôi phục6 dependency bằng bản sao0644 độc lập và52 artifact bằng liên kết0444 tới donor bất biến đã có trong quỹ. Không ghi đè đích, không ghi payload/mode donor, không tạo thêm bản sao project hay build/ký APK.

Contractor kiểm độc lập12/12 ca an toàn trên fixture trong0,040 giây rồi chạy đúng một lần công cụ thực.58/58 file khớp SHA/size/mode; các thay đổi nlink/ctime donor đúng số liên kết do tác vụ tạo. Artifact vẫn33.353.728 byte sau phục hồi, không tăng do nhân bản52 payload.

Đối chiếu12.263 file có sẵn trong21 vùng được ghi nhận đầu lượt: không khác nội dung hoặc mode. Tập đường dẫn chỉ tăng theo các đích được phép tại bước phục hồi. ENDURE và source/candidate cũ không bị sửa byte. Đây không phải tuyên bố mọi tham chiếu lịch sử ENDURE đều hiện diện sau lần dọn host, hoặc các đường dẫn vừa khôi phục đã hiện diện liên tục.

Sau đóng gói, kiểm canonical ID của62 manifest và18.488 tham chiếu source/object: không còn thiếu hoặc lệch SHA trong tập này. Fixture đã được dọn; không để lại file tạm phục hồi, bytecode hoặc cache build mới.

## Admission, mock và đóng gói

- Máy còn khoảng50 GiB; admission yêu cầu35.197.598.080 byte. Nguồn AC100% tại lần kiểm trước; lúc thực hiện nhận Battery Power100%, vẫn đạt guard gốc khởi chạy≥30%, dừng20%. Không giả nguồn AC hoặc hạ guard.
- Kiểm lại22 phương thức source/mock trên source đã khóa:22/22 PASS,59,384 giây. Không phải kiểm Android hay chứng nhận tính năng bay.
- Source seal giữ SHA256 `e4ce9099b033aa9c57e86d6cf1f4780a4155f3d7e8cfee025b6264059a100904`;194 source,18 helper và graph hiện tại đã được kiểm lại.
- APK/archive/identity/protocol nguyên bản đã được đối chiếu. Dùng lại APK development SHA256 `6ead6b3d0173d94a35c77d60748225bf10fb337fc1ed60eee389f1e3c7b8d20f`; không ký mới.
- Candidate mới: `5d4831928aa13d20351619ba470c4f9693e2da38272025b3c1965ecc2851fcdb`.
- Artifact thực sau đóng gói34.152.448 byte, cộng dự phòng6.291.456 =40.443.904 ≤41.943.040 byte. Preview bảo thủ34.189.312 byte cũng vừa dự phòng; candidate thực khớp preview ID.
- Admission theo source, rồi theo đúng package của candidate, đều trả `wholeAdmitted=true`, không blocker. Metadata trước phát capsule:41.656.320 +62.783.488 +143.360 =104.583.168 ≤105.906.176 byte. Không tăng metadata101 MiB, diagnostic1164 KiB, artifact40 MiB hoặc dự phòng6 MiB.

Lần preview đầu của Contractor đọc nhầm tên khóa `projected` thay vì `projectedBytes` và dừng bằng KeyError sau phép preview thuần đọc. Đã sửa riêng lệnh đối chiếu, không sửa source/candidate hoặc chạy actor trong lần đó. Chỉ một candidate được tạo và một lượt supervise thật được mở.

## Lỗi thực tế và nguyên nhân

Đã gọi entry gốc của LIFECYCLE23 ở chế độ supervise cho `fresh-install`, through `corridor`, đúng candidate trên. Tiến trình con PID39098 thoát70 sau6,958430750 giây; supervise thoát1. Lỗi phát sinh trước history handoff, consumption marker, profile creation hay cài APK. Không có slot m4501, release ledger hoặc profile/AVD mới; không mở emulator, Activity, AP hay gửi lệnh bay.

Nguyên nhân đã đối chiếu với source và capsule vừa phát:

| Bên phát/đọc | Mã trạng thái |
| --- | --- |
|entry.py:625, release_plan_h13.py và diagnostic_pack.py|`ROOT_USER_RESUMED_ACTUAL_EXECUTION_SELECTED_COLD_CHAIN_ROLE`|
|control_publications.py:74|`ROOT_USER_RESUMED_ACTUAL_EXECUTION_HOST_QUALIFIED_ONE_FRESH_CASE`|

Reader vẫn kiểm literal cũ. Khi capsule thật xuất hiện, `observe_authority` đặt cả nhóm control của vai trò vào INVALID với `PUBLICATION_TYPED_status`. Cold cut tiếp theo có projected104.595.456 <cap105.906.176 byte nhưng `admitted=false` vì sai hợp đồng, không phải thiếu metadata, RAM hoặc đĩa. Bốn dòng INVALID của host/authorization/handoff/consumed là cùng một nguyên nhân được lan sang nhóm, không phải bốn lỗi độc lập.

Mock đã chứng minh lưu trữ và các nhánh gián đoạn, nhưng chưa bao phủ vòng writer→capsule thật→reader thực trước tiến trình con. Không dùng22 test PASS để gọi đường tích hợp này đã đạt.

## Bằng chứng và việc bảo toàn lượt lỗi

1. `evidence/betasim-g3-life/runtime-lifecycle23/control.pack10`:8192 byte, SHA256 `7c1aef8e579ae5d4f7d9b9767d023822a4254830325b6dd20bb6699e6fd48787`.
2. `evidence/betasim-g3-life/runtime-lifecycle23/raw-arena.bin`:131072 byte, SHA256 `b1faf8b14a5d44c7d38922dfe03182fd731dcbed3bd2f2caf358a71fb5b3e865`.
3. `evidence/betasim-g3-life/runtime-lifecycle23-terminal.json`:941 byte typed wire,4096 byte cấp phát, SHA256 `ef77feb88780a3d49a56a28cb7b512875b0f0916800ea69a4f655590d3bd2365`. Phần mở rộng.json không có nghĩa file này là JSON thuần.

Đã decode độc lập control và terminal, đối chiếu cùng original result. Raw stderr1559 byte khớp SHA256 `a327e4d86ab5de556406c884e4f282b597df4b33583f3269385dd59646425b49`; stdout0 byte; `originalCaptureComplete=true`. Counts đã nhận, đã ghi bền vững và SHA trùng nhau. Sparse length131072 không bị gọi là số byte quan sát.

Tổng chẩn đoán hiện đúng1.191.936/1.191.936 byte theo guard, giữ đủ arena/control/terminal. Không hoàn quỹ, xóa log, sửa capsule, reset journal, sửa candidate, retry fresh hoặc chạy tiếp SDK/G1/AUTO. PID39098 đã không còn; không quan sát emulator/ArduCopter chạy. Tại kiểm cuối,12.263 file đầu lượt vẫn nguyên nội dung/mode, ngoài các58 đích được phục hồi đúng phép và các original mới của lượt này.

## Trạng thái và bước sửa đúng

**RESTORE58 READY; CANDIDATE PACKAGED; ANDROID–SITL NOT READY.** SDK cold pair, native G1, archive, polygon/corridor và10 phút đều NOT RUN. HostHealth100 ms, writer200 ms, freshness250 ms và các guard khác giữ nguyên, không tuyên bố chúng đã được nghiệm thu live trong lượt bị chặn trước actor này.

Bước sửa đúng là một hợp đồng status chung cho bộ phát, reader đối chiếu và kiểm quyền trong bản dẫn xuất mới. Kiểm bằng dữ liệu capsule do chính publisher thật tạo qua reader thật, gồm từng giai đoạn chưa phát/đã phát/chưa consume/đã consume và dữ liệu sai. Không chấp nhận cả hai status như fallback, không sửa capsule lịch sử hay nới admission. Chỉ sau kiểm này mới xem xét candidate/slot mới; giữ nguyên candidate và lượt lỗi hiện tại.

## Hồ sơ phục hồi và chuẩn bị

Thư mục `planning/betasimrc02/lifecycle23-admission-recheck-20261111/` giữ nguyên RESULT ban đầu và Plan, bổ sung:

- `TIP-RESTORE58.md`, `restore58.py`, `test_restore58.py`, `preflight.json`.
- `restore58-attempt01/authorization.json`, `preflight.json`, `rows.jsonl`, `result.json`, `independent-verification.json`, `candidate-reference-verification.json`.
- `preservation-before58.json`, `candidate-qa-gate.json`, `candidate-allocation-preview.json`, `candidate-packaged.json`.

Không commit/push trong tác vụ này.
