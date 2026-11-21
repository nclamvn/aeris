# AUTO Survey repair02: nghiệm thu cuối

Trạng thái: **READY cho hai kịch bản AUTO giả lập đã khai báo**. Chưa phải nghiệm thu beta toàn sản phẩm hoặc Hera thật.

Đã sửa đường freshness, đọc nguồn và vòng đời phiên trong `pilot/autosurvey01`, sau đó chạy cockpit 3D với ArduCopter4.7.1 thật trong SITL. Hai run cuối đều đạt `PASS_AUTO_NAVIGATION_LANDING_AND_VIRTUAL_MEDIA` từ verifier đọc lại raw, source→wire, NAV, ground/disarm và WAL. Không lấy ACK hay trạng thái UI làm execution.

## Kết quả cuối

| Kịch bản | Run | NAV | Frame | Thời gian model | Ảnh tổng hợp | Nghiệm thu |
|---|---|---:|---:|---:|---:|---|
| Corridor15m, rộng8m | rc36e88dd35364d26a587 | 2/2 | 143.003 | 119,17s | 2 | PASS |
| Polygon12×10m | rcebe6d89c787474d898a | 4/4 | 129.817 | 108,18s | 3 | PASS |

Cả hai đi qua kế hoạch KML → upload/readback đúng từng mục → GUIDED/LOITER → AUTO → RTL/hạ cánh/disarm → tự đóng journal/controller → oracle raw → verifier semantic → review SHA trên browser. Controller/backend exit0, container dừng có quản lý, không lỗi closure. Không còn AP/physics hoặc verifier đang chạy; preview8806/8810 giữ để xem review.

Gimbal ảo: corridor pitch-45°,yaw30°; polygon pitch-60°,yaw-30°. Cả5 ảnh tổng hợp có hash-chain/pixel SHA và pose/frame khớp WAL gốc. Đồ thị Web Audio khi bay có RMS0,04334 và0,02642, sau đóng phiên được mute. Đây là đo đồ thị âm thanh của trình duyệt, không đo loa/microphone hoặc âm học Hera. Ảnh thực bằng0. Camera viewport3D và RGB32×24 tổng hợp có nguồn sinh riêng; không phải media camera phần cứng.

## Bản sửa và nguyên nhân

1. Attestation Docker/ps/hash AP trước đây chạy đồng bộ trên luồng nhận MAVLink. Chuyển sang async, giữ đúng container/PID/image/port/hash, các timeout gốc và kiểm control sau await. Proof đồng bộ trong parent chỉ được tiêu thụ một lần trong1giây.
2. Thay việc tạo tiến trình pmset mỗi giây bằng một tiến trình IOKit riêng. Mỗi đọc có nonce, sequence, PID và clock, deadline vẫn1000ms. Không cache hoặc retry khi lỗi; ghi rõ chẩn đoán nguồn sai/chết/trễ.
3. Preflight hiển thị đúng hạn heartbeat control1,5giây hiện có, ngoài telemetry3giây.
4. Một thao tác duyệt gắn SHA kế hoạch thực hiện upload/readback→prepare→AUTO theo thứ tự, có kiểm ngân sách thời gian còn lại và không retry. Loại khoảng chờ operator giữa LOITER và AUTO.
5. Phiên AUTO đã duyệt tự đóng hồ sơ khi quan sát đủ NAV và fresh ground/disarm. Không gửi lệnh bay trong bước đóng, không phục hồi quyền. Ca stale/airborne/thiếu NAV bị từ chối.
6. Hủy trước AUTO ghi aborted, không gán thành hạ cánh. Review không đổ base64 lên UI; raw gốc vẫn giữ nguyên. Nhãn quota lấy từ cấu hình thực tế.

