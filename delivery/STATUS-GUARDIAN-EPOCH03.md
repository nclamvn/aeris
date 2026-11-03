# AERIS: kiểm lại Guardian và admission, EPOCH03

Ngày 03/11/2026. Nhánh `integration/beta-sim`. **NOT READY cho Android–SITL và Beta 10 phút.** Source đo đã qua QA; lượt thực tế mới bị guard dung lượng từ chối trước khi emulator khởi động. Lỗi RPC 100 ms cũ vẫn chưa được đo lại dưới tải Android.

## Đã triển khai và kiểm

Đã kiểm nguồn AC, tải máy, dự toán metadata/artifact/đĩa và priming đĩa 15 giây bằng đúng source guard gốc. Dự toán tài nguyên ban đầu đạt cho cả lượt ngắn và dài; sau đó dung lượng biến động làm lượt dài không còn đạt. Resource preview không được dùng thay SDK/G1 hay admission sống trong Guardian.

Một phép đo thành phần chạy client/server ở hai tiến trình thật, dùng đúng kênh Unix ephemeral gốc và kiểm PID/nonce/source/schema/timer gốc, nhưng health là fixture mock có nhãn rõ. Trong 20,380 giây, 355/355 RPC đạt. Server C-wrapper lớn nhất 3,318 ms; client C-wrapper lớn nhất 0,315 ms. Một khoảng outer-peer 4,232 ms nằm chủ yếu trước C entry, khoảng 4,210 ms. Counter exchange hoàn tất lớn nhất là 38,575 ms, nhưng raw exchange đó đã bị ghi vòng; không có đủ các stage để phân rã toàn bộ khoảng này. Không tái hiện 100 ms và không chứng nhận host từ phép đo ngắn này.

Đã bổ sung đo C-wrapper có giới hạn vào cùng khu vực source `planning/betarc01/active`, không tạo cây runtime mới. Hook chỉ quan sát đúng socket/thread hiện tại, giữ lời gọi peer PID thật mỗi request, không cache PID, không đổi giao thức hoặc timeout. Clock/CPU được giữ trong bộ nhớ; ghi/serialize chỉ ở cold export. Giữ đủ 28 hàng chẩn đoán gốc; hàng C chỉ được thêm khi còn chỗ, nếu không phải ghi rõ không giữ được phép đo. Có đối chiếu với khoảng peer gốc, kiểm thứ tự đúng một C call/return hoặc exception, khôi phục profiler và giữ lỗi vận hành gốc. Trace v3 và hai profile lịch sử v2 được kiểm riêng, không fallback tùy ý hay ghép dữ liệu mới vào candidate cũ.

51 phương thức Python và 19 kịch bản Node đạt ở cả Builder và QA độc lập. Các kiểm gồm lỗi profiler/cleanup, clock/thread, đủ 28 hàng kể cả fallback send, lời gọi C trùng, định dạng legacy và đối chiếu prerequisite thật. Không tính lại các kết quả cũ thành kiểm mới: bộ integration 32 phương thức riêng của HOLD02 chưa được nghiệm thu cho EPOCH03; hướng dẫn hiện tại nằm trong `EPOCH03-NOTE.md`.

HOLD03 có 155 file source, 320 pin sản phẩm, 269 writer site, 14 owner và future reservation 60.686.336 byte. Toàn bộ 319 pin cũ giữ nguyên; chỉ thêm baseline m1101 đã đóng vào lịch sử. Giữ HOLD02 và chín preimage, không viết lại source/candidate cũ. Candidate mới được tạo đúng một lần:

`dd134837b3ee28b5ede333038fdb0c0e7118221b530b1be9d5eb69824ffe2304`

Artifact union thực tế 16.699.392 byte, dưới trần 20 MiB. Dùng lại đúng APK development `eed4ba7851897af3fb57cd29005a84df41e39a5d97b5ae510baf02321ddc5c17`; không build, ký hay cài APK mới. Bản này phục vụ đo nguyên nhân, chưa chứng minh sửa hiệu suất.

## Lượt m1201: admission bị từ chối

Đợt qualification mới có hai slot nguồn hữu hạn m1201/m1202; không tái dùng hoặc đổi kết luận m1101. Trước launch, priming 15 giây, preview, AC, cổng và replay prerequisite m1001 đều đạt. Prerequisite m1001 vẫn chỉ là measurement lịch sử, không được nâng thành qualification.

Đã chạy m1201 đúng một lần. Lượt đóng lỗi sau 11,481 giây, full stdout/stderr và EOF được giữ. Nguyên nhân bên trong Guardian là `EMULATOR_EXACT_SELECTED_CASE_BUDGET`: phép kiểm ngân sách 180 giây không còn đạt. Guardian chưa tạo endpoint; emulator, Activity, HostHealth RPC/C tracing, ArduPilot và mọi lệnh bay đều chưa bắt đầu.

Bằng chứng đĩa gốc gần lỗi:

| Mốc so với lỗi Guardian | Dung lượng trống |
| --- | ---: |
| Khoảng 2,15 giây trước | 12.700.090.368 byte |
| Khoảng 1,15 giây trước | 12.729.004.032 byte |
| Mẫu kết thúc khoảng 0,140 giây trước | 12.586.909.696 byte |
| Ngân sách gốc của lượt 180 giây | 12.663.480.960 byte |

