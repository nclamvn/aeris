# G3READER02: reader thật trước emulator, campaign mới

08/11/2026. **Đã sửa và kiểm thật đường đọc source trước actor. Android cài mới vẫn FAIL ở lỗi command core; chưa chạy SITL ngắn.**

## Đã hoàn thành

- Dùng đúng module runner/replay gốc đã pin trong `planning/betaandroid01/fresh`, không tạo file giả bên cạnh adapter.
- Một registry reader dùng chung cho root, fresh entry và hai pha adapter. Rehearsal chạy trước subprocess lịch sử, tạo profile, WorkbenchRuntime bootstrap và Guardian; kiểm lại ở biên Guardian/install.
- Reader thật `source_pin/read_index` được thực thi, không mock lớp đọc. Kiểm origin/module/function đã nạp, byte/SHA, membership graph và giới hạn file; sai origin, thiếu/sai hash, alias hoặc đọc chưa khai báo đều bị từ chối trước actor.
- 34 kiểm Builder và 18 kiểm QA độc lập đạt. Đây là source/mock qualification, không phải native acceptance. Contractor đã chạy riêng 34 kiểm Builder; QA chạy và lưu 18 kiểm độc lập.
- Graph thật trước đóng gói đọc đủ 8 input trong khoảng 40,24 ms ở lần Contractor đo. Sau đóng gói, chính candidate bất biến đọc lại 8 input trong khoảng 36,90 ms. Số đo từng lượt, không phải cam kết phân vị độ trễ hoặc hiệu năng bay.
- Campaign mới giữ đủ 21 vai trò/thứ tự/corpus/giới hạn, đổi sang slot m27xx/g6xx, profile `betasim-g3-reader` và escrow `release-g3-reader`. Slot lỗi m2601, profile cũ và escrow lỗi giữ nguyên và được tính dung lượng, không sử dụng làm bằng chứng thành công.
- Bản dẫn xuất hữu hạn 182 file, 7 file thay đổi, 316 pin sản phẩm/235 read input/8 entrypoint. 18 read record cũ chỉ thuộc entry/fixture/chuẩn bị đã hết hoạt động được bỏ khỏi graph mới theo danh sách tường minh; vẫn giữ trong kiểm lịch sử, không bỏ dependency thực hay dữ liệu cũ để được PASS.

## Ngân sách và quyết định chuẩn bị

Trước publication, dự toán namespace bảo thủ cộng dự phòng 6 MiB vượt trần 32 MiB đúng 8.192 byte. Bản thân preview artifact 27.271.168 byte vẫn trong trần 33.554.432 byte. Đã ghi quyết định L2 trước publication, được QA xem xét: tạo đúng một artifact chuẩn bị bằng `freeze()` nguyên trạng trong cap32+disk, đo lại union đầy đủ, không mở actor từ dự đoán. Không sửa quota/guard hay giảm dự phòng.

Thực đo sau publication: artifact 27.234.304 byte; cộng nguyên dự phòng 6.291.456 byte thành 33.525.760 byte, dưới trần 33.554.432 byte. Admission thật sau đó mới được xét. Metadata có cả phần diagnostic còn lại của task cũ 2 MiB và task mới 1 MiB: 104.075.264 /104.857.600 byte. Máy nhận nguồn AC. Đĩa, artifact và metadata đều đạt trước lượt thực.

Candidate duy nhất: `535ff2a631b20d4c6c0943da6513961a17579bfc0791a9b38dab988c1a6b73da`. Dùng nguyên APK development SHA `6ead6b3d0173d94a35c77d60748225bf10fb337fc1ed60eee389f1e3c7b8d20f`, không build/ký lại. Việc chuẩn bị finite source đã tính trong `df`, không cộng lại thành dung lượng trống; payload candidate được tính trong cap artifact. Không tạo bản sao toàn dự án.

## Kết quả lượt thực

Đúng một lượt `fresh-install` trên m2701, root exit 1 sau 95,71 giây. Cổng reader đã đi qua, lỗi runner/replay cũ không tái diễn. Emulator đã mở, nhưng bước `wait-for-device` đầu tiên lỗi trước dispatch workload ADB/cài APK:

`android.py:81`: `self.__class__.__name__in(...)` là một tên thuộc tính, không phải toán tử `in`. Python name-mangle thành `_AndroidDevice__name__in`, gây AttributeError. Có cùng lỗi ở ba vị trí 81/87/102 của command core được kế thừa. Đây là lỗi thực thi xác định, không phải clock, thiếu dung lượng, source reader hoặc nguyên nhân SDK shutdown.

