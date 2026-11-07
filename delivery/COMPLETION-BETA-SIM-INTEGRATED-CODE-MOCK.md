# BETA-SIM tích hợp: bàn giao code/mock có khóa thực thi

Ngày 07/11/2026. **CODE/MOCK ĐẠT; BETA CHƯA SẴN SÀNG.**

Trong lượt triển khai, người dùng chốt lại phạm vi: chỉ hoàn tất code/mock và
bộ đóng gói. Không chạy Android–SITL, tạo AVD hay nghiệm thu 10 phút.

## Kết quả dùng được hiện tại

Đã có một gói kỹ thuật giữ đúng APK development hiện hữu, snapshot host và định
nghĩa profile, được ràng buộc bằng SHA. Gói mang nhãn
`betasim-rc02-code-mock-hold`. Root, cấp quyền thực thi trực tiếp và bootstrap
đều từ chối mở actor cho nhãn này. Có thể kiểm tra chỉ đọc và chạy lại mock.
Đây chưa phải bản beta cài mới rồi vận hành nhiệm vụ được nghiệm thu.

- [Manifest bàn giao](../evidence/betasimrc02/HANDOFF-CODE-MOCK.json).
- [Checksum](../evidence/betasimrc02/CODE-MOCK-SHA256SUMS.txt).
- Candidate: `9b4b244db30d1f75459034d20619c8aae6a0595ce75bd404a359a12832e24948`.
- APK không ký lại: `6ead6b3d0173d94a35c77d60748225bf10fb337fc1ed60eee389f1e3c7b8d20f`.
- Profile mới chỉ là định nghĩa; chưa tạo dữ liệu AVD.
- Host có 175 file trong snapshot và 456 pin ngoài snapshot, với 375 readInputs.
  Các file ngoài snapshot phải còn đúng SHA trong checkout hiện tại. Đây không
  phải bộ cài độc lập, tự đủ dữ liệu để chuyển sang một máy khác.

## Thay đổi đã triển khai

| Phần | Kết quả và phạm vi chứng minh |
| --- | --- |
| Archive profile mới | Backup nguội → receiver độc lập → PREVIEW/APPLY một lần → xuất lại → kiểm bảo toàn byte → checkpoint. Mất kết quả hoặc giao dịch pending thì dừng, không retry hay tự dọn. Đã kiểm thành phần bằng mock transport, chưa chạy giao dịch Android. |
| Journal có input | Dùng verifier USED nghiêm ngặt có nguồn P256/STATUS/ACK/RC/clock và capsule gốc được Root duyệt. Không gắn nhãn UNUSED cho journal đã có thao tác cần. Trước archive sau AUTO vẫn phải có cold replay và capsule từ nguồn thật của chính bản đó. |
| G1 và continuation | Tạo checkpoint từ TAR, registry head và genesis gốc sau đóng native; không dùng profile/candidate lịch sử để thay thế. |
| Routing theo cùng manifest | Fault dùng đúng slot/run/kind hiện tại; bốn archive boundary vào đúng phạm vi cold maintenance. Không dùng tên role để tự cấp quyền. |
| Closure Python | Đã sửa thiếu pin cho helper archive và các import Python. Thiếu hoặc đổi SHA helper sẽ bị phát hiện. Source-gate09 chưa giữ đủ closure, được bảo toàn làm trung gian; gói cuối dùng source-gate10. |
| Receiver cài mới | Sửa đường dẫn sai sang nguồn native hiện hữu được `native.sourcePins` giữ SHA; không tạo bản sao native cạnh RC02. |
| Khóa gói code/mock | Từ chối runtime ở ba ranh giới trước actor. Kiểm trực tiếp candidate đã đóng gói: inspect exit 0; lệnh chạy bị từ chối exit 1; không có Android/SITL/profile mới. |

## Kiểm chứng

[Verification05](../evidence/betasimrc02/verification05/report.json) ghi **177
kiểm framework đạt**: 20 runtime/budget, 22 archive mới, 14 fault/maintenance,
6 closure Python, 9 khóa gói/native binding, 14 archive regression cũ, 8 corpus
qua public handler, 22 contract/original regression, 46 product mock và 16 fresh
runner faults. Không cộng lại các lần chạy lặp hoặc kiểm độc lập.

Script crypto USED cũ còn chạy thành công các ca P256/codec tổng hợp và tự báo
số ca nội bộ. Chúng không được cộng thành chuyến bay hoặc bằng chứng native thật.
Các kiểm archive mới chạy parser TAR/index/receiver thật, nhưng dùng Android
transport và nhà cung cấp chứng cứ crypto tổng hợp. Chưa có archive USED của một
chuyến bay mới được thực hiện trên Android.

Kiểm độc lập:

- [Archive và mapping fault](../evidence/betasimrc02/release-qa01/report.json).
- [Closure và khóa thực thi](../evidence/betasimrc02/release-qa01/closure-review.json).
- [Kiểm CLI trên chính gói đã đóng](../evidence/betasimrc02/held-package-inspection02/report.json).

