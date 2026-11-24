# ADR-117 · Logic bay phải chạy trên thiết bị

24/11/2026 · **Đề xuất**, chờ chủ dự án quyết.

## Phát hiện

APK đang dùng (`vn.rtr.aeris.betasim09`, `6ead6b3d…`) là một vỏ mỏng: 18 file nguồn, tự mô tả "Isolated host-companion mock shell. No flight driver". Nó mở WebView tới `http://127.0.0.1:8896` và ghi journal thao tác chạm. Toàn bộ giao diện cockpit, compiler nhiệm vụ và codec MAVLink nằm trong host companion Node (95 file, khoảng 1 MB, `companion.mjs` và bao đóng import) chạy trên máy Mac.

Kiến trúc này phù hợp với bàn mô phỏng, nhưng HeraHub không có máy Mac đi kèm. Logic bay native đã từng có trong APK cũ: `native/mission-runtime` gồm `ControlAuthority` (lease 200 ms), `Mavlink.java` và `RcWire`, đã kiểm trên Android–SITL ở NATIVE98 và OPERATOR01.

## Đề xuất

- **M2** giữ kiến trúc host companion để đạt Beta mô phỏng nhanh nhất; báo cáo `beta-rc1` ghi rõ đây là cấu hình bàn mô phỏng.
- **M3** đưa logic bay về APK: dùng lại `ControlAuthority`, `Mavlink.java`, `RcWire` từ `native/mission-runtime`, chạy compiler nhiệm vụ trên thiết bị, giữ host chỉ cho SITL và ghi bằng chứng. Vector vàng MAVLink mở rộng sang codec Java.
- Cổng ra của M3 thêm một điều kiện: APK bay được nhiệm vụ khói mà không cần host companion.
