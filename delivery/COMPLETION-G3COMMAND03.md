# G3COMMAND03: sửa ba lỗi tên lớp và replay command core

Ngày 09/11/2026 (ngày hiển thị theo client). **Đã sửa bản cô lập và kiểm replay đạt; Android–SITL chưa chạy vì admission cho bản vá không đạt.**

## Kết quả source và replay

Bản gốc trong candidate `535ff2a631b20d4c6c0943da6513961a17579bfc0791a9b38dab988c1a6b73da` giữ nguyên. File mới `planning/betasimrc02/g3command/android.py` chỉ thay đúng ba token `__name__in(` bằng `__name__ in (` tại các dòng 81,87,102. Không sửa thuật toán, allowlist hay guard khác. Bản mới dài 71.366 byte, SHA256 `7b03ee78af2dca044b9f63c6f5b9fcaeda7d82283ab4bbdc9c0a8e23d15f60df`.

14 kiểm Builder và 14 kiểm QA độc lập đạt. Contractor chạy lại tập 28 kiểm kết hợp, exit0, 4,191 giây. Các lần chạy lặp không được cộng thêm thành số test độc lập.

Replay thực thi chính `AndroidDevice.command`, `_command`, readiness và content reader của bản vá. Các dependency khác lấy từ candidate bất biến đã kiểm SHA; kiểm MRO đảm bảo native/fresh/G3 không kế thừa nhầm AndroidDevice cũ. Lớp Device lồng trong adapter fresh được dựng từ đúng AST class body của source đã pin để kiểm hành vi kế thừa; đây là dựng class cho test, không chạy `run_owned()` hay qualification Android.

Các nhánh được kiểm gồm:

- Wait/boot/UID và raw argv/stdout/stderr/receipt/counter/cleanup qua command core thật.
- AM 11 argument, lifecycle 16 argument và giới hạn argv tương ứng.
- Từ chối install không có quyền ở native17/G3, không mock helper cấp quyền để ép PASS. Ngữ cảnh install dương của fresh là fixture tổng hợp được ghi rõ, không phải quyền cài thật.
- Stderr, nonzero exit, timeout, oversize giữ nguyên lỗi/prefix/receipt; không biến thành ACK hay capture thành công.
- UI quá hạn 200 ms bị chặn trước dispatch; mock budget vẫn cấm real Popen.
- Bản gốc và các biến thể hoàn tác một token tái hiện lỗi trước fake OS dispatch. QA trace xác nhận cả ba vị trí sửa được thực thi.
- Cached class/MRO sai bị từ chối. Gate origin gốc vẫn từ chối dùng overlay này làm candidate chạy thật.

Fixture dùng MetadataBudget/OnceStore/Escrow thật ở chế độ mock, fake OS pipes và namespace/Escrow routing riêng lúc admit fixture. Không mock bỏ command, wait hoặc reader. Không sử dụng slot/escrow thật cho fixture. Các fixture tạm đã dọn; log test và provenance được giữ lại. Đây là chứng cứ replay mô phỏng, không phải dữ liệu gốc của một phiên Android.

## Admission: vì sao chưa mở Android

Máy còn khoảng 52 GiB; không bị chặn bởi thiếu dung lượng host. Trần artifact và dự phòng được giữ nguyên:

| Thành phần | Byte |
|---|---:|
| Artifact thực của 11 pool cũ | 27.234.304 |
| Dự phòng phiên bản giữ nguyên | 6.291.456 |
| Trần artifact | 33.554.432 |
| Phần còn lại sau dự phòng | 28.672 |
| Chỉ object android đã sửa, chưa có trong CAS | 73.728 |
| Vượt tối thiểu chỉ với object này | 45.056 |

Giới hạn còn thiếu trước cả QA seal và namespace. Core QA seal cần tối thiểu 55.901 byte logic; chưa có QA declaration nào với đúng source map đã sửa và graph hiện tại. Vì vậy không có căn cứ dùng đo namespace thực như lượt trước để hy vọng vừa: chỉ object source mới đã vượt ngân sách còn lại. Không đóng gói candidate mới, không tạo profile/campaign thực, không mở emulator/Android/SITL, không xóa candidate/bằng chứng cũ hoặc hạ dự phòng.

Kiểm lại campaign cũ còn từ chối metadata preview với `IPC10_PREVIEW_NO_EXISTING_SLOT` vì m2701 đã tiêu thụ. Đây không phải thiếu RAM/đĩa và không cho phép reset/retry slot lỗi. Chưa có một campaign mới đủ điều kiện chạy. Overlay sửa không phải APK hay candidate có thể cài.

## Bảo toàn

Đối chiếu 199 file source G3READER cũ và 76 file của m2601/m2701: không đổi SHA. Base candidate vẫn load/transitive-check hợp lệ và giữ byte Android gốc. Full historical checker cuối kiểm 68.626 đường dẫn, không có mất/đổi dữ liệu mới, lỗi manifest/link/candidate. Vẫn đúng cache lịch sử chưa tìm được và hai khác biệt tài liệu đã ghi nhận trước; checker gốc vẫn FAIL, companion giữ `INCOMPLETE_KNOWN_GAP` và `STABLE_KNOWN_GAP_ONLY`.

Không sửa ENDURE, source/candidate đóng băng, slot/profile lỗi, guard100/200/250ms, quota, speedup/cap, frame/fsync hay quyền operator. Không tạo chuyến bay hoặc bằng chứng 10 phút/24 giờ. Không có SDK/Android actor trong task này.

## Bước để tiếp tục thực tế

Trước lượt Android mới cần chốt ngân sách/vòng đời artifact phù hợp trong quyền được duyệt, giữ đủ lịch sử và dự phòng đã cam kết. Không giải quyết bằng dọn ổ đĩa khi đĩa vẫn đủ, tạo ngoại lệ im lặng, bỏ QA seal hoặc dùng lại slot lỗi.

Sau khi có ngân sách hợp lệ: ghép patch đã replay vào một campaign có slot/profile mới; kiểm progression admission theo đúng role chưa sử dụng và predecessor đóng hợp lệ, giữ guard từ chối slot tồn tại. Kiểm lại source-reader rehearsal, command conformance, đóng gói/qualification rồi mới SDK cold boots, nativeG1 và SITL ngắn. Chưa thực hiện các bước đó trong nhiệm vụ hiện tại vì admission chưa đạt.

## Hồ sơ

- `planning/betasimrc02/g3command/android.py`: patch cô lập; `overlay.py`, `fixtures.py`, `test_command.py`, `qa/test_command_qa.py`: replay/provenance.
- `evidence/betasim-g3-command/exact-patch.diff`: đúng ba thay đổi.
- `builder/receipt.json`, `builder/provenance01.json`: kiểm Builder và origin/MRO.
- `qa/verification01.json`: QA độc lập, SHA `a3bb320422ee59836a609e273371d44641db067a533698da49866a388b317a2d`.
- `contractor-replay01/`: nguyên command/exit/stdout/stderr của lần kiểm kết hợp.
- `artifact-lower-bound01.json`, `final-admission01.json`: ngân sách và điều kiện từ chối thật.
- `final-verification01.json`: fingerprint bàn giao và trạng thái cuối.

Không commit/push trong task. Không tạo bản sao toàn dự án, không cài dependency, không build Docker. Trạng thái: **READY trong phạm vi source/replay; NOT READY cho Android–SITL**.
