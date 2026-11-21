# G3GATE01: tách lịch sử và runtime

Ngày 08/11/2026. **Cổng tách đã triển khai và kiểm source/mock. Runtime Android–SITL chưa đạt; không chạy 10 phút.**

## Kết quả theo cổng

| Phạm vi | Kết quả thực tế |
|---|---|
| Historical completeness | INCOMPLETE_KNOWN_GAP, còn thiếu đúng cache gốc, không giả phục hồi |
| Historical preservation delta | STABLE_KNOWN_GAP_ONLY, kiểm toàn kho mới không có thiếu/sai lệch mới |
| Source/mock và bộ phân loại | 64 kiểm mock đạt trong lượt Contractor; QA độc lập 28 kiểm nằm trong tập này |
| Source/đóng gói | Candidate mới đã tạo từ 182 file source, 324 pin, APK development hiện có; không ký lại |
| Admission host | Nguồn AC, SDK 5 file đúng SHA; disk/artifact/metadata có dự phòng đạt trước launch |
| Cài mới Android | FAIL: adapter tìm sai vị trí runner.py; emulator đã mở rồi được xử lý đóng do lỗi |
| Hai cold boot, G1 native | NOT_RUN, chưa có genesis cài đặt hợp lệ |
| Android–SITL ngắn, 10 phút | NOT_RUN, không được đi qua cổng trước đang lỗi |
| Beta stable | NOT READY |

## Đã thay đổi gì

Bộ phân loại mới ở `planning/betasimrc02/g3gate/gate.py` giữ nguyên checker và manifest lịch sử. Chỉ nhận diện đúng đường dẫn `research/gcs34/__pycache__/capture.cpython-314.pyc` cùng SHA `b237c2d8bb63f12e8e87f5845e735ddf1df350d2ee581cae2fe470f1ef8c90ed`. File khác bị thiếu, SHA sai, manifest đổi, lỗi candidate/link, report cũ/cắt ngắn hoặc source/policy đổi giữa lượt đều bị từ chối. Không có wildcard bỏ cache, file thay thế hoặc quyền chạy phát sinh từ budget PASS.

Có bản dẫn xuất hữu hạn trong thư mục mới: 182 file, đúng ba file khác base là Inventory và hai hợp đồng source được sinh lại. Hai entry mới đóng đường fresh install vào graph; giữ đủ 21 vai trò/thứ tự và các prerequisite thật. Source G3 cũ 210 file và G3LIVE cũ 218 file được kiểm lại, không đổi byte.

Namespace release và toàn bộ diagnostic mới được tính metadata hiện tại. Trước khi ghi cold-gate, admission dành trước phần còn lại của giới hạn diagnostic 2 MiB trong trần metadata 100 MiB, rồi kiểm lại sau ghi. Phần source chuẩn bị hữu hạn 2.539.520 byte vật lý /2.154.064 byte logic được công bố riêng theo cùng phạm vi source chuẩn bị đã có; `df` đã tính chúng, không cộng lại thành dung lượng trống hay miễn artifact của candidate. Không tăng quota.

Candidate thử nghiệm: `ea5e3b3c3859ff56097b53e605940b6eb608e5b9578eeef2cc4f1e1c15776ce8`. Artifact thực sau đóng gói là 26.763.264 /33.554.432 byte. Dự toán metadata trước launch có cả phần diagnostic còn lại: 102.780.928 /104.857.600 byte. APK development SHA `6ead6b3d0173d94a35c77d60748225bf10fb337fc1ed60eee389f1e3c7b8d20f` đã kiểm chữ ký bằng apksigner, không tạo APK/chữ ký mới. Việc tái sử dụng CAS chỉ thêm link tới byte bất biến; biên bản đóng gói ghi link count, quyền và byte trước/sau, không ghi lại candidate cũ.

## Lượt thực và nguyên nhân dừng

Đúng một lần `fresh-install` trên slot m2601, không retry. Root exit 1 sau 106,85 giây. Guardian đã mở emulator PID 91126, sau đó ghi xử lý lỗi và đóng. Không cài APK, không có workload ADB cài đặt, không khởi động AP, số lệnh bay bằng 0.

