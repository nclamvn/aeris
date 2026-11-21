# BETA-ANDROID01: APK, candidate và Android cài mới

Ngày 07/11/2026. **APK/candidate và cài mới Android: PASS. Toàn bộ yêu cầu: PARTIAL; Android–SITL chưa được phép chạy qua cổng nhiệm vụ.**

## Đã hoàn tất

Đã build và ký riêng APK development có `FreshRegistryReceiver17`, dùng chứng thư development hiện có. Không tạo khóa mới, không ký production. APK chứa 14 lớp nguồn Java, manifest và protocol được kiểm từ bộ nguồn cô lập. Nguồn cũ, candidate cũ, dữ liệu bàn giao và lịch sử ENDURE được giữ nguyên byte.

| Artifact | Giá trị |
| --- | --- |
| APK | `evidence/nativejournal17/candidates/6ead6b3d0173d94a35c77d60748225bf10fb337fc1ed60eee389f1e3c7b8d20f.apk` |
| SHA256 APK | `6ead6b3d0173d94a35c77d60748225bf10fb337fc1ed60eee389f1e3c7b8d20f` |
| Kích thước APK | 156.275 byte |
| Package | `vn.rtr.aeris.betasim09` |
| Candidate | `4a7c5c71bdfdf3ad4778d719cf347384e907b25434eaacc11a45f5e896c6b116` |
| Nguồn runtime trong candidate | 163 file, đóng băng riêng |
| Nguồn native trong archive | 18 file, gồm 14 Java và các đầu vào build |
| Slot thực đã chạy | `evidence/betarc01/m1905` |

Validator mới có nhánh kiểm chính xác cho bản fresh, ràng buộc source pins, APK, input archive, nguồn receiver và identity trong APK. Nhánh kiểm nguồn native cũ vẫn giữ nguyên; không chấp nhận chỉ vì receipt tự khai có receiver. Bộ kiểm có 14 ca đã đạt, gồm chấp nhận bản cũ/bản mới và từ chối sai byte, nguồn thừa, nguồn đổi hoặc gắn cờ fresh vào bản cũ.

Đã tạo AVD ở home riêng `.local/betaintegrated01/fresh-registry17`, dùng SDK/image Android 13 ARM64 có sẵn, kiểm SHA trước khi dùng. Không tải SDK hoặc image mới. Profile: 1280×800, RAM 2 GiB, 4 core, userdata 6 GiB, cache 32 MiB, không snapshot, serial `emulator-5582`. Không xóa hoặc dùng lại userdata cũ.

## Admission và lần chạy thực

Admission trước runtime đạt cả ba miền: metadata, artifact và đĩa. Nguồn AC đã được quan sát thật trước khi chạy. Forecast metadata: 41.435.136 byte hiện có + 60.686.336 byte dự phòng, trong trần 104.857.600 byte. Artifact thực sau candidate mới: 20.946.944 byte, trong trần 23.068.672 byte. Không loại pool cũ khỏi phép tính.

Lần chạy thực dưới Guardian đã:

1. Khởi động AVD cô lập và kiểm đúng boot/profile.
2. Xác minh package chưa được cài và private domain chưa tồn tại.
3. Cài APK đúng SHA, xác minh package/code path/UID và chứng thư theo hợp đồng nguồn.
4. Gọi receiver tạo genesis đúng một lần, rồi force-stop hành chính để đọc nguội.
5. Đọc TAR riêng hai lần: sau khởi tạo và ngay trước quyền mở Activity. Cả hai có cùng SHA và registry head; replay từ byte gốc đạt.
6. Đóng observer, writer, Android và Guardian qua đường quản lý. Console root, emulator và Guardian đều exit 0; không có failure bị che trong closure.

Private UID quan sát: `10126`. Registry head: `6638d6a3ec40f3f8bddb7d3b62137e4c1983a58f4a5115b97ed3950c51e375ba`.

Đây là **một boot Android và hai lần đọc TAR nguội**, không phải hai cold boot. Activity chưa mở, chưa cấp quyền điều khiển, chưa khởi động AP/SITL, chưa có lệnh ARM/AUTO hay ảnh thực. Trạng thái terminal đúng là `FRESH_GENESIS_COLD_CLOSED_NOT_G1_NOT_FLIGHT`.

## Cổng còn chặn Android–SITL

Đã gọi cổng prerequisite gốc cho polygon trên đúng candidate mới. Kết quả:

`RC01_GATE_MISSING_PREREQUISITES_native`

Kết quả genesis chưa thay được nghiệm thu G1 của hành trình native. Các slot SDK/native cũ `m1701`, `m1702`, `g109` đã có hồ sơ của các lần trước; không được ghi đè, tự chạy lại hoặc dùng làm chứng cứ cho candidate mới. Slot `g201` còn trống nhưng chưa được phép mở khi thiếu G1 đúng candidate.

Vì vậy, Android–SITL ngắn **NOT RUN** theo điều kiện anh yêu cầu. Đây là cổng qualification chưa hoàn tất, không phải lỗi boot, cài APK hoặc lỗi mất file trong lần này. Không hạ guard hay gắn nhãn G1 cho kết quả chỉ kiểm genesis.

## Bước tiếp theo theo cùng kế hoạch

Hoàn thiện qualification cho profile mới bằng các slot mới hữu hạn: hai cold boot SDK, mở Activity và hành trình khảo sát → preflight → Fly mock → review, kiểm journal/restart và xuất/đọc hồ sơ. Phải kiểm decoder nhận đúng genesis mới cùng các record phát sinh, không bỏ qua hàng chưa biết hoặc tự archive. Sau khi G1 được xác minh trên đúng APK/runtime/profile, mới mở `g201` cho Android–SITL ngắn; chỉ tới lượt 10 phút khi lượt ngắn đạt.

Các guard giữ nguyên: HostHealth 100 ms, writer/UI 200 ms, freshness 250 ms, speedup 1, cap 500 ms, fsync trước sensor, đủ frame, sàn đĩa 10 GiB. Trần artifact 22 MiB và metadata 100 MiB là các mức đã được duyệt cho nhánh fresh. Không có tuyên bố đã đo input/video hay chuyến bay từ kết quả cold bootstrap.

## Chứng cứ và vệ sinh đĩa

- `evidence/betaandroid01/fresh-native-build01.json`, `fresh-native-build-log01.json`: source/archive/APK, chữ ký và log build.
- `fresh-source-gate02.json`, `fresh-candidate01.json`: closure runtime và candidate được chọn. Gate do cùng agent kiểm xác định, không có tuyên bố QA độc lập.
- `fresh-profile-admission01.json`, `fresh-profile-provision01.json`, `fresh-admission01.json`: nguồn SDK, profile thật và admission.
- `fresh-run01-console.json`, `fresh-final-verification01.json`: log thực, replay từ byte gốc, closure và prerequisite còn thiếu.
- `evidence/betarc01/m1905`: toàn bộ raw/command refs, Guardian, TAR và hồ sơ lần chạy.

Đã xóa thư mục build tạm `planning/betaandroid01/native/.build` khi kết thúc build. Không tạo bản sao cả project hoặc môi trường ngoài repo. Chỉ giữ một snapshot package runtime khoảng 2 MiB vì đó là nguồn candidate được chọn; AVD mới và mọi bằng chứng được giữ cho bước tiếp theo. Không có container/image Docker mới trong tác vụ này.
