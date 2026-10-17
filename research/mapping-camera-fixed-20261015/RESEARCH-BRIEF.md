# Hera mapping demo: hiểu “fixed” và ứng dụng vào AERIS

15/10/2026 · Nghiên cứu và đề xuất, chưa triển khai tính năng hoặc thay cấu hình bay. Báo cáo demo là nguồn nội bộ được cung cấp; hướng dẫn hãng là nguồn bên ngoài. Chưa có ảnh/log để xác định nguyên nhân thực tế.

## Kết luận

**Mapping không bắt buộc camera gắn cứng vào thân drone.** DJI Zenmuse P1 là camera photogrammetry trên gimbal ổn định 3 trục. Tuy nhiên, gimbal không tự bảo đảm chất lượng đo vẽ: phải kiểm camera, hình học ảnh, thời gian chụp, định vị và sản phẩm đầu ra. [DJI P1](https://enterprise.dji.com/zenmuse-p1).

Báo cáo demo **không ghi từ “fixed” hoặc yêu cầu bỏ gimbal**. Vì vậy, chưa thể xem file này là bằng chứng khách yêu cầu camera gắn cứng. Báo cáo nêu hai payload là TrueView 641 và HeraSight 61T; phải tách quy trình LiDAR với photogrammetry RGB khi phân tích.

## Những gì báo cáo thực sự ghi

Nguồn: `demo-report-extract.json`; SHA-256 b33d4f318ef1c4ec8d039b64f9aaa9eae6d94e61842d3aebc785dac95c25bd3d. Body đánh chỉ số từ 0; hàng/cột từ 1. Các mục dưới đây là phản hồi được thuật lại, chưa phải phép đo hoặc kết luận nguyên nhân độc lập.

| Vị trí trong tài liệu | Phản hồi được báo cáo | Còn thiếu để xác minh |
|---|---|---|
| body[10]/table/r2/c2 | CORS không kết nối được, thiếu dự phòng | Log mạng, caster, receiver, correction age |
| r3/c2 | Trạm base không phù hợp định vị nguồn gốc sản phẩm | Cấu hình, BOM và yêu cầu mua sắm cụ thể |
| r4/c2 | Workflow GeoCue cần PPK, xử lý nhiều chuyến bất tiện | Phiên bản, license, dữ liệu thô và cấu trúc Cycle |
| r5/c2 | Cần hiểu GNSS đo đạc và cấu hình ISO, shutter, góc chụp | EXIF, thông số thực và kết quả đo |
| r6/c2 | Camera cao cấp nhưng chưa phù hợp; 61T không hoạt động trước bay | Lỗi nguồn, firmware, giao tiếp, cấu hình hoặc cơ khí |
| r7/c2 | Thiếu KML → nhiệm vụ, corridor và bay 3D | Đầu ra mong muốn và tiêu chí nghiệm thu từng kiểu |
| body[12]/p | Cần đào tạo/chuyên gia trắc địa | Quy trình vận hành được người có chuyên môn kiểm |

Báo cáo không kèm ảnh gốc, raw LiDAR/GNSS, cấu hình gimbal hoặc quality report/RMSE. Vì 61T được báo cáo lỗi trước bay, không được suy ra chất lượng bản đồ 61T từ một lượt thu ảnh chưa được chứng minh đã diễn ra.

## “Fixed” có thể mang bốn nghĩa

| Nghĩa | Ý nghĩa đối với mapping |
|---|---|
| Ngàm gắn cứng | Quan hệ camera–thân ít thay đổi, dễ mô hình hóa lắp đặt hơn. Nhưng thân nghiêng thì camera cũng nghiêng; không tự bảo đảm nadir hoặc chống rung. Đây là suy luận hình học. |
| Tiêu cự ổn định | Lens prime hoặc zoom giữ tiêu cự đã biết giúp quản lý mô hình camera. Agisoft ưu tiên fixed lens và hướng dẫn tách nhóm calibration khi dùng tiêu cự khác. |
| Focus ổn định | Khác tiêu cự. Không phải mọi camera phải khóa infinity: P1 hỗ trợ autofocus ở waypoint đầu hoặc calibrated infinity trong Route mode. |
| Hướng chụp kiểm soát | Bản đồ mặt bằng thường dùng nadir; dựng 3D cần ảnh xiên/đa hướng tùy đối tượng. Không có một góc chụp phù hợp mọi nhiệm vụ. |

Nguồn: [Agisoft capture](https://agisoft.freshdesk.com/support/solutions/articles/31000149337-general-image-capture-tips), [DJI P1 FAQ](https://enterprise.dji.com/zenmuse-p1/faq), [Pix4D acquisition](https://support.pix4d.com/hc/en-us/articles/202557459).

Digital zoom/crop nên bị vô hiệu hóa trong profile đo vẽ mặc định, trừ khi quy trình đã kiểm được hình học ảnh. Đây là đề xuất cho AERIS. RTK FIX là khái niệm riêng về nghiệm GNSS, không liên quan camera gắn fixed.

## Cần kiểm những gì thay vì chỉ hỏi ngàm?

- **Ảnh:** lens/sensor, kích thước ảnh, crop, calibration, độ nét, ISO/phơi sáng, rung, loại shutter và thời gian readout. Rolling shutter khác nhòe do phơi sáng; shutter cơ của các model không mặc nhiên tương đương nhau. [Pix4D rolling shutter](https://support.pix4d.com/hc/en-us/articles/208460436), [Sony shutter type](https://helpguide.sony.net/ilc/2390/v1/en/contents/0414H_shutter_type.html).
- **Hình học thu nhận:** góc thực, tốc độ, độ cao AGL, địa hình, GSD và chồng phủ thực. Đã bay đủ tuyến không đồng nghĩa chụp đủ ảnh. Địa hình cao/thấp hơn Home có thể làm overlap khác dự tính phẳng. [QGC Survey](https://docs.qgroundcontrol.com/master/en/qgc-user-guide/plan_view/pattern_survey.html).
- **Đồng bộ và trắc địa:** thời điểm phơi sáng, nguồn clock/offset, GNSS và pose, vị trí tương đối anten–IMU–camera, datum/epoch/chuẩn độ cao. Với gimbal, mô hình định vị trực tiếp phải xét tư thế thay đổi; bundle adjustment vẫn có thể ước tính pose ảnh mà không cần gắn cứng, nhưng không được bịa độ chính xác geotag.
- **Nghiệm thu:** GSD nhỏ hoặc RTK FIX không chứng minh sai số centimet. Cần checkpoint độc lập, tách khỏi điểm đã dùng hiệu chỉnh. [Pix4D GCP và checkpoint](https://support.pix4d.com/hc/en-us/articles/115000140963).

Ví dụ lý tưởng, không phải thông số Hera: v = 6 m/s, GSD = 0,02 m/pixel. Nhòe tịnh tiến xấp xỉ v × thời gian phơi / GSD: tại 1/1000 s là 0,3 pixel; tại 1/125 s là 2,4 pixel. Sai timestamp 0,1 s tương ứng 0,6 m dọc tuyến nếu dùng vị trí sai thời điểm. Các số không bao gồm rung, quay hoặc readout và không dự báo RMSE bản đồ.

## Hai hướng tích hợp cụ thể

### Camera Sony và 61T

Spec nội bộ giữ tại `hardware/herahub2/sources/9003513fef87f2f1.json`, Sheet1:C5/C41/C46/C50, nêu ILX-LR1, lựa chọn lens, shutter và focus. Đây là claim của spec HeraSight61; chưa xác nhận cấu hình 61T dùng trong buổi demo.

Sony ILX-LR1 có FOCUS/TRIGGER/EXPOSURE. ArduPilot phân biệt TRIG khi phát lệnh và CAM từ phản hồi theo cấu hình. Có thể nghiên cứu contract: camera ID, capture index, exposure event, clock/offset/uncertainty, GNSS/pose và file ảnh gốc/hash. Chưa biết dây, firmware hoặc API 61T đã cung cấp đường này. GPIO feedback cũng chưa chứng minh file ảnh đã lưu hoặc ảnh đạt chất lượng. [Sony terminal](https://helpguide.sony.net/ilc/2390/v1/en/contents/231h_power_control_terminal.html), [ArduPilot camera](https://ardupilot.org/copter/docs/common-camera-shutter-with-servo.html).

### TrueView 641 và LP360

User Guide v1.0 ngày 4/2/2026 mô tả PPK và yêu cầu chọn phương án base trước thu thập (trang 29). Hướng dẫn còn yêu cầu heading alignment trước/sau nhiệm vụ và chờ hoàn tất ghi dữ liệu trước tắt nguồn (trang 30–33). Chưa có bằng chứng các bước đó đã hoặc chưa được làm trong demo. Không tự chuyển động tác trong manual thành lệnh bay Hera khi chưa kiểm tích hợp.

Manual hỗ trợ firmware từ 2.7.2 và LP360 từ 2025.2; cần đối chiếu phiên bản demo. Cycle không luôn đồng nghĩa một chuyến bay. Tài liệu LP360 có workflow guest RTK, nên không được mở rộng hạn chế của một cấu hình TrueView thành “mọi GeoCue không nhận RTK”. [TrueView 641 guide](https://support.geocue.com/wp-content/uploads/2026/02/TrueView-641-User-Guide-V1-20260204-1.pdf), [LP360 import](https://support.geocue.com/LP360WebHelp/Contents/Inport_True_View_Cycle.htm).

AERIS có thể quản lý nhiều chuyến cùng raw GNSS/base, trajectory, calibration, phiên bản và trạng thái xử lý; kiểm thiếu/trùng thời gian rồi xuất theo cấu trúc hãng. Chỉ batch qua CLI/API đã xác minh; chưa cam kết gộp tùy tiện Cycle hoặc biến log RTK thành raw PPK. GNSS điều hướng Hera và GNSS của payload phải được hiển thị riêng.

## Hiện trạng AERIS và ưu tiên đề xuất

Đối chiếu chỉ đọc `app/core/survey.mjs`, contract/completion GEO14, HANDOFF09, PROTOCOL22, APROUTE28 và GCS34. Trạng thái host/SITL không phải nghiệm thu trên Hera.

| Ưu tiên | Công việc | Nền có sẵn và gap |
|---|---|---|
| P0.1 | Chốt đầu ra demo và bộ dữ liệu tham chiếu | Có record/review/handoff; thiếu ảnh/log và chỉ tiêu đo thực để xác định nguyên nhân. |
| P0.2 | Payload readiness và profile camera đo vẽ | Có discovery/routing với peers mô phỏng; cần 61T thật, lens/shutter/focus/gimbal/storage, ảnh test và feedback. |
| P0.3 | GNSS và phương án dự phòng | Có Home/datum/quality policy giới hạn; thiếu NTRIP/CORS/base/PPK thực, xác minh reference và chính sách khi suy giảm. |
| P0.4 | KML polygon/polyline → survey/corridor | Có polygon/grid/GSD/overlap và corpus QGC giới hạn; chưa thấy đường KML/corridor hoàn chỉnh trong phạm vi mã đã đọc. Nhập QGC.plan không đồng nghĩa nhập KML. |
| P0.5 | Đối chiếu thu nhận thực và review | Có file/hash và declared quality; thiếu capture provenance, blur/coverage thực, calibration và checkpoint. |
| P1 | Nhiều chuyến và xử lý PPK | Tận dụng handoff/stream/resume/quota; thêm catalog và processing job giữ nguyên raw. |
| P1 | 3D oblique và corridor theo địa hình | Tách kiểu thu dữ liệu khỏi 3D viewer; cần compiler/corpus, camera actuation, terrain và nghiệm thu thực. |

Đây là đề xuất thứ tự ưu tiên từ phản hồi mới, chưa sửa roadmap/SOT/candidate đang đóng băng. Phần lập kế hoạch KML/camera contract có thể chuẩn bị bằng mock; chứng minh thu ảnh/GNSS và độ chính xác vẫn cần thiết bị, dữ liệu thực và chuyên gia trắc địa.

AERIS nên điều phối thu nhận, kiểm chất lượng và bàn giao; xử lý ảnh nặng ban đầu qua workstation/engine chuyên dụng với adapter có version/job/log/manifest. ODM là ví dụ có GeoTIFF, point cloud, DSM/DTM; chưa được lựa chọn hoặc tích hợp. Không hứa handset tự tạo bản đồ đạt chuẩn từ một nút AI. [ODM outputs](https://docs.opendronemap.org/outputs/).

## UX cần thể hiện

**Chọn sản phẩm cần giao → Nhập vùng/tuyến → Chọn sensor/lens đã kiểm → Kiểm camera/GNSS/PPK → Thu nhận → Kiểm dữ liệu → Bàn giao.**

- Trước bay: tách “camera phản hồi”, “ảnh test đã đọc”, “correction đủ tươi”, “raw cho PPK đã ghi”, “chuẩn độ cao xác định”. UNKNOWN không hiện xanh; GNSS máy bay khác GNSS payload.
- Trong bay: map hiển thị footprint và vùng thiếu kèm nhãn dự kiến/quan sát. Số trigger, số feedback và số file đã nhận là ba số riêng.
- Sau bay: QA ảnh/chồng phủ khác QA độ chính xác. Có thể đề nghị refly vùng thiếu, người điều khiển duyệt nhiệm vụ mới. Không phát lệnh từ báo cáo hoặc LLM.
- Mất CORS/FIX: tuân theo policy đã kiểm; không ngầm đổi nguồn correction/datum hoặc ghi PPK-ready khi thiếu raw/base. Không áp một hành động HOLD/RTL cho mọi lỗi GNSS mà bỏ qua flight policy.

## Gói cần cho vòng xác minh tiếp

Camera/gimbal/lens/firmware và mode thực; ảnh gốc/EXIF; AP log, clock và exposure feedback; raw TrueView/Cycle/calibration/LP360 version; base log, tọa độ và chuẩn độ cao; plan KML; sản phẩm và quality report/checkpoint. Có thể dùng một gói demo hạn chế hoặc ẩn thông tin nhạy cảm. Trước khi có, các kết luận “do gimbal”, “camera không thể mapping”, “đạt centimet” đều chưa được chứng minh.
