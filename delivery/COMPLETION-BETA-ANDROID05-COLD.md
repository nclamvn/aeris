# BETA-ANDROID05: sửa contract domain và kiểm nguội journal

Ngày 07/11/2026. **Đã hoàn tất đóng gói và kiểm nguội trên Android. G1/SITL vẫn NOT READY vì journal g110 đang OPEN.**

## Kết quả sản phẩm

Đã sửa nguyên nhân thiếu application-domain reference: adapter phải đối chiếu package, đường dẫn/SHA APK, private directory và cold absence từ command gốc trước khi gắn domain và mở Activity. Khi thiếu hoặc sai domain, `start()` từ chối trước mọi dispatch; `status()` từ chối trước broadcast. Không cài lại, tạo dữ liệu legacy giả hoặc bỏ qua lỗi bằng giá trị rỗng. Các nhánh kiểm cũ vẫn được giữ.

Code đã qua 65 kiểm mock/replay/component, gồm 13 ca domain, 5 ca journal, 7 ca capture và 40 ca hồi quy transport/QoS/SDK/registry/shutdown. Đây không phải 65 ca Android hoặc chuyến bay. Việc mở Activity với binder mới chưa được kiểm thực tế vì baseline journal không đủ điều kiện. Một agent chuyển vai thiết kế, thi công và kiểm chứng; không có reviewer độc lập.

## Quyền và đóng gói

Theo câu trả lời của người dùng, chỉ nâng trần artifact 23 lên 24 MiB. Giữ HostHealth 100 ms, writer/UI 200 ms, freshness 250 ms, metadata 100 MiB, sàn đĩa 10 GiB và mọi guard khác. APK development cũ được tái sử dụng đúng byte, không build hoặc ký mới.

Candidate đầu `c34bb696de7f9aca3cae21d76b09583b9f08fbaab4a388e9916f33e150058fcb` đã được giữ nguyên. Preview của nó dừng trước actor vì thư mục forensic lịch sử m1705 không còn trong membership kiểm kê sau khi role chuyển slot. Đã xác minh receipt thất bại/đóng tiến trình gốc rồi bổ sung riêng m1705 vào miền lưu trữ lịch sử hiện có. Không cấp role thực thi mới, không loại byte khỏi kiểm kê hoặc nâng quota khác. Preview sau sửa ghi nhận m1705 trong `historyStorageRoots`.

Candidate thực thi mới: `857da3743b79556e67cd56856c777bb14086206e03432884574e23f6354e266b`.

- 169 file runtime và 540 product pins, 273 writer sites, 14 owner, 16 frozen leaf.
- Artifact union của đủ 11 pool: 25.124.864 / 25.165.824 byte, còn 40.960 byte.
- Metadata preview: 41.996.288 byte hiện tại + 60.686.336 byte dự phòng = 102.682.624 / 104.857.600 byte.
- Admission đĩa đạt. Nguồn thực tế dùng pin 82% lúc cấp capsule và 81% tại Guardian admission, đạt guard hiện có; không giả AC.
- APK SHA256: `6ead6b3d0173d94a35c77d60748225bf10fb337fc1ed60eee389f1e3c7b8d20f`.

## Kiểm Android thực tế

Chạy đúng một lượt forensic m2405 trên AVD aeris-beta-m1, emulator-5582, APK/private UID đã đối chiếu từ command gốc. Boot UUID mới: `5d040934-bcc1-4797-a6be-f639a33d9d03`.

Không mở Activity, không broadcast receiver, không cài/clear/reset/archive, không khởi động AP hoặc cấp quyền bay. Reader xuất đầy đủ private files hai lần theo luồng ghi có quota và bằng chứng gốc. Hai TAR đều 11.264 byte và giống hệt từng byte:

`7be5f4746cc6f1265d596b62837c2a5b18fe1e5eabbc766d6498fc5dc56a55bb`

Đã kiểm lại SHA toàn file, argv/capture/exit/stderr, causal order, cold absence trước/sau, actual boot/profile/UID/APK và bản gốc của lỗi g110. Tên export thứ hai `native-journal17-after-first-close.tar` là tên miền quota cũ, không phải bằng chứng đã đóng journal.

