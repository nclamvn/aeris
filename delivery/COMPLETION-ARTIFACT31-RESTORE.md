# Khôi phục31artifact và kiểm lại admission

07/11/2026. **Phục hồi và toàn vẹn: PASS. Runtime Android–SITL: chưa được admission. Beta vẫn NOT READY.**

Đã khôi phục đủ31đường dẫn được anh chỉ định, tổng8.036.032byte theo đường dẫn. Không build hoặc ký lại APK, không thay guard, không sửa lịch sử ENDURE hoặc bản bàn giao. Giữ receipt của các lần phát hiện thiếu và không tuyên bố các đường dẫn gốc hiện diện liên tục.

## Nguồn phục hồi

-21đường dẫn APK dùng bản gốc có SHA `eed4ba7851897af3fb57cd29005a84df41e39a5d97b5ae510baf02321ddc5c17` còn trong pool nativejournal17.
-10đường dẫn còn lại dùng4blob APK/input archive tìm được trong workspace `uav-runtime03`. SHA được đối chiếu với receipt build01/build02 cũ và manifest, không suy ra từ tên file. Workspace bản sao chỉ được đọc.
- Phục hồi theo hai đợt có intent và receipt riêng. Các đích đều không tồn tại trước khi ghi. Không ghi đè file người dùng hiện hữu.

Receipt hợp nhất: `evidence/betaandroid01/artifact31-restoration-final01.json`.

## Sửa cấu trúc lưu object trong chính phần phục hồi

Lần phục hồi byte đầu tiên tạo các bản sao rời. Phép kiểm tài nguyên sau đó ghi nhận26.808.320byte artifact, vượt trần22MiB. Không tăng trần hoặc bỏ pool.

Đã đối chiếu mã candidate gốc và receipt `native-object-reuse01.json`: hệ thống dùng hardlink cho nội dung chỉ đọc đã khớp SHA. Vì vậy27bản sao giống hệt vừa được tác vụ này tạo đã được chuyển nguyên tử về cơ chế chia sẻ object chỉ đọc này. Chỉ thay các bản sao của chính đợt phục hồi, kiểm SHA/mode trước và sau, không link vào source writable, không loại đường dẫn bằng chứng. Hai file duy nhất còn lại và hai object làm gốc được giữ nguyên.

Sau kiểm lại, dung lượng artifact thực tính đủ11pool, loại trùng đúng inode theo guard gốc, là20.033.536byte. Trần22MiB giữ nguyên; còn3.035.136byte. Receipt: `evidence/betaandroid01/artifact31-sharing01.json`.

## Kết quả kiểm

| Phép kiểm | Kết quả |
| --- | --- |
|31đường dẫn vừa khôi phục |31/31khớp SHA |
| Closure nguồn runtime |496/496khớp;0thiếu;0drift |
| Toàn bộ11pool |41manifest,6.438tham chiếu;0lỗi |
| Danh sách OLD15 bắt buộc | Không còn thành viên thiếu |
| Chữ ký APK gốc |3/3đạt với chứng thư development gốc đã ghi trong receipt |
| Cổng tài nguyên chỉ đọc | `FRESH_RESOURCE_SCREEN_OK`, không còn blocker tài nguyên tại thời điểm đo |
| Cổng receiver của APK được chọn | Bị từ chối: `FRESH_OWNER_FRESH_RECEIVER_IN_SELECTED_APK` |
| AVD cài mới cô lập | Chưa tồn tại |
| Android–SITL | NOT RUN, chưa qua admission runtime |

Lần kiểm chữ ký đầu tiên không chạy được vì công cụ chưa nhận Java runtime; không phải chữ ký APK lỗi. Đã trỏ công cụ tới JDK có sẵn, không cài thêm dependency, rồi3kiểm chữ ký đạt. Báo cáo lỗi đầu tiên được giữ tại `artifact31-verification01.json`; kết quả sau sửa môi trường tại `artifact31-verification02.json`.

Cổng tài nguyên là phép sàng lọc tham chiếu, không phải quyền mở runtime. APK tham chiếu cũ có chữ ký hợp lệ nhưng thiếu receiver của luồng genesis mới. Bộ nguồn mới đã stage/compile ở BETA-ANDROID01 chưa được đóng gói và chọn thành APK/candidate tương ứng. Không dùng APK cũ để lách cổng này hoặc mở một AVD không có hợp đồng sở hữu.

## Việc tiếp theo

Đóng gói bộ nguồn fresh-registry/native đã kiểm vào APK development và candidate cô lập; ràng buộc đúng source/runtime/profile. Sau khi kiểm chữ ký, quota, profile và admission thực tế đạt, mới tạo AVD được sở hữu, kiểm TAR/registry head trước Activity, hai cold start và lượt Android–SITL ngắn. Không chạy10phút trước khi lượt ngắn đạt.

Chưa thêm tính năng, chạy emulator/AP, gửi lệnh bay, sửa guard hoặc tạo chữ ký mới trong tác vụ phục hồi này. Không có scratch hoặc dependency mới cần giữ lại; các đường dẫn hardlink tạm đều đã được thay nguyên tử và không còn tồn tại.

Chứng cứ cuối: `evidence/betaandroid01/artifact31-verification02.json`.

Kiểm lại chỉ đọc:

```sh
python3 -B planning/betaandroid01/artifact31-verify.py
```

Kiểm do cùng một agent thực hiện; không có tuyên bố QA độc lập hoặc nghiệm thu beta từ kết quả phục hồi.
