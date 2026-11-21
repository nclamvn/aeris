# OPEN-RECOVERY12

04/11/2026. **Mock phục hồi hồ sơ journal gián đoạn đạt.** Archive và Android–SITL vẫn qua các cổng gốc của Registry17.

## Luồng được thử

Supervisor mock nhận diện đúng producer theo boot, PID, thời điểm bắt đầu, process epoch và khóa producer. Khi có chứng cứ độc lập mô phỏng rằng producer đã mất và không còn writer, một fence giữ generation khỏi được ghi lại. Cổng dùng head registry và SHA của dữ liệu gốc để đối chiếu hai lần đọc dưới cùng fence. Phạm vi đầu tiên chỉ nhận AJ02 đủ header, 0 record và không pending.

Luồng lưu PREPARE, giữ một bản sao đúng byte, kiểm lại bằng chứng và lưu COMMIT. Bản sao sau phục hồi mang trạng thái INTERRUPTED_PRESERVED. Registry nguồn giữ OPEN và quota tiếp tục tính generation. Quy trình lưu hồ sơ riêng biệt với CLOSE của producer và với archive. Chứng cứ supervisor và cửa sổ fence của bản thử thuộc mô hình giả lập.

## Kết quả mock

Chín phép kiểm đạt trên bản chốt, gồm sáu điểm gián đoạn ghi bền vững, một tiến trình con mock thực sự thoát ngay sau khi fsync file COMMIT và trước fsync thư mục, cùng các ca từ chối mất fence, định danh/clock sai, byte thay đổi, hardlink/symlink, pending và dữ liệu ngoài phạm vi. Khi chạy lại sau gián đoạn, bản thử đối chiếu đúng PREPARE, giữ một bản sao 23 byte và chỉ ghi nhận một lần bảo toàn. Một file COMMIT nhìn thấy sau khi tiến trình chết chưa đủ để trả kết quả cho đến khi kiểm lại và đồng bộ thư mục. QA độc lập chạy lại cả chín phép kiểm và thêm bảy ca đối kháng về fence, thay inode, thay namespace, fsync và khóa.

Dấu mốc xác nhận lưu riêng giúp phát hiện rollback thư mục bản sao khi dấu mốc còn nguyên. Chưa chứng minh được rollback đồng thời cả hai kho. Phép thử trên host dùng tiến trình bị ngắt có kiểm soát. Chưa có kết quả mất điện Android hay độ trễ ghi trong SITL. Mock từ chối lấy khóa khi hết 100 ms và từ chối chứng cứ quá 250 ms. Trong ca khóa bị giữ và clock giả đứng, lời gọi trả về từ chối sau 104,49 ms theo đồng hồ host. Đây là số đo thời điểm trả về, không phải khóa được cấp sau hạn.

## Đối chiếu hồ sơ thật

Ba bản thu m1105, m1605 và G109 đều chứa đúng 23 byte, 0 record, cùng SHA256 `1e8560dad385d661b9eddf40ddbfa048cf15c369f5175893eba2209254005048`. Registry của generation `08774b1ad5e0452abbf1f6ebf17c11b2` có GEN_BEGIN dòng 13 và GEN_COMMIT dòng 14. Không có CLOSE. Dữ liệu gốc xác nhận kernel boot sau G107 đã đổi và tiến trình guest cũ không còn ở lần đọc lạnh. Những bản thu này có head khác nhau và không có chứng cứ fence liên tục trong một giao dịch phục hồi. Không dùng chúng để xác nhận hai lần đọc dưới cùng fence.

| Cổng vận hành | Kết quả |
|---|---|
| Phục hồi journal Android thật | Chưa chạy. Bằng chứng producer và fence trong mock không thay được chứng cứ thật. |
| Archive Registry17 | Chưa chạy. Journal vẫn OPEN và chưa đủ điều kiện theo hợp đồng hiện hành. |
| Android–SITL ngắn | Guard quota từ chối trước launch. Sáu vị trí đang tính, hai cho lượt ngắn, hai theo kế hoạch và hai dự phòng. Tổng 12 trên giới hạn 8. |
| Android–SITL 10 phút | Chưa chạy. Điều kiện tiên quyết là lượt ngắn đạt. |

Toàn bộ guard hiện hành, hạn 200 ms và freshness 250 ms được giữ nguyên. Kiểm bảo toàn xác nhận 11.252 đường dẫn trước đó, thêm 246 file bằng chứng các lượt gần nhất và bảy candidate bất biến. Không ghi vào source/candidate đóng băng, ENDURE hoặc journal Android.

- [Thiết kế và điều kiện nghiệm thu](../planning/betarc01/active/experiments/open-recovery12/TIP.md)
- [Đối chiếu dữ liệu gốc](../evidence/betarc01/qa/OPEN-RECOVERY12-ORIGINAL01.json)
- [Kiểm bảo toàn](../evidence/betarc01/qa/OPEN-RECOVERY12-PRESERVATION01.json)
- [Fingerprint của bản thử và kết quả kiểm](../planning/betarc01/active/experiments/open-recovery12/BUILDER-HOLD12.json)
- [Đối chiếu QA độc lập](../evidence/betarc01/qa/OPEN-RECOVERY12-INDEPENDENT-QA01.json)

Từ gốc checkout AERIS, chạy lại bằng lệnh sau.

```sh
python3 -B planning/betarc01/active/experiments/open-recovery12/test_recovery.py
```
