# AERIS · Kế hoạch điều hành beta cài mới

04/11/2026 · Phạm vi beta nội bộ trên Android emulator và ArduPilot SITL.

| Thứ tự | Kết quả cần đạt | Điều kiện qua cổng | Trạng thái |
|---|---|---|---|
| Ngay · Cài mới | APK development chạy được từ hồ sơ Android mới | Xác nhận package vắng trước cài, APK và cấu hình AVD đúng định danh, khởi tạo registry trên thiết bị với 0 generation và 0 giao dịch pending trước Activity. Kiểm lại sau khởi động lạnh. | Runner và cổng trước Guardian đạt mock. Kiểm tài nguyên chặn boot AVD mới. |
| Kế tiếp · Nhiệm vụ ngắn | Người vận hành chạy cùng một nhiệm vụ polygon hai lần trên cùng bản phát hành | Hai lượt có ID riêng. Mỗi lượt hoàn tất Plan → preflight → upload và readback → AUTO với video và payload mô phỏng → hạ cánh, disarm → review → xuất hồ sơ qua SAF. Đối chiếu telemetry, độ phủ video, hồ sơ nhận được và đóng phiên từ dữ liệu gốc. | Chưa chạy |
| Sau hai lượt đạt · Beta tích hợp | Chạy được các ca lỗi đã chọn và 600 giây bay tích hợp | Dùng cùng bản phát hành, đối chiếu mất link, AP reboot, app restart, thu hồi quyền, dữ liệu qua restart và khả năng đọc hồ sơ xuất. Tính trước quota cho cả chuỗi và các lần thử dự phòng. | Chờ nghiệm thu nhiệm vụ ngắn |
| Riêng · Dữ liệu lịch sử | Kiểm khóa m1805 và phục hồi dữ liệu G107 | Dùng AVD cũ theo hợp đồng riêng. Chỉ archive khi verifier nhận đủ bằng chứng đóng hoặc quy trình phục hồi đã được nghiệm thu. Gắn kết quả với nâng cấp và phục hồi dữ liệu. | Tạm xếp hàng ngoài đường găng cài mới |

## Quyết định của PM

- **Một việc đang làm tại một thời điểm.** Hiện chỉ mở việc khởi tạo sạch. Việc mới được đưa vào khi có tiêu chí đang chặn nhiệm vụ ngắn và có phép kiểm bác bỏ cụ thể. Các tính năng khác giữ trong backlog.
- **Giới hạn mỗi vòng.** Tối đa một phép tái hiện nhỏ, một bản sửa theo nguyên nhân và một lượt kiểm lại. Dành tối đa hai khối làm việc, mỗi khối hai giờ, cho một giả thuyết. Khi chạm giới hạn hoặc lỗi lặp lại sau sửa, dừng vòng đó, ghi phần đã chứng minh và chốt lại lựa chọn ở vai PM trước khi tiếp tục. Thiếu tài nguyên là trạng thái chờ môi trường. Một lần bị từ chối trước khởi chạy không tiêu hao lượt nhiệm vụ.
- **Đo kết quả thay cho số bản vá.** PM theo dõi lượt ngắn đạt trên tổng lượt đã chạy cùng bản, số lần đụng cùng điểm nghẽn và số cổng còn mở. Builder chịu trách nhiệm bản sửa nhỏ và phép kiểm nguyên nhân. Verify đối chiếu bản ghi gốc. Cùng một người hoặc agent đổi vai phải ghi rõ đó là tự kiểm.
- **Giữ chuẩn đo cố định.** Hạn HostHealth 100 ms, writer và điều hướng 200 ms, freshness 250 ms, đầy đủ frame và fsync trước sensor, speedup 1 và bù nhịp 500 ms. Mức artifact 21 MiB và metadata 101 MiB thuộc m1805. Tài nguyên bản cài mới phải có dự toán riêng và áp dụng chính sách được xác thực.

## TIP đầu tiên · Khởi tạo registry trên Android mới

APK đang dùng ở G109 cần registry đã được cấp. `InputJournal` gọi `inspect(null, false)` và nhận `INDEX_MISSING_NOT_FRESH` nếu index chưa tồn tại. Đường enrollment hiện đòi tám journal legacy cùng chứng cứ thật. Luồng RC hiện cũng kiểm package đã tồn tại và anchor của dữ liệu cũ. Vì vậy chỉ tạo AVD mới vẫn chưa mở được luồng thử.