Driver, SDK emulator và Guardian đóng bình thường, exit 0. Đã replay original guest sync, console stop/exit, managed census và health audit. Sau đóng, các PID được ghi nhận của Guardian 2349, helper 2358 và emulator 2443 đều không còn. Đây là lượt forensic thành công, không phải SDK qualification hoặc G1.

## Trạng thái lưu thật sau lỗi

Hai TAR được giải mã lại sau khi các actor đã đóng. Registry17 và AJ02 khớp SHA/chuỗi hash/high-water/member set với genesis gốc:

| Thuộc tính | Kết quả |
|---|---|
| Generation | `bdee3859dfc841aaaa1e5e92e918e06d`, đúng journal g110 |
| Trạng thái | OPEN, không có sự kiện CLOSE |
| AJ02 | 23 byte, 0 record |
| Registry | 831 byte, 1 generation committed, 0 record committed |
| Transaction pending | 0 |
| Archive/request | 0 |
| Registry head | `9e0ea42fb0d83a087f2b94e7aa6db13c4470d950737ef6704bf75811dfd30527` |

Journal rỗng không đồng nghĩa đã đóng. Snapshot trước lỗi và TAR nguội nay khớp generation/counter, nhưng không bổ sung được CLOSE chưa từng có. Không sửa lịch sử, không tự chuyển OPEN thành UNUSED hay thành công, không tự khôi phục quyền.

## Quyết định cổng và bước tiếp

**Hoàn tất phạm vi code/mock và kiểm nguội. G1, SITL ngắn và tích hợp 10 phút chưa chạy. Beta chưa được nghiệm thu.**

Fresh qualification vẫn yêu cầu pristine genesis, nên trạng thái đã có một generation OPEN không đủ điều kiện. Hai cold boot của candidate Android04 chỉ có giá trị lịch sử cho đúng candidate đó, không chuyển sang candidate mới.

Bước tiếp theo cần là một luồng phục hồi journal đã mất producer, có nguyên bản và khóa ghi được đối chiếu: giữ đầy đủ backup, xác minh không còn quyền/producer, chứng minh 0 record và không pending, ghi một sự kiện phục hồi/đóng được kiểm chứng theo contract đã duyệt, rồi kiểm nguội lại. Không archive hoặc reset để né điều kiện. Chỉ sau khi baseline được chấp nhận theo contract và qualification đúng candidate mới đạt mới mở G1, SITL ngắn, sau đó 10 phút. Lượt hiện tại không thực hiện lifecycle này.

## Bảo toàn và bằng chứng

Kiểm 49 manifest trong đủ 11 artifact pool, 9.647 tham chiếu nguồn giữ lại/object/đầu vào frozen đều khớp; 638 nội dung vật lý khác nhau được đọc. Original g110 pins vẫn khớp. Đây là kiểm miền candidate giữ lại, không phải chứng nhận toàn checkout sạch. Không ghi vào ENDURE, candidate cũ hoặc bản bàn giao. Không dùng Docker hoặc tạo bản sao project; không còn scratch test trong betaandroid05.

- `evidence/betaandroid05/artifact24-authorization01.json`: quyền thay đổi duy nhất.
- `tests02.json`: 65 kiểm và log gốc.
- `source-gate03.json`, `candidate02.json`: nguồn và candidate thực thi.
- `admission01.json`, `retained-scope-repair01.json`, `admission02.json`: từ chối, nguyên nhân và kiểm lại.
- `forensic-run01-console.json`: driver exit 0, đầy đủ stdout/stderr.
- `evidence/betarc01/m2405`: toàn bộ command/capture/TAR, Guardian, closure và owner terminal gốc.
- `cold-verification01.json`: replay capture, normal closure và Registry17/AJ02 từ cả hai TAR.
- `preservation02.json`: đối chiếu SHA miền giữ lại và trạng thái PID sau đóng.

Không có tuyên bố đã điều khiển Hera/payload thật, G1 đạt, SITL đạt hoặc Beta stable.
