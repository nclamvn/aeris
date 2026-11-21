# AERIS · STATE

Cập nhật 21/11/2026. Đây là điểm vào đầu mỗi phiên làm việc; giữ dài tối đa một trang.

## Đang ở đâu

- Mốc hiện tại: **A0 · Bảo toàn tài sản**, phần trong repo đã xong, còn chờ hai quyết định của chủ dự án (push, chuyển bằng chứng).
- Nhánh làm việc: `takeover/2026-11-21`, tách từ `integration/beta-sim` tại `e8bf9f6`. Chưa push.
- Trạng thái sản phẩm không đổi: engineering alpha, beta tích hợp Android–SITL NOT READY, G1–G4 chưa qua. A0 không sửa hành vi mã nào.
- Kế hoạch tổng: tài liệu "AERIS · Kế hoạch tiếp quản và lộ trình milestone" trong Project AERIS (mốc A0–A8).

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

## Chờ chủ dự án

1. Cho phép push `takeover/2026-11-21` lên `origin`.
2. Cho phép chuyển 36 mục bằng chứng nguội (8,6 GiB) ra ổ ngoài sau khi bản sao đã kiểm SHA. Lưu ý: việc này đưa đĩa trống lên khoảng 31 GiB, chưa tới mục tiêu 40 GiB; phần còn lại nằm ngoài repo.
3. Chấp nhận mô hình hai làn chạy (A2) và tái cấu trúc repo (A1).

## Việc kế tiếp

- Soạn TIP A1 "Một thân cây". Đầu vào quan trọng nhất: runtime mới nhất không tồn tại dưới dạng một thư mục, xem LIVE-MAP.
- Xác minh 8 ca test hỏng trên macOS.

## Quy tắc không đổi

Đọc `AGENTS.md`. Không nới guard. Không xóa bằng chứng. Test chưa chạy ghi NOT_CHECKED. Push, tag, ký APK và mọi thao tác thiết bị cần chủ dự án duyệt.