Triển khai một nhánh khởi tạo rõ ràng trên bản development cô lập, tái sử dụng cơ chế kiểm package, APK, khóa ghi và xuất hồ sơ. Profile dùng thư mục dữ liệu AVD riêng và system image có sẵn. Cổng khởi tạo yêu cầu đối chiếu danh tính, bằng chứng chưa có package trước cài và vùng dữ liệu mới. Bản ghi khởi tạo từ trạng thái rỗng phải được commit bền vững trước producer đầu tiên và replay được từ byte gốc. Các đường cài cũ tiếp tục áp dụng hợp đồng hiện hành.

Thay đổi này đi qua ba ranh giới đã xác định. Native ghi và đọc trạng thái khởi tạo. Verifier host đối chiếu dòng registry từ byte gốc và ghi nhận head bên ngoài thiết bị. Runner xác thực profile, package và hạn mức trước khi khởi động. Verifier cũ đang đòi tám journal legacy và storage anchor đang đòi ít nhất một archive receiver. Nhánh cài mới cần chứng cứ riêng cho trạng thái rỗng và dùng receiver thật khi đã có journal hợp lệ để bàn giao.

Kiểm mock trước cho khởi tạo hợp lệ, gọi lặp sau commit, gián đoạn trước và sau commit, index hoặc dữ liệu xuất hiện từ trước, và xác minh bộ đếm sau restart. Trạng thái mơ hồ phải dừng. Sau khi môi trường đạt, đo đúng các trạng thái đó trên Android và lấy bản ghi gốc. Bước tiếp theo dùng cùng APK cho hai lượt nhiệm vụ ngắn.

Tính quota từ số journal quan sát, số tạo tối đa trong lượt, số còn lại trong kế hoạch và hai vị trí dự phòng. Ví dụ nếu G1 để lại hai journal thì dự toán lượt ngắn đầu là `2 + 2 + 2 + 2 = 8`. Lượt thứ hai dự toán `4 + 2 + 0 + 2 = 8` nếu lượt trước tạo đúng hai journal. Đây là dự toán, cần kiểm lại từ registry thật trước từng lượt. Tranche thử lỗi sau đó cần một mốc archive có chứng cứ hoặc môi trường thử độc lập được kê khai trong kế hoạch.

Tiêu chí video của lượt ngắn kế thừa bài thử tham chiếu. Dữ liệu bao phủ toàn bộ khoảng AUTO, mỗi cửa sổ 5 giây đủ mẫu đạt ít nhất 24 FPS, độ trễ P95 theo cận trên tối đa 300 ms và khoảng trống giữa frame tối đa 250 ms. Dùng telemetry để xác nhận hạ cánh và disarm, rồi dùng bộ đọc độc lập đối chiếu hồ sơ nhận.

## Kiểm đã thực hiện trong lần đổi hướng

- **Đối chiếu dữ liệu lượt cũ đạt.** Chạy lại bộ đọc Python với dữ liệu gốc BETAWORKBENCH05 ở chế độ chỉ đọc. Đối chiếu 668 thông điệp CRC và tái tính 69,015 giây AUTO, 2.071 frame, 30,008 FPS và khoảng trống lớn nhất 78,487 ms. Đây là mốc đối chiếu cho bản thử cũ. [Kết quả lượt gốc](../../delivery/COMPLETION-BETAWORKBENCH05.md)
- **Tái hiện lỗi khởi tạo trên JVM.** Với ba class Registry17, Lifecycle17 và Guard17 gốc, `inspect(null, false)` từ chối thư mục rỗng bằng `REGISTRY17_INDEX_MISSING_NOT_FRESH`. `inspect("ROOT", false)` quan sát đúng 0 generation, sau đó `beginGeneration` vẫn từ chối. Bộ kiểm Registry17 hiện hành đạt 22 ca và 466 assertion trên JVM. Đã thu hồi thư mục fixture và class tạm.
- **Kit cũ đang bị chặn.** Doctor từ chối cổng 20 GiB. Danh sách 1.547 đường dẫn ghim SHA thiếu ba đường dẫn dưới `evidence/beta06/generation03`. AVD và APK của kit này khác bản G109.
- **Đã chạy kiểm tài nguyên cho hướng mới.** Host nhận AC, có 12.084.711.424 byte trống, thiếu 578.769.536 byte so với ngưỡng lượt ngắn tham chiếu. Kho artifact dùng chung là 21.651.456 byte, vượt mức tham chiếu 20 MiB đúng 679.936 byte. Ngưỡng tham chiếu cho lượt tích hợp là 15.122.186.880 byte, chưa tính dung lượng tăng thêm của AVD mới. Kết quả này dùng để chọn môi trường thử và lập ngân sách. Runtime vẫn cần kiểm admission đầy đủ.
- **Bản cài mới chưa được kiểm trên Android.** Chưa tạo AVD, ký APK, mở Activity hoặc chạy SITL trong lần đổi hướng. Phép tái hiện đã đạt. Việc đang mở là triển khai luồng khởi tạo và kiểm replay/gián đoạn, cùng dự toán tài nguyên trước khi chuẩn bị AVD.

