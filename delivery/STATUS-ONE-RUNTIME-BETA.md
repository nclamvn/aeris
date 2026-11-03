# AERIS: một runtime hợp nhất, chưa đạt beta

Ngày 03/11/2026. Nhánh phát triển: `integration/beta-sim`. Trạng thái: **NOT READY**. Đây là hồ sơ kết quả và điểm dừng của lượt triển khai, không phải nghiệm thu sản phẩm hay chứng nhận bay thật.

## Kết quả có thể giữ lại

Đã hợp nhất source vận hành vào `planning/betarc01/active`, với một CLI `root.py`, một kế hoạch vai trò hữu hạn và một runbook. Các sửa tiếp theo thực hiện trong khu vực này; các cây H10–H13 và candidate đã đóng giữ nguyên. Không tạo thêm một cây runtime cho mỗi bản vá.

Hành trình cùng một case được chia thành chuẩn bị nhiệm vụ khi chưa arm → mở publisher sau checkpoint đã commit → video sẵn sàng trước ARM → điều khiển bay → cấp quyền payload và thao tác → review/restart/SAF. Chuẩn bị nhiệm vụ vẫn gồm compile, preflight, cấp quyền, upload/readback có ghi dữ liệu; không gọi đây là thao tác chỉ đọc. Quyền payload phải thực sự tồn tại trước khi thử thu hồi do lỗi. Các marker và diễn giải cold bổ sung chỉ phục vụ chẩn đoán, không cấp quyền hay thay thế bằng chứng gốc.

Đã giữ 18 vai trò hữu hạn, khôi phục observation AP-only riêng sau reboot, tách nhận diện thư mục lịch sử khỏi quyền chạy case, và bổ sung đo wall/thread CPU từng đoạn Root.check bằng ring cố định trong bộ nhớ. Ngân sách metadata/raw/export của case vẫn theo scope gốc; 11 pool artifact vẫn tính chung. Lịch sử được kê khai riêng, không nhận tín dụng dung lượng.

Source HOLD02 có 155 file, 319 pin sản phẩm và 269 writer site. Đã kiểm 84 phương thức Python, 19 kịch bản model Node đầy đủ và 6 kịch bản policy payload; QA độc lập kiểm thêm các ranh giới tích hợp và từ chối. Đây là bằng chứng source/mock, không chứng minh Android, video hay bay liên tục đã đạt. Không build hoặc ký APK mới. Candidate `8ab57d3a8ab128a6745172e0d0a741e545e721f2b2bb5c4211bcfbe67521092c` được tạo một lần, dùng lại đúng APK development đã chọn.

## Lượt thực tế và lỗi đang chặn

SDK cold-boot đầu tiên m1101 đã chạy đúng một lần và dừng sau 47,111 giây do HostHealth timeout. Lỗi xảy ra trước ANDROID_READY, Activity và ArduPilot; không gửi lệnh bay. Không có TAR trạng thái private mới, vì vậy không khẳng định dữ liệu private sau abort đã được đối chiếu đầy đủ. Snapshot m1001 là quan sát bình thường gần nhất của lịch sử, không được dùng thay qualification của candidate mới.

Raw phía client/server khớp sequence 244, nonce và byte request. Client nhận 0 byte. Server gửi phản hồi ở khoảng 125,667 ms, vượt deadline 100 ms. Các khoảng đo chính: gửi request đến accept trả về 48,688 ms; đoạn lấy peer PID 60,069 ms; nhận/phân tích request 16,590 ms nhưng CPU chỉ 0,117 ms. Kiểm sức khỏe máy chỉ khoảng 0,076 ms. Không có scan inventory hay truy vấn nguồn điện trực tiếp chồng lên exchange lỗi. Có mẫu statvfs/math chồng thời gian, nhưng không đủ để quy nguyên nhân cho filesystem, GIL hoặc một ứng dụng cụ thể. Thời gian CPU riêng đoạn peer PID và trace scheduler chưa có: nguyên nhân hệ điều hành/GIL/kernel còn **UNKNOWN**.

Tất cả tiến trình thuộc lượt đã dừng và các cổng đã đóng. Thoát emulator mã 0 trong disposal không biến lượt này thành PASS. Không tái dùng slot m1101 và không chạy m1102 khi prerequisite chưa đạt.

| Cổng cùng candidate | Kết quả hiện tại |
| --- | --- |
| Hai SDK cold boot bình thường | Boot đầu FAIL; boot hai NOT RUN |
| G1 hai native session, seal/export/đóng bình thường | NOT RUN |
| Polygon và corridor cùng video/payload/review/SAF | NOT RUN |
| Mất link, AP reboot, native restart và thu hồi quyền | NOT RUN |
| Tích hợp ≥600 giây bay liên tục | NOT RUN |

## Phương án đã bác bỏ

