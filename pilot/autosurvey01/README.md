# AUTO Survey & Corridor 01

Cockpit 3D cô lập tại http://127.0.0.1:8810/. Backend loopback 8806.

## TIP

Nối kế hoạch KML polygon/corridor với upload và readback MAVLink thật, GUIDED cất cánh, AUTO, RTL/hạ cánh, payload ảo, âm RPM và review. Tái sử dụng compiler mapping51/QGC, SitlLink, TrainingLink, runtime SIMTRAIN53, renderer VISUAL56 và cockpit AERIS57 bằng import hoặc lớp dẫn xuất. Source và candidate cũ giữ nguyên byte. Hai mẫu demo có kích thước được khai báo rõ, không tự thu nhỏ KML nhập vào.

Luồng điều khiển duy nhất gửi MAVLink vào AP sở hữu của SIMTRAIN53, target 42/1. Profile khóa kết thúc mission bằng RTL. LAND trong header vẫn là thao tác hạ cánh chủ động. Camera/gimbal ở đây là payload ảo, có grant riêng gắn session/boot và challenge 200 ms, sống tối đa 15 giây. Ảnh được tạo từ bộ sinh RGB 32×24 với pose, góc gimbal, frame, clock và SHA. Viewport camera hiển thị cảnh 3D từ góc gimbal và vị trí SITL. Capture RGB và viewport có nguồn sinh riêng được kê khai trong metadata, ảnh camera thật bằng 0.

Giới hạn giữ nguyên từ simulator gốc gồm entry 24 GiB, sàn 20 GiB cùng headroom runtime, quota raw giữ lại 5 GiB (người dùng duyệt riêng ngày 06/11/2026) và dự phòng 1 GiB mỗi phiên, rate 1.200 Hz, speedup 1, cap bù nhịp 500 ms, input freshness 200 ms, pose freshness 500 ms và thời lượng 120 giây model/150 giây host. Cổng nguồn yêu cầu AC hoặc pin ít nhất 30% trước mở phiên, tự đóng mô phỏng với trạng thái incomplete khi pin chạm 20% hoặc quan sát nguồn lỗi. Giữ mọi hồ sơ sau đóng, không tự dọn dữ liệu hay phát lại lệnh khi chưa rõ kết quả.

Tối đa một lượt polygon và một lượt corridor sau khi mock, source và admission đạt. Nếu có lỗi, giữ evidence và chốt nguyên nhân trước lượt sửa hữu hạn. Đã nhận quyền của người dùng chạy cả hai lượt khi nguồn và admission thực tế đạt.

## Chạy và thao tác

Từ gốc repository, kiểm nguồn/dung lượng và các cổng 8806/8810. Mở hai Terminal.

```sh
node pilot/autosurvey01/backend.mjs
```

```sh
node pilot/autosurvey01/server.mjs
```

Native power reader của bản sửa02 cần được build cục bộ trước backend (không cần SDK HeraHub):

```sh
clang -Wall -Wextra -Werror -O2 pilot/autosurvey01/power-read.c -framework CoreFoundation -framework IOKit -o pilot/autosurvey01/power-read
```

Workspace gốc giữ outcome lỗi và không được xóa để mở khóa. Bản trình diễn hiện tại khởi động server bằng cấu hình local rõ ràng:

```sh
node --input-type=module -e 'import {startCockpit} from "./pilot/autosurvey01/server.mjs"; await startCockpit(8810,{storeRoot:process.cwd()+"/evidence/autosurvey01/workspace-live02"});'
```

1. Trong Nhiệm vụ, chọn mẫu polygon hoặc corridor, tạo và xem phương án/SHA. Không tự co nhỏ KML nhập vào.
2. Preflight: mở phiên khi admission đạt; chờ GPS/EKF/Home/pre-arm và đọc lại cấu hình. Guard heartbeat điều khiển vẫn 1,5 giây.
3. Nhấn rõ ràng `Upload, cất cánh và bay AUTO đã duyệt`. Một lần duyệt ràng buộc SHA kế hoạch đã lưu, thực hiện upload/readback → prepare → AUTO theo thứ tự, không retry lệnh; không tự bay khi chỉ mở app. Nếu thiếu thời gian model còn lại, từ chối trước cất cánh.
4. Trong Fly, nhận quyền payload ảo, đặt pitch/yaw và chụp capture. Bật Âm RPM; RMS chỉ đo đồ thị Web Audio, không đo loa/microphone hoặc âm học Hera.
5. Bản sửa cuối tự đóng hồ sơ sau khi quan sát đủ NAV, ground/disarm còn mới của AUTO đã được duyệt. Không gửi lệnh bay trong bước đóng. Ca hủy trước AUTO vẫn cần quan sát ground/disarm, lưu trạng thái aborted, không ghi nhầm hạ cánh.
6. Review: kiểm raw và chạy verifier dưới đây. Bản sửa tự đóng cuối đã qua mock, còn NOT_CHECKED trên SITL vì quota raw hiện từ chối phiên mới; không coi hướng dẫn là nghiệm thu đã đạt.

```sh
node pilot/autosurvey01/verify-auto.mjs RUN_ID --write
```

Verifier chỉ ghi `auto-verification.json` độc quyền khi đủ chứng cứ. Nó tái tạo source → wire, giải mã MAVLink raw để kiểm AUTO và NAV, đọc fresh ground/disarm, kiểm grant cùng ảnh tổng hợp, đối chiếu pose/frame với WAL nguyên gốc. ACK và metadata do UI tự báo không thay thế các chứng cứ đó.

## Verify cuối repair02,06/11/2026

40 kiểm mock đạt. Hai run cuối qua oracle gốc và verifier raw/semantic:

- Corridor `rc36e88dd35364d26a587`: PASS,2/2NAV,143.003frame,2ảnh tổng hợp.
- Polygon `rcebe6d89c787474d898a`: PASS,4/4NAV,129.817frame,3ảnh tổng hợp.

Cả hai hạ cánh/disarm, tự đóng hồ sơ và exit0. UI Review kiểm raw SHA hiện tại khớp. Ảnh camera thật0; gimbal/camera là mô phỏng. Web Audio graph có tín hiệu khi bay, chưa đo âm học Hera. RTF cuối khoảng0,966× và0,958×, không tuyên bố pacing/fullG1 hay beta toàn sản phẩm đạt.

Quota raw của riêng adapter được người dùng duyệt4→5GiB; entry24GiB/sàn20GiB/dự phòng1GiB và các guard khác giữ nguyên. Raw sau kiểm khoảng4,11GiB; lượt mới có thể bị admission từ chối. Không tự xóa raw hoặc ký mới. Mọi lượt lỗi trước giữ nguyên, không ghi đè acceptance.

```sh
node --test pilot/autosurvey01/*.test.mjs
```

Report: `delivery/COMPLETION-AUTO-SURVEY02.md`. Evidence: `evidence/autosurvey01/qa/repair02-final.json` và `auto-verification.json` trong hai run. Kiểm6.471 đường dẫn frozen không drift byte đang có;11 font thiếu từ trước, ENDURE không thiếu. Không có actor simulator/verifier đang chạy, chỉ giữ preview.
