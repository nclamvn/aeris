# AERIS · Đánh giá dự án

02/12/2026 · Kiến trúc sư trưởng (Claude), cho nhóm RtR.

**Kết luận.** Lõi kỹ thuật của AERIS vững và có kỷ luật an toàn hiếm gặp, nhưng dự án chưa giao được một bản build chạy trọn hành trình bay mô phỏng. Từ 04/11 đến 24/11, tiến độ bị chặn ở hạ tầng nghiệm thu chứ không phải ở tính năng bay. Đợt tiếp quản đã gỡ nút chặn về kiến trúc và dọn cây mã; bước kế tiếp là chạy lại hành trình Android–SITL trên thân chính mới.

## Hiện trạng

| Hạng mục | Trạng thái |
|---|---|
| Giai đoạn | Engineering alpha. Beta tích hợp Android–SITL: NOT READY (cổng G1–G4 chưa qua) |
| Mốc READY gần nhất | AUTO-SURVEY02 (06/11): hai nhiệm vụ AUTO giả lập trên cockpit trình duyệt, ArduCopter 4.7.1 SITL thật; nhịp mô phỏng 0,96–0,97× |
| Phần cứng | Chưa chạy trên HeraHub hay Hera; chưa có SDK |
| Thân mã | `stack/`: 394 file niêm phong + 6 sửa đổi có ghi sổ; `make check` khoảng 10 giây, 23 test |
| Workbench web cũ | `npm test`: 379/387 ngày 21/11 khi máy còn 23 GiB trống; 262/387 ngày 02/12 với 15,8 GiB. Các ca hỏng thêm đều báo sàn đĩa hoặc hệ quả của nó |

## Điểm mạnh nên giữ

- **Kỷ luật an toàn trong mã.** ACK không bao giờ được coi là thực thi; nhiệm vụ phải readback từng item trước AUTO; không tự thử lại lệnh bay; không tự khôi phục quyền sau mất link hay restart; quyền điều khiển cảm ứng theo lease 200 ms.
- **Bằng chứng truy được.** Mọi kết quả ghim SHA-256; test chưa chạy ghi NOT_CHECKED; báo cáo ghi rõ phạm vi và giới hạn.
- **Lõi đã kiểm trên SITL thật.** Codec MAVLink, compiler nhiệm vụ, QGC `.plan`, preflight 10 kiểm, journal ghi trước, proxy cắt link để thử lỗi, vật lý quad 1.200 Hz.

## Nợ kỹ thuật

| # | Nợ | Tác động | Trạng thái |
|---|---|---|---|
| N1 | Máy nghiệm thu (quỹ metadata, escrow, lease) nằm trên đường bay | Lượt `m7201` hỏng ở hạn 2 giây trước khi mở emulator; không bay thử được từ 04/11 | **Đã gỡ về kiến trúc** (ADR-116, làn nhanh). Chưa chạy trọn trên Mac |
| N2 | Không có thân mã: 52 bản sao runtime, runtime mới nhất chỉ tồn tại dưới dạng chuỗi capsule delta | Không biết bản nào đang sống; sửa một lỗi phải lần nhiều bản | **Đã dọn** (ADR-115, ADR-118) |
| N3 | Cây Git 24.529 file, 13.950 trong `planning/` | Nhóm không đọc được repo | **Đã dọn**: còn khoảng 3.860 file; cây cũ trong tag `archive/pre-takeover` |
| N4 | Không có lệnh kiểm chung và CI | Không phát hiện hồi quy | **Đã có** `make -C stack check` và GitHub Actions |
| N5 | 10 ngày công việc chưa commit; file theo dõi bị xóa hai lần (trước 21/11 và ngày 27/11) | Rủi ro mất mã | **Đã xử lý**: commit, push, khôi phục khớp blob. Nguyên nhân xóa ngày 27/11 nằm ngoài Git, **chưa rõ** |
| N6 | APK đang dùng là vỏ mỏng; logic bay chạy trong host companion trên Mac | Không thể triển khai lên HeraHub | Mở, đề xuất ADR-117 (đưa logic bay về APK ở M3) |
| N7 | F-1: codec MAVLink Python và JS lệch độ dài 3 message nhiệm vụ | Bộ quan sát có thể dừng giữa AUTO | Mở, có test khóa hiện trạng; đo trên SITL ở M1.3 |
| N8 | Ba codec MAVLink độc lập (JS, Python, Java) | Lệch ngữ nghĩa khó thấy | Một phần: vector vàng JS ↔ Python; Java ở M3 |
| N9 | Test workbench đọc dung lượng đĩa thật của máy | Kết quả `npm test` dao động 262–379/387 theo đĩa trống; không có baseline tin cậy | Mở: cần giả lập `statfs` trong test |
| N10 | Mã viết rất đặc, dòng tới 830 ký tự | Khó review | Mở, định dạng lại trong `stack/` sau khi có sim-smoke |
| N11 | Đĩa máy bằng chứng còn 14–16 GiB trống (02/12), dưới sàn admission 20 GiB | Runtime từ chối chạy | Mở, cần giải phóng ≥ 40 GiB |

## Lộ trình

| Milestone | Kết quả | Cổng ra | Trạng thái |
|---|---|---|---|
| M1 · Nền hợp nhất | Một thân mã, một lệnh build và kiểm, bay khói Android–SITL | Cài mới → READY 5/5; bay khói ≤ 15 phút | M1.1, M1.2 xong; còn M1.3 `make sim-smoke` |
| M2 · Beta mô phỏng | Một bản build qua nhiệm vụ lặp lại, ca lỗi, 600 giây bay, ngân sách hiệu suất | G1–G4 trên cùng APK; 10/10 lượt; tag `beta-rc1` | Chưa bắt đầu |
| M3 · Đủ P0, logic bay trên thiết bị | Geofence, vùng trời, bản đồ offline, RTK, video; APK tự bay không cần host | Mọi P0 khảo sát có bằng chứng Android + SITL; tag `beta-2` | Chưa bắt đầu |
| M4 · Thiết bị thật | HeraHub, HIL, bay thử có kiểm soát | Đo lại trên thiết bị; RtR nghiệm thu bay | Cần HeraHub và SDK |

## Cần nhóm và chủ dự án

1. Giải phóng đĩa máy bằng chứng lên ít nhất 40 GiB và tìm nguyên nhân sự kiện xóa file ngày 27/11 (khoảng 18:00 giờ Việt Nam).
2. Quyết ADR-117: đưa logic bay về APK ở M3.
3. Thời điểm có HeraHub, SDK, và người chịu trách nhiệm an toàn bay thử.
4. Một người trong nhóm review độc lập `stack/CHANGES.json` và ADR-115 đến ADR-118.

## Tài liệu

[STATE](STATE.md) · [ADR-115 thân chính](ADR-115-ONE-TRUNK.md) · [ADR-116 hai làn](ADR-116-TWO-LANES.md) · [ADR-117 logic bay trên thiết bị](ADR-117-ON-DEVICE-FLIGHT-LOGIC.md) · [ADR-118 dọn cây](ADR-118-TRUNK-CLEANUP.md) · [Yêu cầu sản phẩm v1](product/BASELINE-v1.md)