Lần kiểm CLI đầu có lỗi assertion của harness: kỳ vọng trường `executionHold`
là boolean, trong khi hợp đồng trả đúng chuỗi nhãn. Stdout gốc được giữ lại ở
`held-package-inspection01`; sửa phép kiểm rồi chạy lại trên cùng candidate,
không sửa code sản phẩm hoặc tạo bản đóng gói khác.

## Các cổng chưa đạt

| Cổng | Trạng thái |
| --- | --- |
| G0 source/đóng gói | Đạt trong phạm vi code/mock có khóa. Không tương đương G0 toàn sản phẩm. |
| G1 cài mới, hai cold boot, native journey | NOT RUN trên bản này. |
| G2 Android–SITL ngắn và sáu nhiệm vụ | NOT RUN trên bản này. |
| G3 mất link/reboot/restart | Có mapping và kiểm thành phần; vòng đời tích hợp còn thiếu code. |
| G4 tích hợp 600 giây | NOT RUN, không được mở trước các cổng trên. |

Ba phần G3 còn thiếu phải xử lý cùng nhau trong milestone này:

1. Kết quả gián đoạn đúng kịch bản hiện đi vào `fail_case`. Ledger lỗi không được
   chuyển quota hoặc cho escrow tiến. Cần terminal cho bài thử gián đoạn đã được
   chứng minh bằng nguồn gốc, không dùng seal của nhiệm vụ hoàn thành bình thường.
2. Dừng producer Android đột ngột có thể để journal OPEN. Đường export CLOSED
   hiện tại không chứng minh được producer đó đã đóng. Cần phục hồi dựa trên
   bằng chứng mất producer/khóa ghi, giữ mọi byte và bộ đếm; không đổi OPEN thành
   CLOSED bằng nhãn kịch bản hoặc JSON tự khai.
3. AP reboot cần quan sát CRC trong context AP mới, chỉ đọc và không có quyền
   điều khiển. Actor/role, nguồn chứng cứ và ngân sách cho đường này chưa nối vào
   sequence profile mới. Không lấy observation của slot cũ thay thế.

Do đó, đủ dung lượng cũng chưa làm bản này trở thành beta. Không gán mọi chặn
cho máy host, không ghép PASS của các candidate cũ để nghiệm thu bản hiện tại.

## Ngân sách và bảo toàn

Artifact thực sau đóng gói: 25.923.584 byte, khoảng **24,72/32 MiB**, tính cả các
pool cũ. Metadata nguồn cùng dự phòng toàn chiến dịch khoảng **97,57/100 MiB**;
đây là admission nguồn, chưa phải đo tiêu thụ thực khi video/payload chạy.

Admission toàn chiến dịch cần 34.546.603.776 byte, khoảng **32,17 GiB**. Lượt kiểm
chỉ đọc cuối quan sát khoảng 16,8 GiB trống và từ chối mở actor. Đây là dự toán
toàn chiến dịch có bằng chứng giữ lại, AVD và dự phòng, không phải đổi sàn đĩa
10 GiB thành một ngưỡng cố định mới. Admission hiện còn bảo thủ khi lặp dự toán
ban đầu sau từng bước; cần kiểm ngân sách còn lại trước khi vận hành toàn chuỗi.

Giữ HostHealth 100 ms, writer/UI 200 ms, freshness 250 ms, speedup 1, cap bù nhịp
500 ms, đủ frame, fsync trước sensor, quota, guard nguồn và sàn đĩa hiện hành.
Không tạo chữ ký production hoặc thay selection/trust của các bản lịch sử.

[Đối chiếu sau đóng gói](../evidence/betasimrc02/beta-closure-after-protected.json):
68.626 đường dẫn bảo vệ được kiểm; 68.624 khớp nội dung, hai khác biệt tài liệu
đã ghi nhận trước vẫn được công khai; không thiếu file, không có khác biệt mới.
49 candidate lịch sử còn nguyên; có thêm đúng một gói code/mock. Cả 50 manifest
và 9.875 tham chiếu/object đều khớp. Không suy ra đường dẫn đã hiện diện liên tục
trong các sự cố phục hồi trước đây. Lịch sử ENDURE không bị viết lại.

Không tạo project copy, cài dependency, dùng Docker hoặc để lại thư mục scratch.
Các thư mục tạm của mock đã tự dọn; không xóa gói gốc hay dữ liệu của người dùng.
Không commit/push vì lượt này không có yêu cầu đó.

## Kiểm lại gói

Tại thư mục gốc AERIS:

```sh
shasum -a 256 -c evidence/betasimrc02/CODE-MOCK-SHA256SUMS.txt
python3 -B planning/betasimrc02/verify.py
```

Lệnh mock tạo receipt mới, không mở Android. Candidate giữ khóa thực thi; phải
hoàn thiện các đường G3, kiểm source/mock và tạo bản được nghiệm thu đúng cổng
trước khi dùng làm runtime beta. Không sửa candidate có sẵn để bỏ khóa.
