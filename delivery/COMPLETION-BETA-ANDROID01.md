# BETA-ANDROID01: tích hợp nguồn và kiểm mock

Ngày07/11/2026. Cập nhật mới nhất: APK development có receiver đã được đóng gói vào candidate riêng; AVD đã tạo và cài mới/genesis Android đã kiểm thực đạt, đóng quản lý exit0. Android–SITL vẫn chặn ở prerequisite native G1. Xem `delivery/COMPLETION-BETA-ANDROID01-FRESH.md` và `evidence/betaandroid01/fresh-final-verification01.json`. Trạng thái milestone beta: **NOT READY**. Các phần dưới giữ diễn giải của giai đoạn code/mock và phục hồi, không được dùng thay cho kết quả mới hoặc nghiệm thu chuyến bay.

## Kết quả dùng được

- Khôi phục đúng6 đường dẫn Git được anh cho phép, tổng832.449byte:5font Barlow và bảng định nghĩa MAVLink. Không ghi đè file hiện hữu, không ký lại hay sửa lịch sử ENDURE. Receipt: `evidence/betaandroid01/restoration01.json`.
- Sau quyền bổ sung, đã khôi phục đủ10TAR lịch sử, tổng4.549.120byte, từ5nhóm SHA có bản sao khớp. Kiểm lại SHA của cả10đường dẫn đều đạt. Receipt riêng: `evidence/betaandroid01/legacy-restoration01.json`. Giữ nguyên plan/receipt cũ và ghi rõ sự cố thiếu đường dẫn; không tuyên bố đường dẫn gốc hiện diện liên tục.
- Chuẩn bị một bộ nguồn native cô lập gồm14file Java, manifest và protocol. Giữ ProductActivity, input, SAF và journal hiện có; thêm genesis cho cài mới và receiver phát triển được bảo vệ. Đã biên dịch chính xác bộ nguồn này với Android SDK.
- Nối companion → product server → product session trong `planning/betaandroid01`, tái sử dụng model nhiệm vụ và adapter hiện có. Không tạo thêm một bộ điều khiển bay khác.
- Sau AUTO được người vận hành xác nhận và adapter chấp nhận, observer theo dõi đúng run/session/boot/mission. Chỉ khi quan sát đủ NAV, quay về và hạ cánh/disarm, dữ liệu còn mới và RX đã được ghi bền vững, mới đi qua đường thu hồi quyền → review → đóng hồ sơ hiện có. Observer không phát lệnh bay.
- Kiểm lại trạng thái sau thời gian chờ ghi. Thay đổi phiên, mất quyền, thao tác manual chưa giải quyết, lỗi ghi hoặc dữ liệu quá hạn ngăn kết luận thành công. Không tự khôi phục quyền hoặc retry việc đóng lỗi.
- Sửa lỗi vòng đời cleanup trong bản cô lập: khi journal đã lỗi và task thu hồi quyền ném lỗi trước lần chờ bất đồng bộ đầu tiên, biến task có thể giữ promise lỗi và khiến lần cleanup sau lặp. Bản sửa công bố task rồi xóa đúng task trong `finally` của bên sở hữu.

## Đã kiểm

| Phạm vi | Kết quả | Giới hạn chứng cứ |
| --- | --- | --- |
| Product session và terminal observer |46/46ca Node đạt | Provider AP và writer giả lập; không chứng minh fsync hoặc chuyến bay thực |
| Polygon và corridor | Đi qua entry point thật từ lập nhiệm vụ đến review trong mock | Không cộng vào Android–SITL |
| Runner cài mới, profile/AVD và Guardian hook |16/16ca Python đạt | Mock transport; chưa cài hoặc mở Activity |
| Nguồn Android đã stage |14file Java biên dịch đạt | Chưa tạo APK của increment này |
| Fresh genesis và journal kế thừa | JVM/replay đạt; bộ journal kế thừa22ca/466assertion;6replay sai và3TAR sai bị từ chối | Host JVM, TAR mock và compile Android; chưa phải kiểm ART/Android |
| Pin nguồn stage |20/20khớp, không thiếu hoặc drift | Không phải chứng nhận sản phẩm |
| Closure legacy sau phục hồi |496/496khớp;0thiếu;0drift | Closure nguồn đạt; chưa đồng nghĩa toàn bộ artifact đủ |