Giữa hai mẫu cuối, dung lượng giảm 142.094.336 byte trong khoảng một giây. Mẫu sát lỗi thấp hơn ngân sách 76.571.264 byte, khoảng 73 MiB. Đây là chứng cứ gần thời điểm kiểm, không phải bản ghi chính xác của cùng lệnh đọc bên trong phép so sánh: giá trị `b/free` nội tại chưa được lưu. Source/argv xác nhận đúng 180 giây và cùng policy, không có bằng chứng chọn sai duration hay import sai policy.

Các allocation AVD/Docker được theo dõi không tăng. Swap đang dùng 4.081.778.688 byte và không đổi trong ba mẫu này; không quy sự giảm dung lượng cụ thể cho swap. Các write delta quan sát được cũng không giải thích toàn bộ biến động. Tiến trình gây giảm còn UNKNOWN. Không tự đóng ứng dụng hoặc xóa dữ liệu của anh.

Đây là từ chối admission trước actor, không phải phép đo mới về chất lượng RPC. m1202 đang bị prerequisite chặn đúng vì m1201 không có cold boot thành công. Không chạy lại m1201, tạo thêm epoch hay đi tắt qua SDK/G1 để mở SITL.

## Trạng thái nghiệm thu và điều còn thiếu

| Phần | Kết quả |
| --- | --- |
| Source/mock và quan sát C-wrapper có giới hạn | PASS trong phạm vi đã kiểm |
| Xác định nguyên nhân sâu của lỗi RPC 100 ms m1101 | UNKNOWN, chưa tái hiện dưới Android boot |
| SDK pair mới cùng candidate | m1201 admission FAIL; m1202 NOT RUN |
| Android–SITL ngắn | NOT RUN, chưa đủ prerequisite |
| Tích hợp 10 phút, video/payload, fault/restart | NOT RUN; admission dài cũng chưa đạt tại lần kiểm cuối của Builder |
| Beta stable hoặc điều khiển Hera thật | Chưa nghiệm thu |

Bước tiếp có căn cứ là ổn định điều kiện host trước một phép qualification mới, đồng thời bổ sung đúng giá trị free/required/admitted và timestamp của chính phép so sánh đang từ chối vào hồ sơ lỗi hiện có. Đây mới là đề xuất quan sát nhỏ, chưa sửa thêm source hoặc tạo candidate khác. Không có chứng cứ để tối ưu syscall, cache PID, tăng timeout hay tuyên bố đã chữa Guardian từ lượt này. Cần giải quyết việc admission thay đổi giữa preview và bootstrap trước khi tiếp tục thử rộng; không đóng gói lặp chỉ để tìm một lần may mắn đạt.

## Guard và bảo toàn

Giữ HostHealth 100 ms, writer 200 ms, freshness input 250 ms, lease 200 ms; đủ frame/fsync trước sensor, speedup 1/cap 500 ms; journal/authority/clock/PID/source/video/export và các guard nguồn/đĩa. Giữ artifact 20 MiB, metadata 100 MiB, sàn đĩa 10 GiB cộng reserve và forecast gốc. Không nới guard hoặc chạy lệnh bay. Các guard flight/input chưa được kiểm sống trong lượt m1201 vì chưa tới actor.

QA độc lập xác nhận owner/Guardian đã dừng và các cổng đóng; lưu baseline 20 file của m1201. Kiểm cuối đối chiếu 10.752 đường dẫn baseline, hai candidate cũ/mới và source/HOLD/pins/preimages: không sai khác ngoài phần active source đã được cho phép và lưu preimage. ENDURE không bị viết lại. Đây là bảo toàn tại thời điểm kiểm, không là khẳng định mọi đường dẫn đã hiện diện liên tục. Giữ nguyên 98 đường dẫn đã thiếu từ trước, không phục hồi/stage chúng. HEAD hai workspace bàn giao và HEAD gốc không đổi; chưa commit/push trong lượt này.

Không tạo scratch/dependency ngoài repo. Fixture thử đã đóng; giữ script/raw/report làm bằng chứng. Một fixture phụ có lỗi harness được bảo lưu, không được đổi thành PASS hoặc dùng làm lý do chạy lại phép đo 355 RPC.

## Các hồ sơ chính

Các đường dẫn tính từ repository `/Users/os/Downloads/AI technique/aeris`:

- Hợp đồng: `planning/betarc01/ACTIVE-GUARDIAN-SDK-EPOCH03.json`; source HOLD: `planning/betarc01/active/BUILDER-HOLD03.json`; ghi chú hiện tại: `planning/betarc01/active/EPOCH03-NOTE.md`.
- QA source/mock: `evidence/betarc01/qa/EPOCH03-INDEPENDENT-GATE01.json` và `EPOCH03-INDEPENDENT-QA01.json.gz`.
- Component mock: `planning/betarc01/active/experiments/guardian-diag/RESULT01.json`; QA raw: `evidence/betarc01/qa/GUARDIAN-DIAG02-RAW-QA.json`.
- Admission/priming trước launch: `evidence/betarc01/qa/ROOT-EPOCH03-M1201-PRELAUNCH01.json`.
- Lượt thực: `evidence/betarc01/ROOT-LAUNCH-M1201.json`, `.stdout.txt`, `.stderr.txt` và `m1201/guardian/closure.json`.
- Cold QA/baseline: `evidence/betarc01/qa/EPOCH03-M1201-COLD01.json`; `evidence/betarc01/M1201-CLOSED-BASELINE01.json.gz`.
- Bảo toàn: `evidence/betarc01/qa/ROOT-GUARDIAN-EPOCH03-FINAL-PRESERVATION01.json`.
