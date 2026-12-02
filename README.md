# AERIS · Trạm điều khiển mặt đất cho UAV Hera

**AERIS** là phần mềm điều khiển và vận hành UAV (GCS) do Real-time Robotics (RtR) phát triển độc lập cho máy bay **Hera**. Đích cài đặt là tay cầm **HeraHub 2.0** (Android 13). Workflow đầu tiên là **khảo sát và lập nhiệm vụ**: vẽ vùng bay, sinh tuyến chụp, kiểm trước bay, bay AUTO, rồi nghiệm thu và bàn giao dữ liệu.

![Cockpit AERIS, màn hình Bay, giao diện tối](docs/screenshots/cockpit-fly-night.png)

*Cockpit màn hình Bay, chế độ tối, độ phân giải 1280×800 của HeraHub. Ảnh nền là ảnh minh họa do AI tạo, không phải ảnh camera thật; phiên trên màn hình là mô phỏng.*

> **Trạng thái 02/12/2026: engineering alpha.** Các hành trình đã chạy trên Android emulator với ArduPilot SITL thật, trong từng mốc riêng lẻ. Beta tích hợp chưa đạt. **Chưa chạy trên HeraHub hay máy bay thật.** Xem [đánh giá dự án](docs/ASSESSMENT-2026-12-02.md) và [trạng thái hiện hành](docs/STATE.md).

## Mục lục

