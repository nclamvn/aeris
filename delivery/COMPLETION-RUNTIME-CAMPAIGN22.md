# CAMPAIGN22: kiểm ngân sách toàn hành trình trước khi chạy

Ngày 10/11/2026. Trạng thái: CODE/MOCK ĐẠT; TOÀN HÀNH TRÌNH CHƯA ĐƯỢC ADMISSION. Chưa đóng gói candidate, tạo profile hay chạy Android–SITL mới.

## Đã thực hiện

- Áp dụng đúng quyền tăng quỹ chẩn đoán 12 KiB: 1152 → 1164 KiB, chỉ trong source cô lập dẫn xuất từ PROFILE21. Quyền mới được dẫn riêng, không sửa biên nhận 1152 KiB cũ.
- Giữ metadata 101 MiB, artifact 40 MiB và dự phòng 6 MiB; giữ HostHealth 100 ms, writer 200 ms, freshness 250 ms cùng các guard còn lại.
- Bổ sung kiểm toàn mục tiêu trước bước ghi/tạo profile/mở tiến trình. Khả năng chứa chẩn đoán của một lần cài mới không được dùng làm quyền chạy cả chiến dịch.
- Contractor chạy lại 17 kiểm source/mock, gồm các kiểm độc lập: 17/17 đạt trong 208,191 giây. Đây là kiểm mô hình, ràng buộc nguồn và từ chối trước ghi; không phải nghiệm thu chuyến bay.
- Đóng dấu source chuẩn bị: 194 file runtime, 16 helper, 372 pin, 307 điểm ghi, 14 owner. Kiểm lại toàn bộ SHA của source/helper/pin sau đóng dấu đạt.
- Đối chiếu 20 vùng/file bảo vệ với baseline đầu lượt: không khác nội dung, quyền file hay tập đường dẫn. Bao gồm các candidate cũ, PROFILE21, lượt lỗi BUDGET20 và các vùng ENDURE đã liệt kê. Không xóa bằng chứng hoặc tạo bytecode/thư mục build tạm.

## Vì sao chưa chạy

Sai sót lập kế hoạch trước đây là chứng minh ngân sách cho riêng fresh-install rồi coi đó là tiến triển tới SITL. Đường thực tế đến polygon cần sáu vai trò theo thứ tự: cài mới, SDK cold boot thứ nhất, SDK cold boot thứ hai, native G1, archive-native, polygon. Corridor là vai trò thứ bảy. Nguồn hiện chỉ chứng minh chẩn đoán cho fresh-install; bằng chứng của candidate khác không thay thế được các cổng này.

Số liệu đọc thật trên source mới, không phải receipt thực thi:

| Miền | Kết quả tại lần kiểm đọc |
| --- | --- |
| Chẩn đoán đã giữ | 1.048.576 byte |
| Trần sau quyền mới | 1.191.936 byte |
| Còn lại | 143.360 byte, bằng peak 140 KiB của fresh riêng lẻ |
| Raw toàn chuỗi | Chưa có chứng minh upper bound. Một phản ví dụ cho phần mở rộng cần tối thiểu 147.456 byte; không phải số ngân sách đủ để xin tăng tiếp |
| Metadata hiện tại | 42.987.520 byte |
| Metadata tương lai đã mô hình hóa | 62.783.488 byte |
| Cộng quỹ chẩn đoán còn lại | Tổng 105.914.368 byte, vượt trần 105.906.176 byte 8 KiB, chưa tính đủ baseline |
| Baseline sáu vai trò | Lower bound thêm 32 KiB; tổng thiếu tối thiểu 40 KiB. Upper bound vật lý và debit trước ghi chưa được chứng minh |
| Artifact và dự phòng | 33.353.728 + 6.291.456 ≤ 41.943.040 byte, đạt miền này |
| Đĩa tại lần đọc | 32.255.258.624 < 35.197.598.080 byte theo công thức guard hiện có; số này biến động theo host |

Baseline hiện được ghi trước Budget.admit, không có debit owner chiến dịch tại điểm ghi. Đây là thiếu sót pipeline. Tăng thêm vài KiB sẽ không chứng minh được tính đầy đủ của mô hình. Phản ví dụ raw ở trên mô tả yêu cầu mở rộng từng vai trò; guard raw cộng dồn hiện tại vẫn được giữ và sẽ từ chối sớm hơn, không có thử nghiệm nhận thêm raw vượt guard.

## Gói sửa tận gốc tiếp theo, trong các trần hiện có

1. Chốt một mô hình lifecycle cho toàn sáu/bảy vai trò, bao phủ mọi prefix thành công, một lỗi, đóng độc lập và restart. Giữ nguyên mọi byte raw được yêu cầu; không tự đổi nghĩa bộ đếm.
2. Quan sát baseline trong bộ nhớ, admission bằng cùng quan sát đó, rồi ghi qua debit thật của owner đã khai báo. Chứng minh owner còn đủ cho các nghĩa vụ khác; không hấp thụ chi phí ngầm.
3. Chứng minh một định dạng lưu lossless cho control, output thường và lỗi, với phục hồi đúng bản gốc. Chỉ loại mã không còn được gọi sau khi kiểm toàn bộ import/call/reader. Khả năng tiết kiệm đủ hiện CHƯA ĐƯỢC CHỨNG MINH.
4. Kiểm tổng ngân sách trên đường gọi thật trước khi đóng gói đúng một bộ APK–host–profile. Chỉ khi toàn chuỗi đạt mới cài mới, qua SDK/G1 và chạy SITL ngắn. Không chạy fresh riêng rồi thay candidate giữa đường.

Không đề xuất tăng tiếp từ một lower bound. Phần sửa mô hình toàn vòng đời chưa hoàn tất; không kết luận beta đạt hoặc vấn đề đã giải quyết dứt điểm.

## Đường dẫn kiểm tra

- Source manifest: `planning/betasimrc02/runtime-campaign22/source-manifest.json`
- SHA256 manifest: `41550f4d1b321207be50149344c3f5cbb54426b299b7b52444cfd1f72f07745a`
- Auditor đọc thật: `planning/betasimrc02/runtime-campaign22/campaign_admission.py`
- Quyết định kiến trúc: `docs/ADR-RUNTIME-CAMPAIGN22.md`
- TIP và phạm vi quyền: `delivery/TIP-RUNTIME-CAMPAIGN22.md`

Lệnh kiểm đọc: `python3 -I -S -B planning/betasimrc02/runtime-campaign22/campaign_admission.py --goal polygon`. Exit 2 nghĩa là whole-objective bị từ chối; báo cáo source-only không phải quyền mở runtime. Không chạy lại assembler với `--seal`: manifest đã được tạo một lần.