Lượt này không có cài đặt/genesis hợp lệ. Chưa chạy hai cold boot, G1 native, SITL ngắn hoặc nhiệm vụ bay. APStarted=false, số lệnh bay bằng 0, lastCommandRef=null. SDK đã được đóng theo nhánh xử lý lỗi: exit -6, forced/exceptional disposal, durablyDrained=false; không đạt managed exit 0 hoặc qualification.

Root/Guardian/emulator và cổng 5582/5583 không còn sau khi kiểm chỉ đọc. Giữ nguyên 38 file m2701 cùng profile/ledger lỗi. Không retry, archive/reset, chuyển slot hoặc đóng thêm candidate để chạy lách. Trạng thái runtime: **NOT READY**.

## Bảo toàn và phạm vi

Đã đối chiếu lại 198 file source G3GATE cũ, 38 file m2601 và stat của 19 file profile cũ: không đổi. 182 source mới, 182 source và 4 retained object trong candidate vẫn đúng SHA; không chỉnh candidate sau publication.

Full checker cuối kiểm 68.626 đường dẫn bảo vệ, không có thiếu/sai lệch mới hoặc lỗi candidate/manifest/link. Vẫn một cache gốc thiếu và hai khác biệt README/ROADMAP đã được ghi nhận trước. Checker lịch sử vẫn FAIL, companion chỉ kết luận `INCOMPLETE_KNOWN_GAP` / `STABLE_KNOWN_GAP_ONLY`, không cấp quyền chạy. Không viết lại ENDURE, không dùng interval cũ làm nghiệm thu mới hay khẳng định đường dẫn từng hiện diện liên tục.

Giữ HostHealth 100 ms, writer/UI 200 ms, freshness 250 ms, speedup1/cap500ms, đủ frame/fsync-before-sensor, nguồn/đĩa/quota và prerequisite/one-attempt guard. Không có frame bay để cấp bằng chứng trong lượt này.

## Việc đúng tiếp theo

Cần sửa một lần command core và kiểm conformance trên đúng source của candidate: chạy thực `AndroidDevice.command`, `_command`, readiness/content-reader và lớp Device của fresh install; chỉ thay OS transport bằng fake pipes, dùng Budget/OnceStore thật ở chế độ mock. Không mock bỏ command/wait/readers. Bao phủ lệnh thường, install authorization, lifecycle broadcast, giới hạn argv/payload, stderr/exit/timeout, receipt và deadline trước dispatch. Kiểm code origin/SHA để không chạy nhầm bộ test của runtime cũ.

Đồng thời kiểm progression admission bằng hồ sơ đóng hợp lệ: hiện dự toán luôn chọn first slot với preview yêu cầu slot chưa tồn tại. Sau m2701 bị tiêu thụ, kiểm lại trả `IPC10_PREVIEW_NO_EXISTING_SLOT`, đúng là không được retry. Logic chọn scope dự toán cho role kế tiếp cần được kiểm riêng trước khi mở thêm SDK; không bỏ guard từ chối slot tồn tại.

Mốc này đã dừng theo điều kiện lỗi runtime thực đã chốt. Không vá thêm vào source/candidate đang giữ, không mở vòng actor mới trong task này.

## Hồ sơ bàn giao

- `planning/betasimrc02/g3reader/TIP-ADR.md`, `derivation01.json`.
- `evidence/betasim-g3-reader/contractor-real-readers01.json`: đọc thật trước packaging.
- `evidence/betasim-g3-reader/qa/verification01.json` và `packaging-seal01.json`: QA source/mock/readers, không phải native acceptance.
- `evidence/betasim-g3-reader/preparation-measurement-decision01.json`, `freeze-preview01.json`, `candidate-freeze01.json`: quyết định đo, ngân sách và publication.
- `evidence/betarc01/reports/g3reader-host-qualification-fresh-install01.json`: đọc thật trên chính candidate trước actor.
- `evidence/betasim-g3-reader/fresh-install01/`: intent, nguyên argv/stdout/stderr/PID/exit/timing.
- `evidence/betarc01/m2701/`, `evidence/betasim-g3-reader/failure-readback01.json`: toàn bộ lượt lỗi và kiểm đóng/bảo toàn.
- `evidence/betasim-g3-reader/post-failure-admission01.json`: từ chối scope đã tiêu thụ, không cho retry.
- `evidence/betasim-g3-reader/final-verification01.json`: fingerprint và trạng thái cuối.

Chưa commit/push. Không cài dependency/build Docker; fixture tạm của các kiểm đã dọn, giữ source chuẩn bị, cả hai profile lỗi, candidate và chứng cứ cần thiết.