Đã thử đối chứng Unix socket gốc và prototype giữ kết nối: 400 request mock, cùng typed fixture, cùng kiểm PID mỗi request và timer 100 ms. Chỉ giảm trung vị khoảng 0,040 ms; tail không cải thiện nhất quán. Đây là socket cùng một tiến trình với health giả lập, không phải Guardian khác tiến trình cùng Android boot, nên không chứng minh sửa được lỗi thực.

Phản ví dụ độc lập quan trọng hơn số đo tốc độ: khi recorder phía server lỗi, bản gốc từ chối nhưng prototype vẫn có thể trả DTO được client chấp nhận. Finalizer của inner client cũng chưa tự khóa đúng sau lỗi. Cả hai phương án đều từ chối cùng fault chờ 50+60 ms. Kết luận **REJECT PRODUCTION**; không đưa prototype vào candidate, không tiếp tục mở rộng giao thức này. Giữ toàn bộ script, raw scalar và hồ sơ lần harness lỗi để tránh lặp phương án yếu.

## Guard, bảo toàn và điểm tiếp tục

Giữ HostHealth 100 ms, writer 200 ms, freshness 250 ms, lease 200 ms, đủ frame, fsync trước sensor, speedup 1/cap 500 ms. Giữ 14 owner và future reservation 60.686.336 byte; artifact 20 MiB/metadata 100 MiB; 8 journal trực tiếp và maintenance có kiểm chứng; sàn đĩa 10 GiB cộng reserve/forecast gốc; toàn bộ guard nguồn, PID, clock, native/export và video trước ARM. Không tự archive/delete hay khôi phục quyền.

Kiểm cuối tại một thời điểm: 10.732 đường dẫn baseline khớp SHA/size/mode, source H10–H13 và active HOLD02/candidate giữ nguyên; bốn gói bàn giao private và hai workspace bàn giao không đổi. Không viết lại ENDURE. 98 đường dẫn đã bị xóa trước lượt này vẫn được giữ đúng trạng thái ban đầu, không phục hồi hoặc stage chúng. Đây không phải khẳng định mọi đường dẫn đã hiện diện liên tục trong lịch sử.

Sau khi anh nói sẽ giảm tải và dọn thêm, đã quan sát lại 30 giây: AC 100%, trống tối thiểu 14,156 GiB; load 1 phút khoảng 29,37–32,78 trên host 10 core. Ngân sách gốc cho lượt dài là 15.122.186.880 byte, khoảng 14,084 GiB, nên khoảng trống quan sát chỉ hơn rất ít và chưa chứng minh ổn định dưới tải Android. Load không được biến thành guard số mới và cũng không phải bằng chứng nguyên nhân; đây là lý do không chọn một lượt thử lặp chưa thay đổi điều kiện.

Bước tiếp hợp lý: xác minh điều kiện host đã thay đổi thực sự, rồi khai báo một phép qualification đối chứng hữu hạn với trace riêng đoạn peer PID/scheduler nếu cần. Không sửa thuật toán chỉ từ tương quan; không lặp slot lỗi, mở lách prerequisite, tăng timeout hoặc gọi mock là beta. Nếu source hoặc kế hoạch case phải đổi, sửa trong cùng active area, giữ candidate cũ, QA lại và tạo candidate bất biến mới trước runtime. Chỉ sau SDK/G1 và lượt ngắn thực sự đạt mới tiến đến 10 phút, video/payload và fault/persistence đầy đủ. Mục tiêu này còn đang mở.

## Hồ sơ kiểm chứng

Các đường dẫn dưới đây tính từ gốc repository:

- TIP: `planning/betarc01/TIP-ONE-RUNTIME-BETA.json`; runbook: `planning/betarc01/active/RUNBOOK.md`.
- QA source/mock: `evidence/betarc01/qa/ONE-RUNTIME-INDEPENDENT-GATE02.json`.
- Lỗi thực và raw refs: `evidence/betarc01/qa/ONE-RUNTIME-M1101-CAUSAL01.json`; baseline đóng: `evidence/betarc01/M1101-CLOSED-BASELINE01.json.gz`.
- Đối chứng và phản ví dụ: `planning/betarc01/active/experiments/RESULT01.json`; `evidence/betarc01/qa/ONE-RUNTIME-CHANNEL-QA01.json`.
- Host: `evidence/betarc01/qa/ROOT-ACTIVE-HOST-RECHECK01.json`.
- Bảo toàn: `evidence/betarc01/qa/ROOT-ONE-RUNTIME-FINAL-PRESERVATION01.json`; `evidence/betarc01/qa/ROOT-ONE-RUNTIME-HISTORICAL-SOURCES01.json`.

Không còn fixture của experiment, dependency hoặc thư mục scratch mới cần giữ. Không xóa dữ liệu người dùng. Đã bỏ riêng thư mục bằng chứng rỗng do Root tạo nhầm sau khi chuyển nguyên byte bản ghi sang đường dẫn được phép; sự việc nằm trong `ROOT-ONE-RUNTIME-RECORD-LOCATION01.json`. Chưa commit/push ở lượt này.
