# ADMISSION04: đã chạy SDK, cổng shutdown chưa đạt

Ngày 03/11/2026. Nhánh `integration/beta-sim`. **NOT READY cho qualification SDK và Android–SITL ngắn.** Admission tài nguyên đã đạt và m1301 đã chạy đúng một lần. Bằng chứng shutdown SDK thất bại nên m1302, G1 và SITL chưa được chạy.

## Kết quả thực tế

Sau khi anh dọn dung lượng, resource preview ghi nhận khoảng 23,7 GiB trống; priming bằng guard đĩa gốc trong 15 giây đạt. Metadata, artifact, nguồn điện theo entry 30%/stop 20% và các cổng đều đạt. Không thêm điều kiện bắt buộc AC.

QA độc lập kiểm lại 10.752 đường dẫn bảo vệ trước actor: source HOLD04, các pin, dữ liệu lịch sử và hai candidate cũ khớp baseline. Đã tạo đúng một candidate bất biến từ HOLD04 đã qua QA:

`6935602b7cd67f54e4baf5ce861c4b5e0a98479d8c4e501ad166fde137de3e68`

Artifact union 17.121.280 byte, dưới trần 20 MiB. Giữ nguyên 155 source, 321 pin và APK development eed4/c4 đã chọn; không build/ký/cài APK mới hoặc sửa source.

M1301 chạy 82,343 giây. Guardian ghi nguyên giá trị quyết định startup từ chính phép kiểm gốc:

| Trường | Giá trị |
| --- | ---: |
| actualFreeBytes | 24.472.387.584 |
| requiredFreeBytes | 12.663.480.960 |
| admitted | true |
| selectedSeconds | 180 |
| status | STARTUP_ADMITTED |
| additionalFreeQueries của capture | 0 |

Bản ghi trong admission/closure/phase đúng ngữ cảnh candidate. Nó phản ánh startup đã đạt, không đổi thành refusal khi một lỗi shutdown xảy ra sau đó. Đây là bằng chứng thực tế đầu tiên của bản sửa capture, không chỉ mock.

Cold replay độc lập xác nhận 24 command đọc theo harness đều exit 0, không mở Activity hoặc gửi request STATUS/điều khiển của ứng dụng. Đã quan sát boot UUID `62446cf7-407a-45a5-b35d-81760ad3c714`, đọc/export được TAR của 83 file và 9 thư mục. Byte, mode, UID/GID và bảng dữ liệu khớp snapshot trước; TAR SHA là `3e08bb8f8c23296c5ef6f6f576523b5b293f9d857478c3463cf1fdcfe7adfceb`.

Đây là snapshot đã chụp trước shutdown. Không khẳng định trạng thái AVD sau abort đã được nghiệm thu qua boot tiếp theo. `guestSyncH4` có exit 0 và capture rỗng đúng contract; đó là barrier đã quan sát, không là chứng nhận storage hay thay thế điều kiện SDK phải đóng bình thường.

## Lỗi đang chặn

SDK emulator thoát mã **-6 (SIGABRT)** khi đóng; Guardian ghi `SDK_EXIT_NONZERO_NOT_NORMAL_CLOSURE:-6`, Guardian process exit 1. Owner wrapper trả 0 và ghi trạng thái chờ cold review, nhưng đó không phải qualification. Bộ kiểm source `_normal_closure` đã từ chối đúng tại `NATIVE17_H13_PRIOR_GUARDIAN_NORMAL`.

Crash report macOS của đúng PID SDK 48592 được giữ nguyên byte trong QA, SHA `6dd8404152c9c78d8839f9932cc106d35ea9675e81e7877d6f6e6168f252933a`, 163.400 byte. Faulting thread đi qua `std::__throw_bad_function_call`, `grpc::internal::CallbackWithSuccessTag::Proceed` và gRPC thread pool trước `abort()`.

Stack xác nhận cơ chế abort ở callback gRPC trên đường shutdown. Nó chưa xác định tại sao callback không hợp lệ; không quy cho GPU, source AERIS, Guardian 100 ms hoặc một ứng dụng khác. Thời điểm gửi signal stop cũng chưa được ghi độc lập để khẳng định toàn bộ chuỗi nhân quả. Không thay SDK artifact, thử thêm cách stop, hoặc đổi -6 thành exit bình thường trong lượt này.

