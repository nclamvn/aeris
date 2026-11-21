# AERIS native: bộ chuẩn bị APK–host đồng bộ

Trạng thái: **chuẩn bị code/mock đạt; Android runtime chưa nghiệm thu**.
Theo lựa chọn mới nhất của anh Lâm, không chạy emulator hoặc Android–SITL tiếp
trong lượt chuẩn bị này. Không có mock host hoặc bridge giả được mở thay native.

## Đúng ứng dụng và giao diện

APK hiện có: `vn.rtr.aeris.betasim09`, Activity
`vn.rtr.aeris.mission.ProductActivity`.

APK SHA-256:
`6ead6b3d0173d94a35c77d60748225bf10fb337fc1ed60eee389f1e3c7b8d20f`.

Shell Android dùng `NativeWB02` và `NativeFlightInput`, nạp UI tích hợp từ host
`http://127.0.0.1:8896`; media dùng cổng 8895. Đây là frontend được ProductHost
thực tế sinh ra, có bốn màn **Plan, preflight, Fly, review**. Bộ kiểm đã xác minh
projection native không chèn `mock-native.mjs`. Cổng 8788 và các `mock.html`
không thuộc bộ này. Không có trang preview được tạo để giả giao diện native.

[product-manifest.json](product-manifest.json) nối chính xác APK, source identity
trong APK, host ZIP, supervisor, loader, profile và frontend. Đây là chứng cứ
định danh/cấu trúc, không chứng minh ứng dụng đã chạy trên Android.

## Một đầu vào để kiểm và tiếp tục

Từ gốc repo, kiểm bundle mà không tạo slot, escrow hay actor:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -B planning/nativecockpit15r1/launch.py --inspect
```

Kết quả phân biệt rõ `diskPrecheckFits`, `fullAdmissionPerformed` và nghiệm thu
native. Kiểm nhanh đủ đĩa không thay admission đầy đủ. Script đã kiểm trường hợp
namespace chưa tồn tại, sai SHA, tham số mâu thuẫn và thiếu đĩa trước subprocess.

Khi được tiếp tục runtime, có thể gọi:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -B planning/nativecockpit15r1/launch.py --execute-next
```

Lệnh chỉ chọn **bước kế tiếp**, đi qua preflight và supervisor nguồn thật. Không
tự retry bước lỗi, không bỏ cổng, không tự khôi phục quyền, không giả gate PASS.
Sau từng bước cần kiểm chứng cứ gốc và cổng tương ứng trước khi tiếp tục.

| Thứ tự | Vai trò | Slot mới | Bằng chứng cần đạt |
|---|---|---|---|
| 1 | fresh-install | m6501 | Đúng APK, genesis, TAR/registry, đóng SDK bình thường |
| 2 | sdk-first | m6502 | Cold boot thứ nhất, hai mẫu và kiểm nguội |
| 3 | sdk-second | m6503 | Cold boot độc lập thứ hai, giữ nguyên private state |
| 4 | native-gate | r981 | UI Android thật, compile/lưu/review, restart, không phục hồi quyền |
| 5 | unused-maintenance | m6504 | Chỉ archive các thế hệ đóng/không input đã được kiểm, không xóa |
| 6 | polygon | r982 | AUTO SITL, video/payload, review/SAF và đóng đầy đủ |

Polygon bắt buộc `--image sha256:...` đã kiểm và `--gate-proof PATH#SHA` của G1
được kiểm nguội. `launch.py` từ chối nếu thiếu các đầu vào đó. Nó không tự tạo
biên nhận `ROOT_COLD_VERIFIED` từ exit 0 hoặc từ kết quả mock.

Yêu cầu stage hiện khoảng **21,53 GiB** trống, có cả sàn 10 GiB và dự phòng theo
policy đã khóa. Giữ đĩa ổn định trong toàn lượt. Power vẫn entry30/stop20; guard
100/200/250 ms, inventory2s, đủ frame, fsync trước sensor, speedup1/cap500ms giữ
nguyên. Khi recheck từ chối, giữ log và dừng, không sửa trần để ép chạy.

## Phạm vi nghiệm thu ứng dụng còn phải thực hiện

| Nhóm | Phần đã nối trong source chọn | Android hiện tại |
|---|---|---|
| Lập nhiệm vụ | KML polygon/corridor, datum, compile, coverage/ảnh dự kiến, workspace | NOT_CHECKED |
| Preflight | Xác nhận kế hoạch, trạng thái nguồn/quyền và các điều kiện bay | NOT_CHECKED |
| Fly | Native input/pads, telemetry, điều khiển theo quyền trong SIM | NOT_CHECKED |
| Video/payload | Nguồn media host, nhận/giải mã, camera/gimbal, chụp và peer payload | NOT_CHECKED |
| Review/lưu trữ | Đóng hồ sơ, kiểm byte/semantic, SAF, restart không khôi phục quyền | NOT_CHECKED |
| UI | Hai theme, các modal/workspace, trạng thái mất nguồn và các màn chính | NOT_CHECKED |

Sự có mặt của module không là nghiệm thu chức năng. Các trang quản trị/deployment,
QGC và công cụ nghiên cứu lịch sử không tự trở thành màn native bởi bộ này.
Không khẳng định mọi chức năng từng xây dựng đã hợp nhất hoặc đã đạt beta.
HeraHub, HID thật, SDK Phase One/Sony/thermal và vận hành drone thật chưa được
nghiệm thu trong phạm vi emulator này.

## Bảo toàn và ngân sách

Giữ candidate cũ, ENDURE, log và đủ 35 lease lỗi (4.941.826 byte), hoàn quỹ 0.
Giữ nguyên lượt NATIVECOCKPIT15 bị từ chối trước slot. Bản R1 chỉ dùng namespace
mới, chưa phát hành quyền và chưa mở runtime. Không build hoặc ký APK mới.

Tổng artifact sau đóng gói R1: 42.303.488 / 42.356.736 byte, gồm đủ dự phòng
5 MiB, còn dư 53.248 byte. Không tăng trần. Các manifest được nén trong suốt
theo transaction đã kiểm; byte đọc, SHA, mode và mtime cũ giữ nguyên, inode/cờ
nén thay đổi. Không xóa source, candidate hoặc bằng chứng.

Không chạy lại `build.py`, `compact.py`, `prepare_supervisor.py` hoặc các lượt
đã phát hành như một bài test lặp. Bằng chứng mock và kiểm toàn vẹn ở thư mục
này; lịch sử lượt bị chặn ở `../nativecockpit15/` và
`evidence/betarc01/reports/nativecockpit15-supervisor.*`.
