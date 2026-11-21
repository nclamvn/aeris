# CAPTURE10

Bản sửa lifecycle capture đã qua mock và được niêm phong trong candidate cô lập. Admission thật từ chối ngân sách Guardian, nên chưa mở emulator, Android hay SITL. Trạng thái toàn mốc: NOT READY cho runtime, code/mock đã kiểm trong phạm vi dưới đây.

## Nguyên nhân và bản sửa

Đã tái hiện trên đường `AndroidDomain17/AndroidDevice.command → MetadataBudget.operation → OnceStore.capture → CapturedOperation → register_failure_producer`, với ledger thật của mock, pipe tiến trình Python thật và đầu ra ADB tổng hợp. Không gọi ADB hoặc thiết bị Android thật.

Bản cũ dừng sau hai lệnh đã dispatch. Tại lần từ chối, object ID trùng bản ghi có weak reference đã chết; lease mới khác lease cũ, và lease cũ đã không còn trong ledger. Registry chỉ giữ weak reference nhưng dùng `id(object)` làm khóa và không retire capture sau khi operation đóng bền vững. Python tái dùng ID gây false positive `FAILURE_RESERVED_NO_REENROLLMENT`. Đây là nguyên nhân đã tái hiện, không chỉ suy đoán từ stack m5901. Không chứng minh từ stack cũ rằng mọi lần lỗi lịch sử đều có cùng nguyên nhân.

Bản sửa giữ strong reference của capture khi còn enrolled, ghi cờ hoàn tất khi capture scope kết thúc bình thường, và retire sau khi operation gốc đã lưu việc release lease thành công. Việc retire kiểm đúng object, source, PID/thread, lease và nonce; capture phải inactive, complete, không pending, không uncertain, không có original bytes chưa tiêu thụ, và DTO counter phải khớp. Chưa lưu được release thì không retire. Không xóa producer hay hoàn lease trong FAILURE_DRAIN.

Giữ guard chống đăng ký lại cùng object hoặc cùng lease. Không đổi rule ghi bytes gốc, ticket, deadline, prefix/SHA, command ACK, dispatch hay cấp quyền. Command có exit lỗi được content reader xử lý bằng xác nhận read-only vẫn giữ ngữ nghĩa operation cũ; không biến exit lỗi thành thành công. Capture của command đó vẫn enrolled và giữ object sống. Thử này khác với FAILURE_DRAIN: lease lỗi toàn cục luôn giữ nguyên, không hoàn quỹ.

## Kiểm chứng

- Đối chứng bản cũ: lỗi ID tái dùng được ghi rõ `sameID=true`, `oldWeakrefDead=true`, `sameLease=false`.
- Bản sửa: 80 lệnh liên tiếp, registry về rỗng, không lease operation bị treo trong chuỗi thành công.
- 12 ca mock đạt và cùng 12 ca được chạy lại từ ZIP đã niêm phong. Đây là 12 tình huống, không cộng thành 24 tình huống độc lập.
- Luồng AndroidDomain17 readiness → content reader dùng command/capture/ledger và reader refs thực, tám command tổng hợp, xác minh original bytes/receipt/SHA và UID/boot UUID. Chưa cài APK hoặc kiểm Android thật.
- Các ca phủ nested cùng lease, nested khác lease, duplicate object/lease, sai thread, old capability sau retire, original chưa publish, exception capture bị bắt, uncertain IO, release-ledger failure và root exit lỗi được xác nhận lại mà không resend.
- Lần sealed test đầu dùng nhầm tên slot của fixture cũ, bị guard từ chối trước tạo ledger. Đã sửa fixture dùng slot khai báo trong config; giữ log `.fixture-slot-failed`, không sửa runtime để bỏ guard.

Verify cùng tác giả, không phải review độc lập. Không dùng mock để tuyên bố Android/SITL đã đạt.

## Đóng gói trong trần hiện có

Candidate `runtime/polygon-capsule.zip`, SHA-256:

`f9d92c2144fb0cda19a15ecf3bd6094780a6f7146d427a30a2472f753ca80e9b`.

Catalogue vẫn 32 delta; ZIP 39.560 byte, dưới 52 KiB. Để thêm `once_store.py` mà không nâng giới hạn catalogue, plan của predecessor được đặt trong chính proof asset đã gắn SHA. Không bỏ nội dung plan: byte canonical khớp plan cũ, sáu khóa và toàn bộ lineage đã kiểm lại. Bản plan trong candidate cũ vẫn nguyên tại chỗ. Bản format probe đầu 33 delta bị từ chối được giữ riêng; không cấp quyền từ probe này.

Tổng artifact 42.352.640 / 42.356.736 byte, gồm dự phòng 5 MiB, còn 4.096 byte ngoài dự phòng. Không nâng trần, không lấy dự phòng hoặc xóa candidate cũ. Không build/ký APK mới.

Proof mới bao gồm m5901: cả 29 lease / 4.079.872 byte giữ nguyên. Xác minh SDK exit 0 cũ là forced failure disposal, không phải normal shutdown. Không archive/reset journal, không khôi phục quyền.

## Admission thật

Qua đúng supervisor SHA-bound, không `--execute`, giữ sáu khóa:

- Source/manifest/pins/closed pipeline contract và lineage đạt.
- Nguồn AC, pin 100%; free 38.963.068.928 byte, required 31.348.255.360 byte.
- Metadata projected 104.587.264 byte, trong trần 105.906.176 byte.
- Blocker duy nhất: `SOURCE_PROFILE_REMAINING_GUARDIAN_AND_ACTIVE_PEAK`.
- Guardian normal các role còn lại 1.507.328 byte + peak 241.664 byte = 1.748.992 byte gross. Trừ đúng 204.800 byte protected holds đã cấp, cần net 1.544.192 byte; ledger còn 1.523.456 byte, thiếu 20.736 byte.

Không tăng trần, giảm forecast hoặc hoàn lease để ép admission. Không publish registry, bàn giao writer, tạo slot m6001, tạo AVD hay chạy Android–SITL. Các slot tiếp theo cũng chưa mở. Disk đủ không thay cho admission toàn pipeline.

## Toàn vẹn và bàn giao

13.583 file được bảo vệ khớp baseline; fingerprint các mốc STORAGE06, LOCK-CONTRACT07, SOURCE-ZIP08 và INVENTORY09 khớp. Bằng chứng m5901, log, ledger, lease lỗi và candidate cũ giữ nguyên SHA/mode. Không sửa ENDURE. Fixture tạm trong checkout đã gỡ; không tạo project copy/venv/dependency hay file ngoài repo trong /tmp. Không commit/push trong tác vụ này.

Có thể tiếp tục từ candidate đã niêm phong sau khi chứng minh đủ ngân sách trong trần hiện có. Công việc còn lại là Guardian whole-lifecycle admission, không phải lỗi capture chưa được tái hiện. Không chạy lại m5901 hay tự mở slot khi blocker này còn tồn tại.

Hồ sơ: `diagnosis.json`, `mock.json`, `sealed-mock.json`, `handoff-readonly.json`, `proof-summary.json`, `release-lock.json`, `admission.stderr`, `admission-screen.json`, `completion.json`. Kiểm chỉ đọc bằng `python3 -B planning/capture10/finalize.py` từ repo root.