40 kiểm mock cuối đạt: nguồn im lặng quá hạn, sai nonce/PID/sequence/giá trị/clock, tiến trình chết, AP sai hash/instance, proof quá tuổi/dùng lại, trạng thái arm đổi sau await, readback sai, ngân sách thiếu, thứ tự pipeline và đóng hồ sơ từ chối stale/airborne/thiếu NAV. Probe IOKit thật có cold-start khoảng396ms, tiếp theo0,15–0,24ms, exit0. Hai run cuối có233 phản hồi nguồn hợp lệ, không power rejection; max29,75ms corridor và15,55ms polygon.

## Guard và giới hạn

Giữ runtime120s model/150s host,1200Hz, speedup1, cap500ms, fsync trước sensor, physics freshness500ms, control heartbeat1500ms, challenge/input200ms và các kiểm firmware/Home/identity/readback. Giữ entry24GiB, sàn20GiB và dự phòng1GiB của simulator gốc. Người dùng duyệt riêng quota raw của adapter4→5GiB ngày06/11/2026; không đổi storage module gốc hoặc guard khác.

RTF cuối0,96568× corridor và0,95776× polygon; cửa sổ5s thấp nhất0,614× và0,731×. Chưa đạt qualification pacing1×/fullG1 dưới mọi tải host. Không đổi speedup hoặc bỏ frame để lấy PASS. Hai ca đạt phạm vi nhiệm vụ và toàn vẹn; không tuyên bố beta stable, hiệu chuẩn Hera, gimbal/camera thật hoặc sản phẩm vượt DJI từ bằng chứng này.

Raw giữ lại sau kiểm khoảng4,11GiB. Với dự phòng1GiB, lượt mới có thể bị quota5GiB chặn; đĩa cũng dao động quanh entry24GiB. Không tự dọn raw, tăng quota thêm hoặc chạy lại sau nghiệm thu chỉ để lấy số đẹp.

## Bảo toàn và lịch sử lỗi

Đối chiếu6.471 đường dẫn frozen app/services/software-slots/ENDURE: không drift byte ở file đang có,11 đường dẫn font thiếu từ trước được ghi riêng, không thiếu ENDURE. Không khẳng định hiện diện liên tục. Không sửa source/candidate đóng băng, lịch sử ENDURE, trust hoặc ký phần mềm mới. Không build APK.

Giữ nguyên các lượt lỗi trước: polygon đủ NAV nhưng hết hạn; corridor hạ cánh nhưng thao tác đóng thủ công trễ; các lượt ngân sách từ chối trước arm. Oracle gốc từ chối closure lỗi của chúng và không bị bypass để tạo PASS. Một lượt polygon `r536e006e4ad84294b1b8` chờ nhầm dấu✓ do CSS trong harness, bị từ chối trước arm và đóng aborted; đã sửa điều kiện DOM của phép kiểm, không coi đó là lỗi autopilot.

Fixture mock được thu hồi bởi test cleanup. Fixture nén APFS4MiB đã thu hồi; nén không giảm dung lượng cấp phát nên không áp dụng lên raw. Không tạo bản sao project ngoài repo. Docker image prune do runtime gốc thực hiện, không prune volume/container.

## Chứng cứ chính

- `evidence/simtrain53/runs/rc36e88dd35364d26a587/auto-verification.json`
- `evidence/simtrain53/runs/rcebe6d89c787474d898a/auto-verification.json`
- `readback.json`, `closure.json`, `autosurvey-review.json` và raw trong hai thư mục run trên.
- `evidence/autosurvey01/qa/repair02-final.json`: tổng hợp hai ca, timing, nguồn, âm thanh và pins.
- `evidence/autosurvey01/qa/repair02-final-preservation.json`: kiểm bảo toàn sau chạy.
- `evidence/autosurvey01/qa/repair02-observations.json`: quan sát các lượt trước, không thay acceptance cuối.
- `pilot/autosurvey01/TIP-REPAIR02.md`, `ADR-REPAIR02.md`: hợp đồng và quyết định.

Single agent thực hiện các pha spec/build/verify. Decoder/WAL oracle là phép kiểm tách khỏi lời báo UI, không phải QA độc lập bởi một người/agent khác.
