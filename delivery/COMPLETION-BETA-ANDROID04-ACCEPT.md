# BETA-ANDROID04: độ trễ server accept

Ngày 07/11/2026. **PARTIAL: code/mock và cold boot đầu đạt; cold boot thứ hai đang bị chặn bởi nguồn điện. Chưa nghiệm thu G1 hoặc beta.**

## Đã chẩn đoán và sửa gì

Trace gốc m2202 cho thấy client kết nối, gửi truy vấn và kiểm đúng peer trong khoảng 0,29 ms, nhưng server bắt đầu phục vụ muộn khoảng 115,79 ms. Không có response được chấp nhận. Các bản ghi inventory gần đó không trùng cửa sổ lỗi; chưa chứng minh nguyên nhân lịch sử là GIL, metadata scan hay host scheduler.

Kiểm native trên máy hiện tại phát hiện cấu hình không phù hợp cho đường phản hồi 100 ms: luồng chính ở USER_INTERACTIVE (33), còn các luồng Python mới tạo ở DEFAULT (21). Năm probe xác nhận có thể đặt riêng luồng về 33 và khôi phục về 21 bằng API macOS; nguồn API và hằng số được đối chiếu với SDK cục bộ.

Bản sửa đặt **riêng luồng health server** ở USER_INTERACTIVE, relative priority 0, kiểm lại class thực trên native thread trước khi cho phục vụ. API được khởi tạo trước khi công bố endpoint; nếu yêu cầu không thực hiện được hoặc class không đúng thì startup bị từ chối. Khi thoát, luồng đó khôi phục class và relative priority gốc. Không đổi global process priority, không dùng realtime scheduling, không đổi ưu tiên của các luồng ghi audit/metadata.

Trace version 5 ghi native thread ID và QoS yêu cầu/quan sát; từng server row giữ lại phải khớp thread ID đó. Decoder tiếp tục đọc trace gốc v2/v3/v4. Đây là bằng chứng cấu hình lúc startup, không phải scheduler trace hoặc quyền chấp nhận một response trễ.

Giữ nguyên kiểm kernel PID, socket inode, challenge, source/campaign identity, timeout/exchange 100 ms, writer 200 ms, freshness 250 ms, mọi quota/guard khác, đủ frame và fsync trước sensor. Không cache peer, trừ thời gian đo, tự retry hay hạ điều kiện đạt.

## Candidate và kiểm thử

Candidate: `f8804d3a1aaee331b8309f0820427d785bc4fd5bc2e4e0e8a4a562f1df15cd96`, gồm 166 file nguồn runtime.

APK giữ nguyên SHA256 `6ead6b3d0173d94a35c77d60748225bf10fb337fc1ed60eee389f1e3c7b8d20f`; không build hoặc ký APK mới.

Artifact thực: **23.834.624 / 24.117.248 byte**, trong trần 23 MiB đã được duyệt. Metadata vẫn 100 MiB, sàn đĩa 10 GiB. Không bỏ pool cũ khỏi phép tính.

| Cổng | Kết quả |
| --- | --- |
| Mock/replay/component | 40 ca đạt; kiểm cấu hình/khôi phục thread, lỗi native API, wrong thread/class, IPC identity/freshness/expiry, registry, SDK và shutdown |
| Source | 144 file Python parse được; source contract 166 file, các ngân sách và frozen leaf giữ nguyên |
| Cold boot m2301 | PASS: boot độc lập, private TAR/genesis nguyên byte, không có pending, emulator/Guardian/root exit 0; sync/console-stop/audit được đọc nguội kiểm lại |
| Cold boot m2302 | NOT RUN: power admission bị từ chối, slot chưa tạo |
| G1 g110 | NOT RUN: chưa đủ hai cold boot đạt cùng candidate |
| Android–SITL g201 | NOT RUN: chưa đạt G1 |

Boot UUID m2301: `d1357695-b69a-4d4c-89ad-279a60aba157`.

Bằng chứng cold trace xác nhận luồng server `8191271` được đặt từ class 21 sang class 33, relative priority 0; tất cả server row giữ lại khớp native thread đó. Bộ đếm toàn lượt ghi maximum completed exchange **17.581.833 ns (17,58 ms)**. Mẫu raw lớn nhất đã bị vòng diagnostic thay thế, nên số này được ghi rõ là counter, không phải replay đầy đủ raw lớn nhất.

Một cold boot đạt là bằng chứng thực có ích, chưa đủ kết luận ổn định lâu dài hoặc xác nhận toàn bộ nguyên nhân của lỗi cũ đã hết. Không cộng boot của candidate trước vào cặp mới, không lấy mock hay QoS startup thay G1.

## Điều kiện đang chặn và cách tiếp tục

Admission gần nhất cho m2302: đĩa, metadata và artifact đều đạt. Mac chưa nhận AC, pin còn **26%**, dưới ngưỡng entry **30%** đang giữ. Vì vậy không tạo slot, không gửi authorization launch và không mở Android cho lượt hai. Ngưỡng dừng vẫn 20%.

Khi máy thực sự nhận AC hoặc nguồn qua đúng admission hiện có, kiểm lại trực tiếp rồi chạy m2302 một lần trên nguyên candidate/APK/AVD này. Sau khi replay và normal closure exit 0 của cả hai boot đạt, mới mở g110. Chỉ mở g201 sau khi hành trình native và bằng chứng G1 thật đạt. Không tự chạy lại slot lỗi hoặc sửa receipt.

## Bảo toàn và giới hạn

Kiểm cuối đối chiếu 47 manifest và 7.601 tham chiếu source/external/retained: không phát hiện sai SHA hoặc đường dẫn thiếu trong phạm vi đó. Các raw của lỗi m2102/m2202 vẫn khớp SHA đã ghi. Candidate gốc, candidate trước và candidate mới được load lại bằng package nguồn của từng candidate. Đây không phải kiểm mọi file Git hay chứng minh đường dẫn lịch sử hiện diện liên tục.

Các PID emulator, Guardian và power helper của m2301 đã kết thúc. Chưa mở Activity, AP/SITL, ARM/AUTO, ảnh thực hoặc quyền điều khiển. Không sửa ENDURE, source/app gốc, candidate cũ hay bản bàn giao. Không tải dependency, không tạo bản sao project/builddir và không dùng Docker. Các socket mock do kiểm tạo trong checkout đã được thu hồi sau từng ca.

Một agent chuyển vai thiết kế/thi công/kiểm chứng, không có tuyên bố QA độc lập. LLM baseline không áp dụng cho sửa transport xác định này.

## Hồ sơ

- `planning/betaandroid04/TIP.md`, `ADR.md`: phạm vi, quyết định và giới hạn.
- `evidence/betaandroid04/qos-probe01.json`: năm probe native và SHA header SDK.
- `tests01.json`, `source-gate01.json`, `candidate01.json`: mock và source/candidate.
- `admission01.json`, `second-admission01.json`: admission trước và sau lượt đầu.
- `sdk-m2301-run01-console.json`: stdout/stderr/exit thực.
- `first-cold-verification01.json`: replay/closure và original thread evidence.
- `verification01.json`: kiểm bảo toàn, source, PID và các cổng chưa mở.
- `evidence/betarc01/m2301`: toàn bộ command/trace/private originals và closure.

**Disposition:** giữ candidate và boot đầu đã đạt, chờ nguồn đủ để kiểm boot thứ hai; G1/SITL tiếp tục khóa theo đúng điều kiện.