## Kết quả vòng khởi tạo Registry17

Đã triển khai [source cô lập](fresh-registry17/) từ Registry17 gốc có SHA cố định. Dòng `FRESH_INIT` ở vị trí đầu chứa SHA ủy quyền do host cung cấp. Bản ghi không tạo generation, request credit hoặc quyền bay. Writer dùng lock và quota cũ, ghi index tạm, fsync file, chuyển thành index chính rồi fsync hai thư mục. Lượt gọi lại cùng SHA chỉ thành công khi còn đúng trạng thái đã khởi tạo và đồng bộ lại file cùng thư mục. Trạng thái ghi dở được giữ để chẩn đoán.

Đã biên dịch Java của bản Android cùng receiver development và kiểm manifest staging. JVM kiểm genesis, khóa, cùng SHA sau restart, từ chối dữ liệu có sẵn, generation đầu tiên, ghi dở và gián đoạn sau khi công bố file. Bộ hồi quy legacy đạt 22 ca và 466 assertion trên source dẫn xuất. Replay Python đọc đúng index 260 byte do Java sinh, từ chối 6 ca index và 3 ca TAR sai. TAR thử là dữ liệu mock bao bọc đúng index Java, với 5 mục thuộc vùng dữ liệu sạch. Đã dọn thư mục class và fixture tạm.

Admission tham chiếu mới ghi nhận AC và 24.298.475.520 byte trống. Kho artifact chung vẫn dùng 21.651.456 byte so với trần 20.971.520 byte, vượt 679.936 byte trước khi đóng gói bản mới. Chưa tạo AVD, đóng gói APK hay chạy Android. G107 và m1805 tiếp tục ở luồng lịch sử.

Receiver được bảo vệ bằng quyền DUMP của bản development. Digest trong bản ghi, kết quả broadcast và replay byte có giá trị trong phạm vi đó. Hợp đồng archive/replay legacy còn đòi tám journal di trú. Chuyển luồng cài mới sang G1/SITL cần verifier chấp nhận nguồn mới với mốc head thực tế.

```sh
python3 -B planning/betarc01/fresh-registry17/verify.py
```

## Kết quả vòng runner cài mới