1. [AERIS làm được gì](#aeris-làm-được-gì)
2. [Giao diện](#giao-diện)
3. [Nguyên tắc an toàn](#nguyên-tắc-an-toàn)
4. [Kiến trúc](#kiến-trúc)
5. [Bắt đầu](#bắt-đầu)
6. [Cấu trúc repo](#cấu-trúc-repo)
7. [Cách làm việc](#cách-làm-việc)
8. [Lộ trình](#lộ-trình)
9. [Giới hạn và giấy phép](#giới-hạn-và-giấy-phép)

## AERIS làm được gì

Bảng dưới ghi khả năng đã có bằng chứng và lớp kiểm tương ứng: **SITL** là ArduPilot thật với máy bay mô phỏng, **Android** là emulator, **Host** là kiểm trên máy tính.

| Khả năng | Đã có | Lớp kiểm |
|---|---|---|
| Lập nhiệm vụ khảo sát | Polygon và corridor WGS84, nhập KML, độ cao/tốc độ/chồng ảnh, tính GSD và số tuyến, nền OSM và DSM Copernicus | Host, Android |
| Trao đổi với QGroundControl | Nhập và xuất `.plan` (SimpleItem, Survey đã lưu), so khớp ngữ nghĩa trước và sau | Host, SITL |
| Nạp nhiệm vụ | Upload rồi **đọc lại từng item** và so khớp trước khi cho AUTO | SITL |
| Kiểm trước bay | 10 kiểm: link, vị trí, GPS, EKF, cảm biến, pre-arm, Home, firmware, phiên, cấu hình tham số | SITL |
| Bay | GUIDED, ARM, AUTO, HOLD, RTL, LAND; bay tay bằng cảm ứng ở LOITER với quyền điều khiển theo lease 200 ms | SITL, Android |
| Camera và gimbal | Tìm, chọn, cấp và thu hồi quyền payload; đặt góc gimbal; hai người vận hành bàn giao quyền | SITL, Android (payload tổng hợp) |
| Lỗi và phục hồi | Mất link, AP reboot, app restart: trạng thái chuyển UNKNOWN, không tự khôi phục quyền | SITL, Android |
| Hồ sơ bay | Journal ghi trước, hồ sơ mỗi lượt bay, xuất qua Android SAF, kiểm SHA từ dữ liệu gốc | Host, Android |
| Bàn giao dữ liệu | Gói dữ liệu lớn có checkpoint, tiếp tục sau mất kết nối; bên nhận kiểm lại từng byte và ghi quyết định nghiệm thu (chưa ký số) | Host |
| Mô phỏng bay | Vật lý quad 1.200 Hz vòng kín với ArduPilot, cảnh 3D, gió và tải | Host |

Chưa có: tích hợp SDK và phần cứng HeraHub, video và camera thật, RTK, bản đồ offline trên thiết bị, bay thật. Xem [yêu cầu sản phẩm v1](docs/product/BASELINE-v1.md), gồm 48 nhóm yêu cầu kèm hiện trạng từng nhóm.

## Giao diện

### Lập nhiệm vụ

![Lập nhiệm vụ khảo sát polygon](docs/screenshots/mission-plan.png)

Chọn Polygon, Corridor hoặc nhập KML; đặt độ cao AGL, tốc độ, độ chồng ảnh dọc và ngang, hướng tuyến. Thanh dưới hiển thị diện tích, GSD danh định và trạng thái. Nhãn góc dưới bên trái ghi rõ nguồn nền và giả định mặt phẳng.

![Workbench: khảo sát trên nền OSM và DSM](docs/screenshots/workbench-plan-dsm.png)

*Workbench web: vùng khảo sát trên nền OSM, profile địa hình DSM Copernicus 30 m, gói dữ liệu ngoại tuyến ghim SHA-256.*

### Kiểm trước bay

![Danh sách kiểm trước bay](docs/screenshots/preflight.png)

Mỗi mục kiểm có trạng thái và lý do. Màn hình ghi rõ phạm vi: diễn tập tổng hợp, vùng trời và vật cản thật chưa được xác minh.

### Bay AUTO với video và payload trên Android

![Android emulator: AUTO trên SITL với video tổng hợp và điều khiển gimbal](docs/screenshots/android-auto-payload.png)

*Android emulator, ArduPilot SITL ở chế độ AUTO. Video và camera là nguồn tổng hợp, có nhãn "ảnh thực 0"; gimbal phản hồi pitch −90°.*

### Hai người vận hành

![Phi công và người vận hành payload bàn giao quyền camera](docs/screenshots/two-operators.png)

Phi công và người vận hành payload có quyền riêng: nhận, yêu cầu, thu hồi, đề nghị và chấp nhận bàn giao. Thông báo cuối màn hình: gửi lệnh và quan sát phản hồi không chứng minh thực thi.

### Đánh giá kết quả

![Đánh giá độ phủ và hình ảnh](docs/screenshots/android-review.png)

Độ phủ dự kiến, số ảnh tổng hợp đạt tiêu chí, số ảnh camera thật (hiện là 0), vị trí chưa có bản ghi.

### Mô phỏng 3D

![Bãi huấn luyện mô phỏng, chế độ LOITER](docs/screenshots/sim-training-range.png)

*Bãi huấn luyện: ArduPilot vòng kín với vật lý tham chiếu, preflight đủ 10 mục, bay tay bằng bàn phím hoặc cần ảo.*

![Flight Studio trên Android](docs/screenshots/flight-studio.jpg)

*Flight Studio trên Android: pose lấy từ vật lý vòng kín. Model CesiumDrone (Ed Mackey, AGI, CC BY 4.0). Quad tham chiếu 3 kg, chưa hiệu chuẩn theo Hera.*

## Nguyên tắc an toàn

Các nguyên tắc này được thực thi trong mã và có test, không chỉ ghi trong tài liệu.

- **ACK không phải là thực thi.** Lệnh chỉ thành công khi có ACK và một quan sát mới sau ACK cho thấy máy bay đã đổi trạng thái.
- **Đọc lại trước AUTO.** Nhiệm vụ phải upload, đọc lại từng item và khớp nội dung đã gửi, kể cả cách ArduPilot làm tròn độ cao.
- **Không tự thử lại lệnh bay, không tự khôi phục quyền.** Sau mất link, reboot hoặc restart, người vận hành phải xem lại nguồn và cấp quyền lại.
- **Dữ liệu cũ thì không ra lệnh.** Heartbeat tối đa 3 giây, input cảm ứng 200 ms, clock 250 ms, cấu hình tham số 30 giây.
- **Mô phỏng luôn gắn nhãn.** Video, ảnh và payload tổng hợp được ghi rõ là tổng hợp; kết quả SITL không chứng nhận máy bay thật.
- **Bằng chứng không sửa được.** Mỗi kết quả ghim SHA-256; test chưa chạy ghi NOT_CHECKED.

## Kiến trúc

Cấu hình bàn mô phỏng hiện tại:

```mermaid
flowchart LR
  subgraph Android["Android emulator (HeraHub về sau)"]
    APK["APK AERIS<br/>WebView cockpit, journal thao tác"]
  end
  subgraph Host["Máy host"]
    NODE["Host companion (Node)<br/>giao diện, compiler nhiệm vụ, MAVLink"]
    MEDIA["Camera giả lập<br/>cổng 8895"]
    HUB["TransportHub (Python)<br/>chuyển tiếp nguyên byte, journal, điểm cắt link"]
    FDM["Backend vật lý<br/>quad 1.200 Hz"]
  end
  AP["ArduCopter 4.7.1 SITL<br/>Docker"]
  APK -- "HTTP 8896" --> NODE
  APK -- "video" --> MEDIA
  NODE -- "MAVLink, TCP 5961" --> HUB
  HUB -- "TCP 5963" --> AP
  AP -- "JSON FDM, UDP 9012" --> FDM
```

Hiện logic bay chạy trong host companion. Để chạy trên HeraHub, logic này phải chuyển vào APK; đề xuất nằm trong [ADR-117](docs/ADR-117-ON-DEVICE-FLIGHT-LOGIC.md), dự kiến ở milestone M3.

**Hai làn chạy** ([ADR-116](docs/ADR-116-TWO-LANES.md)):

| | Làn nhanh `AERIS_LANE=fast` | Làn niêm phong (mặc định) |
|---|---|---|
| Dùng cho | Phát triển hằng ngày | Nghiệm thu bản ứng viên phát hành |
| Guard trên đường bay | Giữ nguyên | Giữ nguyên |
| Quỹ metadata, escrow, campaign | Không | Có |
| Kết quả có làm căn cứ nghiệm thu | Không | Có |

## Bắt đầu

Cần Node 22, Python 3.10 trở lên và một trình biên dịch C.

```sh
git clone https://github.com/nclamvn/aeris.git
cd aeris
git checkout takeover/2026-11-21

make -C stack check     # nguồn gốc byte, cú pháp, cổng import, 23 test; khoảng 10 giây
```

Workbench web (Plan → Fly → Review), không cần `npm install`:

```sh
npm start               # http://127.0.0.1:8788, API bay tắt
npm test                # một số test đọc dung lượng đĩa thật, cần ≥ 20 GiB trống
```

Workbench với ArduPilot SITL trong Docker, chỉ trên máy có binary SITL và Docker:

```sh
python3 tools/check_runtime.py
./tools/start_sitl.sh
npm run start:sitl      # Fly: kết nối → preflight → nạp và đọc lại → GUIDED → ARM → AUTO
```

Chạy Android emulator cùng SITL hiện cần máy bằng chứng của dự án (APK development, AVD, khóa ký). Lệnh một bước `make sim-smoke` là việc của milestone M1.3.

## Cấu trúc repo

| Thư mục | Nội dung |
|---|---|
| `stack/` | **Thân chính.** Runtime host (Python), host companion (Node), nguồn app Android, kernel vật lý. Dựng từ bản niêm phong; mọi sửa đổi ghi trong `stack/CHANGES.json`. [Chi tiết](stack/README.md) |
| `app/`, `services/`, `tools/`, `tests/` | Workbench web: lập nhiệm vụ, kết nối SITL, hồ sơ, bàn giao dữ liệu, đóng gói và cập nhật |
| `docs/` | ADR, hợp đồng từng mốc, runbook, [STATE](docs/STATE.md), [yêu cầu sản phẩm](docs/product/BASELINE-v1.md), ảnh màn hình |
| `delivery/*.md` | Báo cáo nghiệm thu từng mốc |
| `sot/` | Nguồn sự thật của dự án (quyết định, BOM, thông tin Hera) |
| `hardware/`, `research/` | Hồ sơ HeraHub 2.0 và BOM Hera; nghiên cứu nguồn công khai |
| `reference/`, `geodata/` | Đặc tả MAVLink và ArduPilot; dữ liệu OSM và DSM đã ghim |
| `evidence/` | Fixture test và gói bằng chứng chọn lọc |

Các thư mục mốc cũ (`planning/`, `pilot/`, `native/`, `aeris_runtime/`) nằm nguyên vẹn trong tag `archive/pre-takeover`:

```sh
git show archive/pre-takeover:planning/betarc01/FRESH-INSTALL-BETA.md
git worktree add ../aeris-archive archive/pre-takeover
```

## Cách làm việc

- **Một việc mở tại một thời điểm.** Mỗi mốc đi qua TIP (đặc tả), Build, Verify độc lập, rồi báo cáo COMPLETION ghi rõ đạt gì và chưa kiểm gì.
- **Quyết định kiến trúc có ADR** trong `docs/`. Sửa một file niêm phong trong `stack/` phải ghi vào `stack/CHANGES.json` kèm ADR.
- **`make -C stack check` trước mỗi commit.** CI GitHub Actions chạy lệnh này trên mọi push và pull request.
- **Không nới guard an toàn, không xóa bằng chứng.** Đọc [AGENTS.md](AGENTS.md) trước khi sửa mã.

## Lộ trình

| Milestone | Kết quả | Cổng ra | Trạng thái |
|---|---|---|---|
| **M1** Nền hợp nhất | Một thân mã, một lệnh kiểm, bay khói Android–SITL | Cài mới → READY 5/5; bay khói ≤ 15 phút | Đang làm: M1.1, M1.2 xong |
| **M2** Beta mô phỏng | Một bản build qua nhiệm vụ lặp lại, ca lỗi, 600 giây bay | Cổng G1–G4 trên cùng một APK; tag `beta-rc1` | Chưa bắt đầu |
| **M3** Đủ P0, logic bay trên thiết bị | Geofence, vùng trời, bản đồ offline, RTK, video; APK tự bay | Mọi P0 khảo sát có bằng chứng Android + SITL | Chưa bắt đầu |
| **M4** Thiết bị thật | HeraHub, HIL, bay thử có kiểm soát | RtR nghiệm thu bay | Cần HeraHub và SDK |

## Giới hạn và giấy phép

- Phần mềm đang ở giai đoạn phát triển, **không dùng để điều khiển máy bay thật**. Không có chứng nhận an toàn nào.
- Các tham số mô phỏng (vật lý quad, failsafe thử nghiệm) không phải tham số mặc định của Hera.
- Mã nguồn thuộc Real-time Robotics, repo private. Thành phần bên thứ ba giữ giấy phép riêng: ArduPilot (GPL v3, chỉ dùng binary SITL, không kèm trong repo), định nghĩa MAVLink, font IBM Plex Sans và Barlow (SIL OFL), model CesiumDrone (CC BY 4.0), dữ liệu OpenStreetMap (ODbL), Copernicus DEM. Xem [PACK15-LICENSES](docs/PACK15-LICENSES.md).
