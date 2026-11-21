# OPEN-FENCE13

04/11/2026. Producer G107 đã được xác minh kết thúc. Phép thử khóa trên đúng AVD `aeris-beta-m1`, serial `emulator-5582`, còn thiếu quan sát khóa thực tế. Hai candidate chẩn đoán cô lập dùng lại cùng APK development đã ký.

## Producer G107

Replay hai STATUS gốc cùng PID guest 2113, process epoch và producer key. Host đã ghi nhận emulator cũ kết thúc. Lượt đọc lạnh m1105 trên cùng AVD, với `-no-snapshot`, quan sát kernel boot khác, và G109 lại có boot khác. Các bằng chứng xác định đời thực thi G107 đã kết thúc, với thời điểm thoát của chính PID guest chưa xác định. Journal nguồn giữ OPEN, 23 byte, 0 record và thiếu CLOSE.

## Phép thử khóa

Helper DEX riêng mở file đã tồn tại bằng O_NOFOLLOW, đối chiếu UID, dev/inode và kernel boot, sau đó lấy khóa độc quyền toàn file bằng Java FileChannel. Android libcore triển khai primitive này bằng fcntl. Mô hình thử gồm ba tiến trình độc lập, tương ứng giữ khóa, bị từ chối tranh chấp, và lấy lại khóa sau release. Cửa sổ giữ khóa chỉ chứng minh loại trừ các writer cùng tuân thủ JournalGuard17. [AOSP libcore](https://android.googlesource.com/platform/libcore/+/519adb2f61bb2bfa6cc993b1ca15cf7022b96697/ojluni/src/main/native/FileDispatcherImpl.c#195)

QA host xác nhận DEX khớp SHA và chạy lại ba phép kiểm JVM. Bao gồm giữ/tranh chấp/lấy lại, tiến trình giữ khóa bị ngắt, từ chối file thiếu hoặc alias và kiểm biên nhận. Một ca độc lập xác nhận hết ngân sách trước khi thử không được coi là tranh chấp.

## Lượt Android

m1705 đã qua admission và mở đúng AVD với boot `141f0ad7-5a5e-4a31-991e-57ff0cd7d27c`. Android trả APK SHA đã chọn, UID 10141 và file khóa rỗng một hardlink, dev 65055/inode 140382. `adb push` trả exit 0 nhưng ghi thông báo thống kê vào stderr, nên guard dừng trước khi chạy helper. Hai lệnh dọn file thử và thư mục tạm trả exit 0. QA đã lưu 43 file nguyên trạng, xác nhận các PID thuộc lượt kiểm đã thoát và các cổng đã đóng.

Bản sửa cô lập dùng `adb push -q`, giữ quy tắc từ chối stderr và yêu cầu đối chiếu SHA trên guest, UID ứng dụng và đúng inode đã ghi nhận. QA mock đã xác nhận allowlist của hai lệnh chuyển file và các ca từ chối. [Thay đổi ADB trong AOSP](https://android.googlesource.com/platform/packages/modules/adb/+/a41eb3d6a97249914e6e3245b0b9bda434a9aa57)

m1805 bị chặn trước khi tạo slot hay khởi động emulator. Metadata đã tính 44.187.648 byte và dự phòng 60.686.336 byte, tổng 104.873.984 byte trên trần 104.857.600 byte. Đĩa còn 14.223.564.800 byte so với yêu cầu 12.663.480.960 byte. Pin 36% qua cổng khởi chạy 30%. Artifact đạt với 20.877.312 byte trên trần 20.971.520 byte. Giữ hạn 200 ms, freshness 250 ms và toàn bộ guard.

## Archive và SITL

Cổng Registry17 cần bản ghi đóng thật cho journal OPEN. Việc xác minh producer cũ đã mất hoặc giữ được khóa tạm thời không thay chứng cứ CLOSE. Quota của luồng SITL ngắn vẫn cần 12 vị trí trên giới hạn 8. Chưa archive và chưa khởi động SITL ngắn hay lượt 10 phút.

## Bảo toàn

Đã kiểm byte và mode của 11.541 đường dẫn trong 40 baseline, gồm 301 đường dẫn ENDURE, cùng 1.455 thành viên trong 9 candidate. G109 và hai candidate chẩn đoán qua kiểm đồ thị hiện hành. Sáu candidate lịch sử còn giữ nguyên file trong gói, nhưng đồ thị trỏ ra một số đường dẫn tích hợp đang phát triển với SHA khác thời điểm đóng gói. Git không có đường dẫn tracked bị thiếu. Thư mục staging chẩn đoán trên host và guest đã được thu hồi.

- [Replay nguồn Android](../evidence/betarc01/qa/OPEN-FENCE13-ORIGINAL01.json)
- [Kiểm độc lập trên host](../evidence/betarc01/qa/OPEN-FENCE13-INDEPENDENT-HOST-QA01.json)
- [Bằng chứng đóng lượt m1705](../evidence/betarc01/qa/OPEN-FENCE13-M1705-INDEPENDENT-FAILURE01.json)
- [QA bản sửa](../evidence/betarc01/qa/OPEN-FENCE13-QPUSH-QA-GATE01.json)
- [Admission m1805](../evidence/betarc01/qa/OPEN-FENCE13-M1805-HOST01.json)
- [Kiểm bảo toàn](../evidence/betarc01/qa/OPEN-FENCE13-FINAL-PRESERVATION01.json)

## Kiểm lại sau khi được phép dùng 101 MiB cho m1805

Trần 100 MiB nằm trong hợp đồng nguồn của candidate `8681fc419e69…` và được kiểm lại ở owner, Guardian và sổ ghi metadata. Candidate vẫn qua xác thực nguồn. Kiểm độc lập trên mock cho thấy chỉ đổi giá trị trong bộ nhớ bị từ chối với `HOST_METADATA_AUTHORIZED_CAP`. Lần kiểm đọc mới nhất tính thiếu 36 KiB ở 100 MiB và dư 988 KiB theo phép tính ở 101 MiB. Số 988 KiB là dự toán, chưa phải admission của một bản chạy 101 MiB.

Bản chẩn đoán mới có hợp đồng 101 MiB cần được đóng gói và kiểm lại. Artifact đang dùng 20.877.312 byte trên trần 20.971.520 byte, còn 94.208 byte. Theo cách tính phân bổ của bộ đóng gói hiện tại, chỉ phần manifest bắt buộc gồm đồ thị đầu vào, các SHA lặp theo schema và file digest đã cần ít nhất 172.032 byte. Mức tối thiểu này vượt phần còn trống 77.824 byte trước khi tính source thay đổi, thư mục và QA gate. Vì vậy chưa tạo bản mới hay mở m1805. Kiểm khóa Android, archive và SITL vẫn chưa chạy.

## Phạm vi được phép cho lượt m1805

Sau lần kiểm trên, người dùng cho phép riêng m1805 dùng trần artifact 21 MiB và metadata 101 MiB. Bản cô lập phải qua hợp đồng nguồn và QA trước khi đóng gói. Admission phải kiểm ngân sách thật, nguồn, các cổng, đúng AVD và candidate trước khi mở đúng một lần. Mọi bằng chứng lịch sử, APK development đã ký, guard 200/250 ms và tiêu chí archive giữ nguyên. Mục tiêu phép thử là quan sát khóa, tranh chấp và lấy lại khóa trên cùng inode.

Candidate chẩn đoán `b06cf019b1947ff5c43c91a55bc14c5fdc93642fcd554336a151c9fe72e12197` đã đóng gói và xác thực với 162 file nguồn, 523 pin đầu vào và APK development cũ. Kiểm độc lập xác nhận giá trị đúng biên và từ chối sai slot, driver, run, Guardian hoặc ledger. Trần của các candidate gốc giữ nguyên. Vì phép tính artifact cộng toàn bộ pool, tổng mới 21.651.456 byte có thể chặn lượt khác vẫn áp trần 20 MiB.

Preview sau đóng gói đạt artifact và metadata, còn tương ứng 360 KiB và 808 KiB. Lần đo ghi nhận pin 23% trên nguồn pin và đĩa còn 12.650.090.496 byte so với yêu cầu 12.665.578.112 byte. Chưa cấp quyền chạy m1805 tại lần đo này. Kiểm bảo toàn sau đóng gói khớp byte và mode của 11.541 đường dẫn, gồm 301 đường dẫn ENDURE.

Người dùng chọn bàn giao bản đã đóng gói trước. Slot m1805 còn trống. Để tiếp tục phép đo, cần một admission mới trên host với đúng candidate và AVD đã chọn.

- [QA bản 21/101 MiB](../evidence/betarc01/qa/OPEN-FENCE13-CAPS21-QA-GATE01.json)
- [Biên nhận đóng gói](../evidence/betarc01/qa/OPEN-FENCE13-CAPS21-FROZEN01.json)
- [Preview host sau đóng gói](../evidence/betarc01/qa/OPEN-FENCE13-CAPS21-POSTFREEZE01.json)
- [Đối chiếu bảo toàn sau đóng gói](../evidence/betarc01/qa/OPEN-FENCE13-CAPS21-PRESERVATION01.json)