Ca lỗi trong quá trình phát triển được ghi nhận: lần kiểm đầu có lỗi biến cục bộ trong helper mới và đã sửa; fault injection trên entry point phát hiện task cleanup bị giữ sau lỗi; một assertion ban đầu trông chờ lỗi gốc ở trường lỗi thứ cấp đã được sửa để kiểm lỗi gốc được latch trong terminal. Không dùng các lượt này làm bằng chứng Android. Các receipt stage01–04 và verification01–03 được giữ riêng.

## Vì sao chưa mở Android–SITL

Các lần trước, preflight chỉ đọc từ chối vì TAR lịch sử và APK candidate thiếu. Những đường dẫn này hiện đã được phục hồi đúng SHA, gồm bản APK:

`evidence/nativejournal17/candidates/418e0c1edd044433e8fc63f6d2bd64b22bcfc423740fdeeeefed52e353a27110/native.apk`

Sau yêu cầu bổ sung của anh, đã tìm đủ bản sao và phục hồi31đường dẫn artifact, tổng8.036.032byte theo đường dẫn. Kiểm cả11pool hiện đạt:41manifest,6.438tham chiếu file không còn lỗi; danh sách thành viên OLD15 không còn thiếu. Đã kiểm chữ ký cả3APK gốc và khôi phục cơ chế chia sẻ object chỉ đọc theo mã/receipt gốc, không hạ quota. Báo cáo trước khi phục hồi vẫn được giữ nguyên; chứng cứ hiện tại là `evidence/betaandroid01/artifact31-verification02.json`.

Resource screen sau phục hồi đã đạt `FRESH_RESOURCE_SCREEN_OK`. Profile AVD cài mới vẫn cần tối thiểu18.604.712.576byte, khoảng17,3GiB. Dung lượng artifact thực theo guard gốc là20.033.536byte, dưới trần22MiB. Đây chưa phải live runtime admission: cổng receiver từ chối APK tham chiếu cũ vì nó chưa chứa receiver của genesis cài mới; AVD cô lập cũng chưa được tạo. Cần đóng gói/chọn APK và candidate từ bộ nguồn mới, rồi kiểm admission thực tế trước khi khởi động. Dự toán giữ lại toàn chiến dịch vẫn là27.478.989.696byte theo tổng các trần, không phải dung lượng đã ghi.

Không mở emulator, SITL, Activity, lệnh ARM/AUTO hay build/ký APK mới trong increment này. Chỉ phục hồi các đường dẫn được phép, giữ receipt và kiểm đúng byte; không sửa lịch sử ENDURE. Không xóa đường dẫn bằng chứng để lấy quota. Scratch kiểm thử/biên dịch đã được xóa; không còn đường dẫn hardlink tạm.

## Các cổng còn lại

1. **G0:** closure nguồn, toàn vẹn artifact, chữ ký APK gốc và resource screen đã đạt; còn đóng gói/ký APK development mới, ràng buộc đúng runtime/profile và qua admission thực tế. Không dùng APK gốc thiếu receiver để thay thế bản mới.
2. **G1:** cài mới trên AVD được sở hữu, kiểm private TAR và registry head trước khi mở Activity; hai cold start.
3. **G2:** hai lượt Android–SITL ngắn đạt trước corpus3polygon+3corridor; cùng model qua upload/readback, AUTO, video/payload và review.
4. **G3:** mất link, AP reboot, Android restart; quyền không tự trở lại; SAF xuất/nhập và receiver độc lập.
5. **G4:** một khoảng600giây trên cùng APK/runtime/profile, có video/payload, không can thiệp và không cộng các lượt ngắn.

Giữ HostHealth100ms, deadline200ms, freshness250ms, đủ frame, fsync trước sensor, speedup1/cap500ms, các pool/quota cũ và guard nguồn/dung lượng. Không dùng PASS browser, ACK, mock hay elapsed time để thay thế nghiệm thu Android. Ảnh mô phỏng vẫn ghi `actualImages=0`.

## Kiểm lại

```sh
python3 -B planning/betaandroid01/verify.py
```

Lệnh chỉ kiểm host/mock/compile và preflight chỉ đọc, tạo receipt đánh số mới; không khởi động runtime. Kết quả code/mock và closure sau phục hồi: `evidence/betaandroid01/verification04.json`. Kết luận gate tổng hợp sau kiểm toàn bộ pool: `evidence/betaandroid01/post-restoration-integrity01.json`. Hướng dẫn nguồn: `planning/betaandroid01/README.md`. Kiểm này do cùng một agent chuyển vai xây dựng và xác minh; không có tuyên bố QA độc lập.
