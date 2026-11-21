# NATIVECOCKPIT15: chuẩn bị đạt, ứng dụng trên emulator chưa nghiệm thu

Đã chuẩn bị một bộ APK–host–profile xác định được bằng SHA, không mở web cũ
hoặc mock riêng để thay native. APK vẫn là bản development đã có, không build
hay ký lại. Frontend thật của ProductHost và bridge trong APK đã được đối chiếu.

## Lượt thực tế và chỉ dẫn mới

Candidate N15 đã qua source/mock và screen admission. Lượt cài mới đi qua
supervisor/launcher thật nhưng bị `POLYGON_CURRENT_DISK` chặn trước khi tạo
registry writer, slot m6401 hoặc AVD. Root exit1, controller và Root đã vắng mặt,
stdout/stderr/terminal được giữ đủ theo SHA. Free đọc sau đó là 19,29 GiB; không
coi đó là số đo chính xác tại phép kiểm bị từ chối. Stage cần khoảng 21,53 GiB.

Sau khi được hỏi về điều kiện host, anh Lâm chọn **chỉ hoàn tất phần chuẩn bị**.
Không mở lại Android hoặc SITL. Không sử dụng lại receipts của lượt đã từ chối.

## Bộ kế nhiệm đã chuẩn bị

Thư mục chính: [nativecockpit15r1](../nativecockpit15r1/README.md).

- APK `vn.rtr.aeris.betasim09`, Activity `vn.rtr.aeris.mission.ProductActivity`.
- APK SHA `6ead6b3d0173d94a35c77d60748225bf10fb337fc1ed60eee389f1e3c7b8d20f`.
- Host R1 SHA `088065d8fc71caf9340a91031318475323e81f657eba38cb83933b874bbc0a0b`.
- Manifest chung nối APK/source identity, host, supervisor, loader, profile và
  frontend. DEX chứa đúng Activity và hai bridge native; source pins khớp.
- Projection native thật có Plan, preflight, Fly, review, không chèn bridge mock.
- `launch.py --inspect` kiểm định danh/budget và namespace mới mà không tạo actor.
- `launch.py --execute-next` là đầu vào để tiếp tục sau này, vẫn gọi preflight và
  supervisor đã khóa, chỉ chạy bước kế tiếp, không tự retry hoặc tạo gate PASS.

Profile qualification đang giữ cấu hình headless `-no-window`. Chứng cứ UI cần
được lấy từ Android thật qua phép đọc màn hình/quan sát đã cho phép; không được
dùng DOM browser để tuyên bố đã xem native. Chưa nghiệm thu cửa sổ mirror/live
UI để anh thao tác trực tiếp. Không đổi argv/profile để vượt guard hiện có.

## Đã kiểm và chưa kiểm

| Kiểm chứng chuẩn bị R1 | Kết quả |
|---|---|
| APK/source identity, host/supervisor/profile và UI | PASS định danh/cấu trúc |
| Capture lifecycle | 12 test PASS |
| Scope/role order/budget/codec | 15 nhóm PASS, giữ 35 lease |
| Cold reader | PASS 13 checkpoint/13 commit, future bytes khớp |
| Receiver transaction | 4 ca mock PASS |
| CLI ngoài phạm vi | 6 ca từ chối PASS |
| Allocation walker | 6 nhóm PASS |
| Guard client | 7 ca PASS, giữ ranh giới100ms và các kiểm xác thực |
| Storage transaction | 5 ca commit/rollback/sai byte PASS |
| Launcher chuẩn bị | 6 ca PASS, có namespace chưa tồn tại/sai SHA/thiếu đĩa |
| Admission đầy đủ R1, cài mới, cold boot, mở Activity | NOT RUN theo chỉ dẫn mới |
| Bốn màn native, video/payload, SAF/restart trên R1 | NOT_CHECKED |

Không cộng test mock thành chứng nhận beta. Chưa có bằng chứng mọi tính năng
lịch sử đã được hợp nhất và thao tác xuyên suốt trong một phiên Android của R1.

## Bảo toàn

Kiểm lại 13.583 file bảo vệ và fingerprint các mốc trước: không đổi byte.
Giữ đủ 35 lease lỗi, 4.941.826 byte; hoàn quỹ0. Giữ nguyên ENDURE và log cũ.
Không tăng trần, không khôi phục quyền, không archive/xóa journal.

Tổng artifact R1 gồm dự phòng: 42.303.488 / 42.356.736 byte, còn dư53.248 byte,
dự phòng vẫn đủ5MiB. Tối ưu lưu trữ hai lượt đã tiết kiệm143.360 byte bằng nén
trong suốt các manifest: byte/SHA/mode/mtime giữ nguyên, inode/cờ nén thay đổi.

Mọi guard100/200/250ms, inventory2s, đĩa/nguồn, giữ frame, fsync trước sensor,
speedup1/cap500ms được giữ. Scratch mock đã xóa; không sao chép toàn bộ dự án,
không cài dependency, không tạo build cache hoặc Docker image mới.

**Kết luận:** phần chuẩn bị được xác minh. Milestone native tích hợp trên
emulator vẫn **NOT READY**, chưa báo hoàn tất hành trình sản phẩm.

Chi tiết máy kiểm: [integrity.json](integrity.json). Phân vai Contractor,
Builder, Verify được thực hiện trong một agent, không phải QA độc lập.
