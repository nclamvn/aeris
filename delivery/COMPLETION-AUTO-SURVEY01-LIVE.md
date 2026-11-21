# AUTO Survey & Corridor: kiểm live ngày 06/11/2026

Trạng thái: **PARTIAL / NOT READY cho demo hai chuyến AUTO hoàn chỉnh**.

Đã chạy kiểm trên cockpit 3D http://127.0.0.1:8810/ với ArduCopter 4.7.1 thật trong SITL, physics quad tham chiếu, không kết nối drone/radio thật. Nguồn AC và admission thực tế đạt trước hai lượt. Không nới guard, thay speedup hoặc bỏ frame để lấy PASS.

## Kết quả theo yêu cầu

| Yêu cầu | Polygon | Corridor |
|---|---|---|
| KML → compiler → upload/readback raw | PASS: 12 mục | PASS: 8 mục |
| Preflight sẵn sàng trước thao tác | Có quan sát | Có quan sát |
| Cất cánh / chuyển AUTO | Có arm/GUIDED, prepare lỗi freshness; chưa AUTO | Từ chối trước arm vì phiên chưa đủ mới; chưa AUTO |
| Đi hết NAV / RTL / hạ cánh | NOT_CHECKED, không đạt điều kiện chuyển AUTO | NOT_CHECKED, không đạt điều kiện chuyển AUTO |
| Camera / gimbal ảo | Chưa kiểm | Pitch -45°, yaw 30°; 1 capture tổng hợp trên mặt đất |
| Tính toàn vẹn ảnh | Không có ảnh | SHA pixel, hash-chain và pose/frame khớp WAL |
| Âm thanh | UI bật Âm RPM; chưa nghiệm thu âm học trong chuyến bay | UI bật Âm RPM; chưa nghiệm thu âm học trong chuyến bay |
| Review raw hiện tại | SHA khớp trên UI | SHA khớp trên UI |
| Hồ sơ thực thi AUTO hoàn chỉnh | Không có | Không có |

Camera là viewport 3D và bộ sinh RGB tổng hợp 32×24, không phải camera thật. Số ảnh thực bằng 0. Gimbal ảo không chứng minh điều khiển gimbal Hera, Sony, Phase One hoặc thermal. Physics chưa hiệu chỉnh Hera.

## Hồ sơ từng lượt và điểm dừng

1. `r3c222dc3cb2f4b618d81`: hết hạn phiên trước upload. Đây là lượt chưa hoàn thành do thời gian thao tác/quan sát, không cộng sang chuyến khác. Controller đóng và container được dừng.
2. `rb32b43e65cad4d04bba6`: bind cổng bị từ chối trước tạo actor. Không gửi lệnh bay. Cổng rảnh được đối chiếu trước lượt mới, không đổi runtime cũ hoặc bật reuse cổng.
3. Polygon `rab988b807411436eaa4f`: upload/readback khớp, arm/GUIDED quan sát được; prepare báo `PHYSICS_STALE_OR_FUTURE`. `stop-request.json` ghi `POWER_GUARD_INCOMPLETE` với lỗi `Command failed: pmset -g batt`. Không có AUTO hoặc NAV hoàn tất. Không có bằng chứng máy mất AC; log hiện chưa lưu đủ signal/exit/duration của lệnh nguồn để phân biệt chắc chắn timeout và lỗi tiến trình.
4. Corridor `r596ae345e67a42b292dd`: upload/readback khớp; prepare bị `FRESH_OBSERVED_SESSION_REQUIRED`. Raw không có heartbeat armed/AUTO. Kiểm payload ảo rồi đóng có chủ đích sau khi quan sát ground/disarmed, bằng `operator-abort-observation.json` và stop-request riêng. Không phát lại lệnh cất cánh.

Workspace cũ, intent/outcome và raw giữ nguyên. Sau đối chiếu trạng thái đóng và cổng rảnh, workspace trình diễn mới `evidence/autosurvey01/workspace-live02` giữ kế hoạch và journal riêng; không phục hồi quyền hay sửa outcome cũ. Chỉ thay cấu hình workspace trong module cô lập `pilot/autosurvey01/server.mjs`.

