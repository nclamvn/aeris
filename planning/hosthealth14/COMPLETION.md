# HOSTHEALTH14: source/mock đạt, qualification NOT READY

Đã sửa lỗi giữ vòng tham chiếu trong bộ quét allocation của Inventory. Hàm đệ
quy giữ callback cùng dữ liệu của lượt quét đã kết thúc, khiến Python gom một
lượng lớn đối tượng trong cùng đợt GC. Bản sửa giải phóng tham chiếu bằng
`finally`, giữ nguyên phép đọc stat, kiểm đường dẫn, deadline và đóng descriptor.
Không sửa source/candidate lịch sử và không thay đổi chính sách GC runtime.

## Chứng cứ và phạm vi kết luận

| Kiểm chứng | Kết quả |
|---|---|
| Replay m6201 | Client gửi nhanh; server bắt đầu sau kết nối 124,32 ms, khi client đã thất bại |
| Đối chứng hai tiến trình trước sửa | 4 timeout; 3 trùng GC 469,56 ms, thu gom 143.527 đối tượng |
| Kiểm giữ callback | Trước sửa còn giữ khi tắt GC trong test; sau sửa giải phóng ngay |
| So toàn bộ inventory trên file thật | Kết quả, bộ đếm vật lý/logical và membership bằng nhau |
| Lượt đầu sau sửa, tải host cao | Vẫn lỗi timing, giữ nguyên báo cáo FAIL |
| Lượt sau sửa có đo thêm | 384 IPC đạt, 6/6 inventory đạt; IPC lớn nhất 9,70 ms, GC lớn nhất 9,02 ms |
| Guard client trên source đã niêm phong | 7 ca đạt: ranh giới 100 ms, quá hạn, nonce, source, stale, PID và cấm mock cấp quyền |
| Walker trên source đã niêm phong | 6 nhóm đạt: dữ liệu bằng nhau, giải phóng callback, lỗi visitor/deadline/symlink/missing và đóng fd |
| Hồi quy capture | 12 test đạt |
| Phạm vi, ngân sách và codec | 15 nhóm đạt, 6 vai trò, 13 trạng thái escrow, 24 nghĩa vụ quyền |
| Receiver / CLI | 4 ca giao dịch mock và 6 ca từ chối ngoài phạm vi đạt |
| Storage transaction | 5 ca commit/rollback/sai byte đạt |

Lượt m6201 cũ không ghi GC nên không thể khẳng định hồi tố GC là nguyên nhân
duy nhất của lỗi đó. Thử nghiệm mới chứng minh cơ chế gây trễ và việc sửa vòng
tham chiếu. Chênh lệch tải host giữa các cohort được giữ trong báo cáo; các lượt
FAIL không bị loại khỏi kết quả. Đây chưa phải chứng nhận ổn định trên Android.

Phương án đóng băng heap GC được thử nhưng không giải quyết gốc và đã loại.
`guardian_gc.py`, `test_ipc_gc.py`, `ipc-gc-*.json` chỉ là hồ sơ thử nghiệm, không
nằm trong candidate mới. Chi tiết quyết định tại [ADR.md](ADR.md).

## Candidate và ngân sách

Candidate cô lập: `runtime/polygon-capsule.zip`.

SHA-256: `3f95b917e41cf0d267d4e6ccda3f795de0cfdd8670fafd9a7144892ee2ba0067`.

ZIP 43.685 byte logical, 32 delta. Tổng artifact kể cả dự phòng:
42.307.584 / 42.356.736 byte, dư 49.152 byte. Dự phòng vẫn đủ 5 MiB.
Không tăng trần artifact, metadata hay chẩn đoán.

Hai manifest cũ được nén trong suốt theo transaction đã kiểm, tiết kiệm 106.496
byte vật lý. Byte đọc, SHA, mode và mtime giữ nguyên; inode và cờ nén filesystem
thay đổi. Không xóa candidate, log hay hoàn quỹ lease lỗi.

Đã kiểm bàn giao chỉ đọc dưới sáu khóa thật, xác minh ledger/escrow/registry,
capture và producer của m6201. Giữ đủ 35 lease lỗi, 4.941.826 byte, hoàn quỹ 0.
Codec đọc được escrow sáu vai trò cũ để kiểm lịch sử; quyền khởi chạy chỉ thuộc
sáu vai trò mới, thứ tự và slot mới đã khóa trong candidate.

## Admission và qualification thực tế

Screen admission đạt với 24.920.535.040 byte trống. Bắt đầu qualification
`fresh-install` qua supervisor và launcher thật. Trước khi publish registry và
chuyển quyền writer, lần recheck từ chối `POLYGON_CURRENT_DISK`.

Yêu cầu của stage vẫn là 23.115.535.360 byte (khoảng 21,53 GiB). Số free chính
xác tại lần từ chối không có trong log gốc; không dùng mẫu đọc sau đó để thay
thế. Toàn bộ stdout/stderr và terminal EOF đã giữ, Root exit 1. Root và controller
đã được kiểm không còn chạy.

- Chỉ host/authorization receipts được phát hành, registry writer chưa tạo.
- Slot m6301 và profile AVD mới chưa tạo; SDK, Android, AP và SITL chưa mở.
- Không có lượt retry, ký APK hay thay guard. Cả sáu vai trò chưa được nghiệm thu.
- Chưa có kết luận HostHealth đã ổn định trên Android–SITL, chưa đạt beta stable.

Log gốc ở `evidence/betarc01/reports/hosthealth14-supervisor.*`.
Đối chiếu cuối ở [integrity.json](integrity.json): 13.583 file bảo vệ, fingerprint
các mốc trước và 43 file chứng cứ m6201 đã kiểm, không đổi byte lịch sử/ENDURE.

Bước tiếp theo là admission mới khi dung lượng đáp ứng ngân sách stage ổn định,
đồng thời kiểm trạng thái receipts đã phát hành. Không dùng lại quyền hoặc slot
của lượt bị từ chối, không tự giảm guard để tiếp tục. Sau đó mới có thể kiểm SDK,
hai cold boot, native và AUTO polygon theo đúng các cổng đã chốt.

## Tái kiểm mock

Chạy từ gốc repo bằng Python `-B`, `PYTHONDONTWRITEBYTECODE=1`:

```
python3 -B planning/hosthealth14/test_sealed_walk.py
python3 -B planning/hosthealth14/test_sealed_guards.py
python3 -B planning/hosthealth14/test_scope.py
python3 -B planning/hosthealth14/test_cold_sealed.py
python3 -B planning/hosthealth14/test_receiver_transaction.py
```

Không chạy lại `compact.py`, `build.py`, `screen.py` hoặc `run_role.py` như test
lặp: đây là các transaction/lượt đã dùng, có giữ hồ sơ. Scratch của các mock đã
được xóa bằng `TemporaryDirectory`; không tạo bản sao dự án hoặc cache build.
Thực hiện theo vai Contractor, Builder rồi Verify trong một agent; không tuyên
bố đây là QA độc lập.