[Runner](fresh-registry17/runner.py) và [adapter](fresh-registry17/guarded_transport.py) nằm trong thư mục cô lập. Adapter dùng bộ ghi lệnh và ngân sách của Android owner hiện có. Runner đối chiếu candidate, APK, AVD, UUID của boot và vùng dữ liệu riêng. Lệnh cài ghim chế độ streaming và user 0, với `-R` để Android từ chối thay thế ứng dụng hiện hữu. Runner kiểm lại SHA của APK đã cài và UID rồi mới gửi đúng một yêu cầu khởi tạo gắn nonce. [Trình cài Android 13](https://github.com/aosp-mirror/platform_frameworks_base/blob/android-13.0.0_r1/services/core/java/com/android/server/pm/PackageManagerShellCommand.java#L3047-L3060) · [ADB client](https://android.googlesource.com/platform/packages/modules/adb/+/refs/heads/main/client/adb_install.cpp)

Runner đọc TAR gốc khi tiến trình ứng dụng đã dừng và lặp lại ngay trước khi cấp phép mở Activity. Hai TAR phải khớp SHA và cho cùng head được tính độc lập, với 0 generation và 0 giao dịch pending. Biên nhận bền vững lưu tham chiếu đến đầu ra ADB gốc. Bộ chạy lệnh hiện có dùng hạn tuyệt đối 250 ms kể từ khi nhận xong TAR thứ hai để chặn trước khi gửi ADB. Cùng hạn áp dụng cho thu kết quả. Nếu lệnh đã gửi nhưng hết hạn, kết quả mở Activity chưa xác nhận và không tự thử lại. Thời gian phản hồi thực tế còn cần đo trên thiết bị giả lập.

Sáu nhóm kiểm mock đạt, gồm luồng đúng và các ca sai AVD, package đã tồn tại, APK/UID/nonce/head sai, TAR thay đổi hoặc có padding sai, mất điều kiện guard, quá hạn và gọi Activity ngoài luồng. Adapter yêu cầu role owner mới `m1905`, candidate ghim đúng source và profile AVD sạch đã qua admission. Role này chưa được đóng gói hoặc chạy trên host. Trước khi role mới gọi Guardian, còn phải kiểm đích `path=` trong file index AVD và ghim toàn bộ argv để từ chối mọi tùy chọn trỏ userdata hoặc snapshot sang profile cũ. Phép kiểm danh tính sau boot trong adapter phục vụ cổng cài APK và mở Activity.

Kiểm tài nguyên chỉ đọc ghi nhận AC, 18.331.451.392 byte trống và kho artifact chung 21.651.456 byte. Kho chung vượt trần tham chiếu 20 MiB đúng 679.936 byte (664 KiB), trước cả APK mới. Vòng mock kết thúc, chưa tạo AVD hoặc chạy Android/SITL.

```sh
python3 -B planning/betarc01/fresh-registry17/test_runner.py -v
```

Lệnh kiểm tài nguyên chỉ đọc chạy từ gốc repo.

```sh
/opt/homebrew/opt/python@3.14/bin/python3.14 -P -B planning/betarc01/fresh-install-preflight.py
```

## Kết quả vòng kiểm trước Guardian

[Cổng AVD](fresh-registry17/avd_gate.py) xác minh toàn bộ argv, file index và `path=` chỉ đúng profile mới, cấu hình, userdata seed từ Android SDK và cây thư mục sạch. Từ chối symlink, hardlink, alias, snapshot và dữ liệu đã có. [Hook của owner cô lập](fresh-registry17/guarded_transport.py) thay đúng điểm gọi `Guardian.start` trong bản dẫn xuất. Hook đối chiếu các pin của candidate, giữ biên nhận ngân sách và AVD, đọc lại biên nhận, rồi kiểm AVD/spec lần nữa trước khi chuyển lệnh. Runner nối SHA biên nhận với chứng cứ boot trước khi cài APK.

Trần 22 MiB chỉ áp dụng cho `m1905`. Metadata 100 MiB, sàn 10 GiB, giới hạn tăng AVD 512 MiB và các guard hiện có tiếp tục áp dụng. Cổng đĩa dự phòng bảo thủ cho cấu hình userdata 6 GiB và cache 32 MiB của lần boot đầu, trừ 512 MiB đã có trong dự toán gốc. Dự phòng này chưa đo trên AVD mới và không cấp thêm quyền tăng AVD trong runtime.

Đã đạt 16 nhóm mock, gồm 7 nhóm AVD, 3 nhóm điều phối/nguồn lực và 6 nhóm hồi quy runner. Kiểm chỉ đọc ghi nhận AC, 16.882.884.608 byte trống so với yêu cầu 18.604.712.576 byte. Kho artifact chung dùng 21.651.456 byte, còn 1.417.216 byte theo trần 22 MiB trước khi thêm APK/candidate. Chưa đóng gói candidate cho `m1905`, tạo AVD hoặc gọi Guardian. Trần mới đã có trong kiểm dự toán và hợp đồng của hook. Bản đóng gói vẫn cần xác minh toàn bộ admission bằng cấu hình thực tế.

```sh
python3 -B -m unittest discover -s planning/betarc01/fresh-registry17 -p 'test_*.py' -v
```