## Toàn vẹn và hiệu suất

| Chỉ số | Polygon | Corridor |
|---|---:|---:|
| Run | rab988b807411436eaa4f | r596ae345e67a42b292dd |
| Frame gốc đã nhận/ghi/gửi | 67.494 | 139.732 |
| Frame thiếu/trùng hoặc thiếu send-return | 0 | 0 |
| RTF toàn lượt | 0,78974× | 0,89046× |
| Oracle raw / tương quan | PASS trong phạm vi raw | PASS trong phạm vi raw |
| Nghiệm thu AUTO | NOT READY | NOT READY |

Đã đọc lại SHA của năm raw artifact mỗi lượt và giải mã MAVLink gốc để đối chiếu mission readback, không lấy ACK làm chứng cứ execution. Camera tổng hợp được đối chiếu riêng với hash-chain và WAL CRC/chain/pose.

Trace polygon có khoảng ngừng nhận host tối đa 847 ms, durable-intent tối đa 290 ms. Một quan sát sau lượt ghi load average 12,86; đây là chỉ dấu tải host, chưa chứng minh tiến trình cụ thể là nguyên nhân. Chưa có căn cứ đổ lỗi cho clock hoặc filesystem riêng lẻ. Không tự dừng ứng dụng khác của người dùng.

22 kiểm mock đạt trước các lượt mới. Không tuyên bố có QA độc lập bởi người/agent khác: phần kiểm bổ sung dùng raw decoder và oracle tách khỏi lời báo của UI.

## Bảo toàn và trạng thái bàn giao

Kiểm 6.471 đường dẫn frozen app/services/software-slots/ENDURE với baseline SIMTRAIN53: không drift byte ở file đang có; 11 đường dẫn font đã thiếu từ trước còn ghi riêng; không thiếu ENDURE. Không khẳng định lịch sử hiện diện liên tục, không sửa lịch sử ENDURE, không ký mới, không build APK. Phạm vi kiểm này không thay danh sách rộng 101 đường dẫn lịch sử thiếu đã ghi ở báo cáo trước.

Cả hai controller đã exit 0 trong phép đóng có quản lý; container và physics của các lượt đã dừng. Verifier đã kết thúc. Preview 8806/8810 giữ để xem hồ sơ. Đĩa kiểm cuối khoảng 27 GiB, vẫn trên các ngưỡng đang giữ. Không tạo bản sao project hoặc scratch ngoài repo; Docker image prune do runtime gốc thực hiện, không prune volume/container.

## Bước sửa có căn cứ tiếp theo

Chặn demo ở admission ổn định theo tải/độ trễ thực tế, bổ sung timing/signal/exit cho phép đọc nguồn và đo độ tuổi heartbeat ngay tại điểm prepare. Đối chiếu sự lệch điều kiện UI preflight và native control admission. Chỉ sửa trong adapter cô lập, giữ freshness/clock/physics và các guard gốc. Kiểm mock lỗi ngắt nguồn đọc, heartbeat trễ và đóng trước AUTO; sau đó một lượt ngắn phải đạt trước khi chạy lại bộ hai chuyến. Không tiếp tục retry dưới cùng điều kiện chưa đạt.

## Đường dẫn chứng cứ

- `evidence/autosurvey01/qa/live-audit01.json`: raw SHA, mission readback, mode/NAV, frame, closure.
- `evidence/autosurvey01/qa/virtual-media-join01.json`: ảnh tổng hợp và WAL/pose.
- `evidence/autosurvey01/qa/preservation-live02.json`: kiểm bảo toàn 6.471 đường dẫn.
- `evidence/autosurvey01/qa/reconciled-attempts01.json`: ghim workspace cũ và căn cứ mở workspace riêng.
- `evidence/simtrain53/runs/<run>/`: raw, readback, launch, closure và nguyên nhân đóng từng lượt.

Không tạo `auto-verification.json`: chưa đủ chứng cứ AUTO, NAV và hạ cánh nên gate nghiệm thu không đạt.
