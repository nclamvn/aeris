# Overlay tiến độ COCKPIT66

Phụ lục mới cho roadmap CyberHawk; không viết lại SOT, receipts hay baseline đã đóng băng.

| Ưu tiên | Kết quả hiện tại | Gate còn mở |
|---|---|---|
| CY-RM05 — cockpit hai operator | Host/browser mock: chọn payload, owner, bàn giao camera/gimbal có xác nhận, review, lưu và cold restart | Android compile/ART/WebView, hai trạm vật lý, xác thực và phân xử quyền qua transport thực |
| Phase One | Tái dùng contract CYBER65; rõ model/API chưa biết; lệnh và feedback tổng hợp | Nhận model/serial/firmware/lens, SDK/API/vendor permissions, trigger/settings, timestamp và file thật |
| Nhiều payload | Replay 44 ca; chọn front/center/rear độc lập quyền; LiDAR bị khóa | Thiết bị thật, routing qua FC/radio, isolation/video/timing theo từng payload |
| Native runtime | Wrapper/manifest và asset isolation source chuẩn bị, browser persistence đã kiểm | Build development khi được phép, đủ headroom, emulator rồi HeraHub; kiểm lifecycle/input/video/persistence thực |
| Nhiệm vụ AUTO | Không thay đổi trạng thái PARTIAL của luồng trước | Hoàn tất gate Home/preflight/upload-readback/AUTO SITL theo roadmap riêng |
| ENDURE/phát hành | Không thay đổi candidate, selected, lịch sử hoặc acceptance | Nghiệm thu độc lập theo hồ sơ gốc; không suy ra PASS từ slice cockpit |

Thứ tự tiếp: (1) review workflow cockpit với kỹ sư; (2) chốt thông tin Phase One và mô hình quyền hai operator thật; (3) khi có ủy quyền build và dung lượng đủ, kiểm runtime Android; (4) mới nối transport thực, kiểm sai mục tiêu/mất quyền/mất liên kết trước hardware demo. Không chuyển mock/replay thành điều khiển thật bằng cách thay nhãn hoặc bỏ gate.
