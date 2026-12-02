# AERIS · STATE

Cập nhật 02/12/2026. Đây là điểm vào đầu mỗi phiên làm việc; giữ dài tối đa một trang.

## Đang ở đâu

- Milestone: **M1 · Nền hợp nhất**. M1.1 thân chính (24/11), M1.2 hai làn và `make check` (24/11), dọn cây Git (02/12, ADR-118). Còn M1.3.
- Nhánh: `takeover/2026-11-21`, theo dõi `origin/takeover/2026-11-21`.
- Trạng thái sản phẩm không đổi: engineering alpha, beta Android–SITL NOT READY, G1–G4 chưa qua. Chưa đổi hành vi mã nào.
- Kế hoạch: tài liệu "AERIS · Kế hoạch tiếp quản và lộ trình milestone" trong Project AERIS (M1–M4).

## Dọn nợ kỹ thuật (02/12)

- Đánh giá dự án cho nhóm: `docs/ASSESSMENT-2026-12-02.md`.
- Tag `archive/pre-takeover`; gỡ `planning/`, `pilot/`, `native/` (trừ `diagnostic`), `aeris_runtime/`, `delivery/<thư mục con>` khỏi HEAD. File trên đĩa không đổi. ADR-118.
- `make -C stack check` chạy được trên bản clone sạch (kiểm byte theo manifest và sổ thay đổi); CI GitHub Actions.
- Khôi phục lại 145 file bị xóa ngày 27/11 11:00 UTC, khớp blob 145/145. Nguyên nhân chưa rõ.
- README mới cho nhóm; README cũ ở `docs/history/`.

## M1.2 đã làm (24/11)

- Hai làn chạy (ADR-116): `AERIS_LANE=fast` cho đường bay host không cần escrow; mặc định vẫn là làn niêm phong. Năm file trong `stack/CHANGES.json`.
- Bổ sung host companion Node (95 file) vào `stack/`; tổng 394 file niêm phong.
- `cd stack && make check`: PASS trong khoảng 9 giây (nguồn gốc byte, cú pháp, cổng import, 23 test).
- Đường bay host import ở làn nhanh với 25 module; toàn bộ 169/189 module, 20 module còn lại chỉ dùng cho làn niêm phong.
- Phát hiện F-1: lệch dialect MAVLink giữa bộ quan sát Python và codec JS cho 3 message nhiệm vụ. Chưa sửa.
- Phát hiện kiến trúc: APK đang dùng là vỏ mỏng, logic bay nằm trong host companion trên Mac. Đề xuất ADR-117, chờ chủ dự án.
- Smoke backend làn nhanh: NOT_CHECKED vì đĩa Mac dưới sàn 10,25 GiB.

## M1.1 đã làm (24/11)

- `stack/` dựng từ base `99a987c3…` + chuỗi 10 capsule tới `b2efcc48…`, cộng bao đóng import 60 file và 18 nguồn Android của APK `6ead6b3d…`. 302 file, đúng byte. Xem `stack/README.md`, `docs/ADR-115-ONE-TRUNK.md`.
- `build_stack.py --check`: 0 sai lệch. Import cô lập: 157/187 module.

## A0 đã làm (21/11)

- Commit 7.341 file mới (86 MiB) và 34 file sửa thành 5 commit theo nhóm. Không dùng `git add -A`, không ghi file vắng thành xóa.
- Khôi phục 146 file Git theo dõi đang vắng từ HEAD (45,3 MiB), 0 sai lệch blob. Biên nhận: `docs/takeover/restore146-receipt.json`.
- Kiểm kê `evidence/`, `.local/`, `runtime/`: `docs/takeover/storage-inventory.json`. Chỉ đề xuất, chưa di chuyển hay xóa file nào.
- Bản đồ mã đang sống: `docs/LIVE-MAP.md` (v0, có mục chưa kiểm).

## Số đo nền

- `npm run check`: đạt.
- `node --test tests/*.test.mjs` trong VM Linux aarch64: 379/387 đạt ở lượt 2 (378 ở lượt 1). 8 ca hỏng liên quan dự trữ đĩa, Seatbelt và bootstrap; nghi do đĩa sát sàn và khác macOS, **chưa xác minh**. Chưa chạy trên macOS.
- Đĩa trống 23 GiB / 461 GiB. Sàn admission 20 GiB.

## Môi trường

- VM của Claude: Node 22, Python 3.10, Java 11 (chỉ JRE), make, git. **Không có** docker, adb, emulator, javac.
- Hệ quả: test JS và mock Python chạy được trong VM. Build APK, SITL Docker và Android emulator phải chạy trên macOS của chủ dự án.
- Runtime ghi trong mã dùng `python3.14` của Homebrew; VM có 3.10. Tương thích NOT_CHECKED.

## Việc kế tiếp (M1.3, đóng M1)

- `make sim-smoke`: đưa `ap_supervisor`, `supervisor`, `emulator` sang làn nhanh; một lệnh chạy cài mới → Activity → SITL → polygon ngắn → hạ cánh → xuất hồ sơ.
- Đo F-1 trên SITL rồi quyết định sửa bảng dialect.
- Cần chủ dự án: giải phóng đĩa Mac lên ít nhất 40 GiB; quyết ADR-117; gửi kết quả `npm test` trên macOS.

## Quy tắc không đổi

Đọc `AGENTS.md`. Không nới guard. Không xóa bằng chứng. Test chưa chạy ghi NOT_CHECKED. Push, tag, ký APK và mọi thao tác thiết bị cần chủ dự án duyệt.