Không ghi nhận lỗi RPC 100 ms ở m1301. Client trace có counter 731 exchange, không có recorded failure; counter lớn nhất của exchange hoàn tất là 19,282 ms tại sequence 380. Raw của sequence đó đã bị ghi vòng nên không phân rã được toàn bộ thời gian. Tám cặp cuối được đối chiếu nonce/raw/source/PID và C-row; đây không phải full raw của cả 731 exchange. Không kết luận lỗi 100 ms cũ đã được sửa hoặc hiệu suất Beta đã đạt.

## Cổng và bước tiếp theo

| Cổng | Kết quả |
| --- | --- |
| Admission và capture đúng free/required/admitted | PASS thực tế m1301 |
| Đọc cold data/83-file TAR trước shutdown | PASS trong phạm vi snapshot |
| Đóng SDK bình thường, exit 0 | FAIL, SDK -6 |
| Qualification SDK cùng candidate | NOT QUALIFIED |
| m1302, native G1, Android–SITL ngắn | NOT RUN, prerequisite đang chặn |
| Beta hoặc vận hành Hera thật | Chưa nghiệm thu |

Cần điều tra/sửa đường shutdown SDK theo crash gRPC đã thu được và giữ yêu cầu exit 0, rồi qualification lại theo một kế hoạch được kiểm. Không chạy lại slot m1301 hoặc dùng phần dữ liệu đã đọc thành công để lách điều kiện đóng bình thường. Lượt này không sửa source, không nới guard, không mở thêm epoch hoặc chạy retry.

## Bảo toàn

Đã xác nhận toàn bộ năm PID thuộc lượt vắng mặt và các cổng 5582/5583/8895/8896 đóng. M1301 được lưu thành baseline bất biến 46 file, SHA `e35b8486ba1f66387fa7aadf17c54ca9decbe24d22c8898962b92ec5c805105e`. M1302 vẫn chưa sử dụng và bị prerequisite chặn đúng.

Kiểm cuối 10.798 đường dẫn, source HOLD04/33 additional/321 pin và ba candidate bất biến: PASS tại thời điểm kiểm. ENDURE không được viết lại. Không khẳng định đường dẫn hiện diện liên tục trong lịch sử hoặc dữ liệu AVD sau abort đã được kiểm lại. Giữ nguyên 98 file đã thiếu từ trước; HEAD vẫn `30afe0e`. Không thay repo bàn giao, không commit/push hoặc ký production trong lượt này.

Giữ HostHealth 100 ms, writer 200 ms, freshness input 250 ms, lease 200 ms, frame/fsync, speedup 1/cap 500 ms và toàn bộ quota/PID/source/clock/native/export/video/nguồn/đĩa. Guard input/flight chưa được kiểm trên SITL vì chưa tới bước đó. Không tạo dependency/scratch ngoài repo hoặc xóa dữ liệu. Bản crash và log gốc được giữ làm bằng chứng.

Các hồ sơ chính, tính từ repository:

- `evidence/betarc01/qa/ROOT-ADMISSION04-RESOURCE-RECHECK03.json`
- `evidence/betarc01/qa/ADMISSION04-RENEWED-ENTRY-QA01.json`
- `evidence/betarc01/qa/ROOT-ADMISSION04-FROZEN-CANDIDATE01.json`
- `evidence/betarc01/ROOT-LAUNCH-M1301.json`, `.stdout.txt`, `.stderr.txt`
- `evidence/betarc01/m1301/guardian/closure.json`, `phase-timing.json`, `console.txt`
- `evidence/betarc01/qa/ADMISSION04-M1301-COLD01.json`
- `evidence/betarc01/M1301-CLOSED-BASELINE01.json.gz`
- `evidence/betarc01/qa/ROOT-ADMISSION04-M1301-CRASH01.json`
- `evidence/betarc01/qa/ROOT-ADMISSION04-SDK-RENEWAL-FINAL-PRESERVATION01.json`
