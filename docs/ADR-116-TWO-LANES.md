# ADR-116 · Hai làn chạy: làn nhanh và làn niêm phong

24/11/2026 · Chấp nhận (chủ dự án đồng ý ngày 24/11/2026).

## Bối cảnh

`TransportHub`, tiến trình host chuyển tiếp MAVLink giữa app và ArduPilot, bắt buộc dùng `MetadataBudget` của làn nghiệm thu. Module này kéo theo 141 module khác (campaign, escrow, inventory, product_runtime…). Vì thế mọi lượt chạy, kể cả lượt phát triển, phải qua toàn bộ máy nghiệm thu; lỗi `m7201` (hạn 2 giây của metadata entry) chặn cả chuyến bay thử.

`TransportHub` chỉ dùng bốn thứ của budget: `evidence`, `require_real_actor()`, `publication(deadline_ns)` và `_deadline(ns)`.

## Quyết định

1. Biến `AERIS_LANE` chọn làn. Mặc định là `sealed`, nên hành vi cũ không đổi khi không đặt biến.
2. Làn `fast` dùng `LocalPublicationBudget`: một publication tại một thời điểm cho mỗi gốc bằng chứng, publication muộn quá 250 ms thì **thất bại** (không thử lại, không gia hạn), gốc bằng chứng không được có symlink. Sàn đĩa và dự báo theo từng lần ghi vẫn do `DiskGuard` của journal giữ, không đổi.
3. Làn `fast` cấm đặt `AERIS_CANDIDATE_DIR`. Định danh native lấy từ manifest base, đối chiếu với `stack/MANIFEST.json` (APK `6ead6b3d…`).
4. Kết quả làn nhanh không bao giờ là bằng chứng nghiệm thu. Chỉ làn niêm phong được dùng cho tuyên bố nghiệm thu.

## Thay đổi mã (ghi trong `stack/CHANGES.json`)

| File | Thay đổi |
|---|---|
| `aeris_runtime/lane.py` | Mới: chọn làn, định danh native cho làn nhanh |
| `aeris_runtime/fast_budget.py` | Mới: budget làn nhanh |
| `aeris_runtime/foundation/transport.py` | Chọn loại budget theo làn; làn niêm phong vẫn kiểm đúng kiểu `MetadataBudget` |
| `aeris_runtime/backend.py` | Chỉ import `g3_retirement` khi cấu hình có gốc điều khiển G3; hành vi giữ nguyên |
| `aeris_runtime/identity.py` | Làn nhanh lấy định danh native từ manifest base |

## Đã kiểm

- `make check` (trong `stack/`): nguồn gốc byte, cú pháp Python và Node, cổng import, 23 test. Khoảng 9 giây.
- Đường bay host (backend, transport, clock owner, frame adapter, journal, vật lý) import ở làn nhanh với 25 module, không nạp `metadata_budget`.
- Làn niêm phong vẫn từ chối budget không phải `MetadataBudget` (có test).
- Kernel vật lý build từ `sim/kernel/kernel.c` khớp tham chiếu Python, sai lệch tương đối tối đa 3,6×10⁻¹⁴ trên 46.800 mẫu (Linux, Python 3.10).
- Guard đĩa làn nhanh từ chối đúng khi đĩa dưới sàn (10,24 GiB so với 10,25 GiB), hai lần.

## Chưa kiểm

- Backend chạy hết vòng đời ở làn nhanh: NOT_CHECKED, vì đĩa máy chủ dưới sàn.
- `ap_supervisor`, `supervisor` và `emulator` vẫn kéo theo máy nghiệm thu (139–158 module). Đưa chúng sang làn nhanh là việc của M1.3 (`make sim-smoke`).

## Phát hiện F-1

Bảng dialect của bộ quan sát Python khai độ dài tối đa nhỏ hơn bản JS cho MISSION_CURRENT (6 so với 18), MISSION_COUNT (5 so với 9) và MISSION_ACK (4 so với 8). Bản JS theo `common.xml` có trường mở rộng; CRC extra giống nhau. Frame dài hơn sẽ làm framer Python dừng với `PAYLOAD_LENGTH`. Chưa thấy lỗi này trong báo cáo JSON đã lưu. Cần đo trên SITL ở M1.3 trước khi sửa bảng dialect.