Lỗi gốc: `g3live/fresh/guarded_transport.py` import runner/replay thực từ `planning/betaandroid01/fresh`, nhưng vòng kiểm source ở `run_owned()` lại dựng đường dẫn `HERE/runner.py` và `HERE/replay.py` dưới `g3live/fresh`. Hai đường dẫn đó không tồn tại. Các module thực đã có trong graph và đúng SHA; đây là sai hợp đồng vị trí đọc động, không phải cần phục hồi thêm file lịch sử.

Các mock dispatch trước đó chưa thực thi vòng đọc source động này. Source/import closure và test xanh không đủ chứng minh toàn bộ reader của adapter chạy được. Kết quả live này được giữ là lỗi, không được quy thành lỗi cache hay dung lượng/pin.

Đóng lỗi: SDK exit -6, forced/exceptional disposal, `durablyDrained=false`; không phải managed shutdown exit 0 hay qualification hợp lệ. Owner terminal và ledger đã ghi FAILED_PHYSICAL_DISPOSAL_RECORDED_NOT_ACCEPTANCE. Đối chiếu PID/port sau đó không còn Guardian/emulator của lượt này. Giữ nguyên 38 file hồ sơ m2601, profile đã tạo và escrow lỗi; không archive, reset journal, dùng lại slot hoặc tự chuyển slot mới. Chưa có bằng chứng cài đặt/genesis, hai cold boot hoặc G1.

## Bảo toàn

Lượt full checker cuối đọc 68.626 đường dẫn: 68.623 khớp, một cache thiếu, hai khác biệt README/ROADMAP đã có và được giữ đúng hash baseline. Không sai lệch mới, không lỗi manifest/link/candidate; 51 candidate manifest và 10.112 reference được đối chiếu. Trong tập này có 301 đường dẫn mang tiền tố `evidence/endure`, không phát hiện thiếu/đổi. Không khẳng định đã kiểm mọi file ngoài tập khai báo hoặc rằng các đường dẫn từng hiện diện liên tục.

Guard HostHealth 100 ms, writer/UI 200 ms, freshness 250 ms, speedup 1, cap bù nhịp 500 ms, đủ frame, fsync-before-sensor, guard nguồn/đĩa và các quota được giữ nguyên. Không có chuyến bay SITL hay frame bay để công nhận trong lượt này. Lịch sử ENDURE, source/candidate cũ không bị viết lại.

## Bước tiếp theo có căn cứ

Sửa thống nhất hợp đồng reader trong bản dẫn xuất cô lập: dùng vị trí module thực đã pin, kiểm source_pin/read_index và receiver/spec thật **trước mọi Guardian/Popen**. Thêm rehearsal không mock các reader, cùng ca sai origin/file thiếu/sai hash/đọc chưa khai báo phải chặn trước actor. Không tạo file runner/replay giả ở vị trí sai.

Vì m2601 đã tiêu thụ và escrow đã lỗi, kế hoạch sửa phải giữ nó nguyên trạng và ràng buộc một campaign/profile/slot mới một cách công khai, tính đủ dữ liệu giữ lại; không chỉ đóng candidate mới rồi chạy lại m2601. Chỉ sau rehearsal/QA và admission mới kiểm cài đặt, hai cold boot, G1, SITL ngắn rồi đủ prerequisite trước 10 phút. Đây là điểm dừng của lượt đã được giới hạn, không mở thêm vòng vá/retry trong task này.

## Hồ sơ chính

- `evidence/betasim-g3-gate/qa/verification02.json`: QA source/mock cho đóng gói, không phải native acceptance.
- `evidence/betasim-g3-gate/candidate-freeze01.json`: candidate, allocation và tái sử dụng bất biến.
- `evidence/betasim-g3-gate/fresh-install01/`: nguyên stdout/stderr/argv/PID/exit/timing của lượt thực.
- `evidence/betarc01/m2601/`: toàn bộ chứng cứ Guardian/owner/budget của lượt lỗi.
- `evidence/betasim-g3-gate/failure-readback01.json`: kiểm độc lập closure/PID/fingerprint nguồn và 38 file slot.
- `evidence/betasim-g3-gate/check-20261108T150024991907Z/`: kiểm lịch sử cuối, giữ nguyên FAIL của checker gốc.
- `evidence/betasim-g3-gate/final-verification01.json`: trạng thái và SHA bàn giao.

Không commit/push trong nhiệm vụ này. Không tạo bản sao toàn dự án, không cài dependency hoặc build Docker. Fixture tạm của lượt mock đã dọn; source chuẩn bị, candidate, profile và mọi chứng cứ cần giữ được giữ lại.
