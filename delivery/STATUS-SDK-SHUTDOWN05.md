# SDK shutdown05: code/mock đạt, qualification chưa chạy

Ngày 03/11/2026. Trạng thái: **SOURCE/MOCK PASS; SDK QUALIFICATION NOT RUN; ANDROID–SITL NOT RUN; BETA NOT ACCEPTED**.

## Kết quả và giới hạn

Đã sửa trong runtime cô lập `planning/betarc01/active`, chốt HOLD06. QA độc lập chạy lại 70 kiểm Python, 19 mô hình Node và 8 kiểm biên bổ sung, tất cả đạt. Đây là chứng cứ code/mock, không chứng nhận SDK, hiệu suất hay khả năng bay thực tế.

Chưa mở campaign, chưa freeze candidate mới. Lần kiểm điều kiện nguồn cuối: máy dùng pin 24%, không có AC, dưới ngưỡng khởi chạy 30% gốc. Dung lượng còn 18,433 GiB; preview 180 giây cần 12.663.480.960 byte (11,794 GiB). Prime dung lượng, artifact và metadata đã đạt ở preview. Đây là quan sát trước launch, không phải Guardian admission bên trong một lượt SDK. Theo lựa chọn của anh khi nguồn chưa đạt, chỉ hoàn tất code/mock; m1401, m1402 và G107 vẫn chưa sử dụng.

Vì chưa chạy SDK mới, **chưa chứng minh SIGABRT -6 đã hết**. Yêu cầu actual SDK exit 0 và guardian exit 0 giữ nguyên. Không có nghiệm thu qualification, G1, Android–SITL hay beta mới trong lượt này.

## Chẩn đoán có bằng chứng

Lượt m1301: SDK exit -6 (SIGABRT), guardian exit 1, owner exit 0. Crash report đúng PID cho thấy `std::bad_function_call` trong callback gRPC lúc shutdown. Chưa xác định chính xác lỗi vòng đời callback nội bộ hoặc chứng minh SIGTERM là nguyên nhân.

Lỗi AERIS xác định được: `close_guardian()` không từ chối guardian nonzero, khiến wrapper có thể ghi terminal tích cực chờ nghiệm thu. Cold validator đã từ chối đúng, nên m1301 không được công nhận qualification. Hồ sơ gốc, crash, raw capture và baseline 46 file được giữ nguyên.

## Đã sửa

1. Chỉ đường đóng bình thường chuyển sang một lần `adb -s emulator-5582 emu kill`, sau guest sync, drain endpoint và quiesce inventory. Phải chứng minh pinned ADB/source, Popen PID/argv/start và listener loopback 5582 đúng child đang sống. Không sửa whitelist điều khiển thiết bị.
2. Giữ cửa sổ shutdown 25 giây gốc, command capture 2 giây và health closing checks. Phản hồi đầy đủ của lệnh chỉ là ACK; vẫn phải quan sát actual SDK exit 0. Lỗi, timeout, phản hồi thiếu hoặc sai ownership đều FAIL. TERM/KILL chỉ là disposal sau lỗi, không thể thành normal PASS.
3. Owner giữ đủ EOF và chẩn đoán rồi kiểm guardian0 + SDK0, capture, sync, census và audit gốc. Guardian nonzero truyền thành lỗi, terminal tích cực không còn đạt tới. Trạng thái đã đóng vật lý được cache riêng để không dispose lần nữa khi truyền lỗi.
4. QA phát hiện và tái hiện ca ghép census sau shutdown thành census trước shutdown. HOLD06 thêm đối chiếu thứ tự thời gian có kiểu chặt giữa hàng audit gốc, barrier, sync, shutdown và census. Ca từng được chấp nhận nay bị từ chối. Hồ sơ phát hiện và HOLD05 được giữ nguyên.

Không đổi SDK 37.2.12, graphics/AVD profile, APK, HostHealth hay physics. Đường console là phương án cần đo thực tế tiếp, không phải bằng chứng đã sửa lỗi nội bộ SDK.

## Bảo toàn và guard

Kiểm cuối: 10.798 đường dẫn bảo vệ, 156 source hiện tại, 44 input bổ sung, 322 pins và ba candidate cũ đều khớp size/mode/SHA tại thời điểm kiểm. Candidate cũ vẫn readonly; không sửa ENDURE, bản bàn giao hay lịch sử các lượt lỗi. Không tuyên bố đường dẫn gốc hiện diện liên tục. 98 deletion có sẵn từ trước vẫn không bị restore, stage hoặc xóa thêm.

Giữ HostHealth 100 ms, writer 200 ms, freshness 250 ms, input lease 200 ms, đủ frame/fsync trước sensor, speedup1/cap500ms; 14 owner, future reservation 60.686.336 byte, artifact20MiB, metadata100MiB, disk floor10GiB cộng dự toán/dự phòng, power entry30%/stop20%, mọi cổng PID/source/clock/native/export/video trước ARM. Không build/ký/cài APK, nâng SDK, chạy SITL/emulator mới, retry slot lỗi, tự xóa bằng chứng hay đổi quyền. Không dùng HeraHub/thiết bị thật.

## Bước thực thi còn lại

Khi nguồn/admission thực tế đạt: Root kiểm lại source/HOLD/QA/bảo toàn, đóng gói đúng một candidate mới, dùng m1401 đúng một lần; replay độc lập actual exit0/EOF/sync/census/audit/private TAR. Chỉ sau normal cold acceptance mới chạy m1402; hai boot khác nhau cùng candidate phải đạt trước G1/native và Android–SITL ngắn. Không tự retry, không chạy 10 phút trong phạm vi task này.

## Hồ sơ kiểm chứng

- HOLD06: `planning/betarc01/active/BUILDER-HOLD06.json`, SHA-256 `07cc5ec0ae6ac3edbea413259f8176e9457a2dc12b8b57e7fef2503591c905ac`.
- QA gate: `evidence/betarc01/qa/SHUTDOWN06-INDEPENDENT-GATE01.json`, SHA-256 `0bbadb92c3623f1345ff6077031191c8ae9e3430046c4ee49d69e746a9fbdc38`.
- Toàn bộ output kiểm độc lập: `evidence/betarc01/qa/SHUTDOWN06-INDEPENDENT-QA01.json.gz`.
- Chẩn đoán/crash và nguồn sơ cấp: `ROOT-SHUTDOWN05-DIAGNOSIS01.json`, `ROOT-SHUTDOWN05-PRIMARY-SOURCE01.json` trong cùng thư mục QA.
- Preview/nguồn/bảo toàn: `ROOT-SHUTDOWN05-RESOURCE-RECHECK01.json`, `ROOT-SHUTDOWN05-FINAL-POWER01.json`, `ROOT-SHUTDOWN05-FINAL-PRESERVATION01.json`.
- Helper QA `SHUTDOWN06-review-closed.py` chỉ PREPARED_NOT_USED: đã kiểm parser/help, chưa kiểm hồ sơ SDK mới, không có authority nghiệm thu.

Tài liệu Android chính thức: https://developer.android.com/studio/run/emulator-console . Mã AOSP và bài kiểm thử được ghim commit trong hồ sơ nguồn sơ cấp; chúng là tham chiếu giao thức, không chứng minh binary SDK đang dùng đã hết lỗi.
