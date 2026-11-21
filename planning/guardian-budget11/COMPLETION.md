# GUARDIAN-BUDGET11

Chưa giải quyết được thiếu 20.736 byte Guardian. Không báo DONE hoặc READY. Đã hoàn tất chẩn đoán có kiểm bác bỏ, kiểm mock qua assessor thực và kiểm lại admission thật đúng một lần; không tạo thêm candidate hay chạy Android/SITL.

## Vì sao nhiều lượt sửa vẫn không qua mốc

Có hai việc khác nhau: sửa lỗi cục bộ của runtime và chứng minh đủ ngân sách chạy đến cuối mốc. CAPTURE10 sửa được lỗi capture và qua mock, nhưng owner Guardian của chiến dịch vẫn mang toàn bộ khoản đã tiêu và 29 lease lỗi từ các lượt trước. Trong khi đó admission vẫn dự trù đủ 15 vai trò, không chỉ chuyến kiểm ngắn đang muốn chạy.

Như vậy một bản sửa đúng không tự tạo ra năng lực tài nguyên còn thiếu. Mỗi lần mở runtime rồi lỗi có thể làm quỹ còn lại nhỏ hơn. Tiếp tục đóng gói, chạy và xin tăng một ít quỹ sau mỗi lỗi là cách quản lý không bền vững. Tôi dừng vòng đó ở lượt này: không lấy test xanh thay bằng chứng ngân sách, không đổi guard để phát READY.

## Phép kiểm và kết quả

Assessor `startup_budget.assess` của candidate đã niêm phong được gọi với đúng vector tiền của predecessor, dưới sáu khóa thật. Chỉ lớp `require_role` được mock cho hàm đánh giá thuần, không tạo Selection, registry hoặc quyền actor. Ledger và lineage gốc được kiểm bằng reader hiện hữu.

| Đại lượng | Byte |
|---|---:|
| Guardian remaining | 1.523.456 |
| Protected close/cleanup holds | 204.800 |
| Tổng cận normal của 15 vai trò | 1.507.328 |
| Peak đồng thời hiện hành | 241.664 |
| Nhu cầu net sau trừ holds đúng một lần | 1.544.192 |
| Thiếu | 20.736 |

Tám kiểm bác bỏ/điểm biên đạt:

1. Vector gốc bị từ chối đúng Guardian; không có blocker nguồn, đĩa hoặc owner khác.
2. Cấp giả định thêm 20.735 byte vẫn thiếu một byte và bị từ chối. Không ghi khoản giả định này vào ledger.
3. Cấp giả định đúng 20.736 byte chạm biên capacity; đây không phải quyền chạy và không được áp dụng thực tế.
4. Protected holds đã trừ đúng một lần; không có khoản trùng 204.800 byte để lấy lại.
5. Dùng cận query chính xác 12.544 byte cho hai phase sau prime chỉ hạ peak từ 236 xuống 232 KiB do phase preparation trở thành cận. Vẫn thiếu 16.640 byte, nên không đóng gói một bản sửa không giải quyết toàn mốc.
6. Ngay cả giả định bỏ hết query, vốn không được phép, phase primed-record vẫn là 228 KiB và còn thiếu 12.544 byte.
7. Không thể lấy một mức tối thiểu byte giả định của các owner khác để trừ khỏi quỹ Guardian: append frame vào phần còn trống của block có thể tạo charge bằng 0. Đã kiểm qua `_bound` thực trên file thật, không credit từ tỷ lệ nén hay số đo trung bình.
8. Đủ 29 lease / 4.079.872 byte giữ nguyên, refund bằng 0; ledger gốc không đổi SHA.

Kết luận này chứng minh mô hình cận hiện đang chọn không vừa vector quỹ hiện tại. Nó không chứng minh mọi kiến trúc lưu trữ tương lai đều không thể vừa, và không tạo quyền bỏ log hoặc giảm scope âm thầm.

## Admission thật

Dùng nguyên candidate CAPTURE10 và supervisor gắn SHA, không `--execute`. Kết quả:

- `REFUSED`: duy nhất `SOURCE_PROFILE_REMAINING_GUARDIAN_AND_ACTIVE_PEAK`.
- Sáu khóa giữ đúng; registry không publish, không bàn giao writer.
- AC, pin 100%; đĩa trống 35.739.004.928 byte, required 31.348.255.360 byte. Dọn đĩa thêm không sửa được khoản thiếu owner Guardian này.
- Không tạo slot m6001, AVD hoặc tiến trình Android/SITL. Không retry actor.

Candidate không build lại, không đổi forecast hoặc trần, không dùng dự phòng artifact 5 MiB. Không xóa log/candidate, không hoàn lease, không sửa ENDURE, không ký hay commit/push.

## Điểm dừng PM và bước có ý nghĩa tiếp theo

Không tạo candidate mới chỉ vì đã tìm được một khoản tiết kiệm nhỏ hơn deficit, và không chạy lại cùng candidate/ledger/profile với hy vọng blocker ngân sách tự hết. Không thể hứa ngày beta khi chưa có một cấu hình tích hợp vừa ngân sách và chạy ổn định qua cổng ngắn.

Việc tiếp theo cần là một quyết định kiến trúc/nghiệm thu trọn vẹn: xác định mốc qualification ngắn cần chính xác những bước nào, ràng buộc quyền chạy với phạm vi ấy ở cả launcher và runtime, rồi chứng minh ngân sách thành công cùng nhánh lỗi trước khi đóng gói. Nếu giữ nguyên phạm vi 15 vai trò, phải chứng minh một thay đổi lưu trữ hoặc cấp phát giảm đủ cận toàn vòng đời mà vẫn giữ toàn bộ byte và lease. Chưa có chứng cứ đó trong lượt này. Thu hẹp phạm vi không được gọi là beta G0–G4 và sẽ không được áp dụng âm thầm.

Đây là công việc thay hợp đồng phạm vi/lifetime, không phải xin thêm 20.736 byte hoặc sửa tiếp một hằng số query. Chỉ khi bản thiết kế và chứng minh đó đạt mới mở một candidate kế nhiệm; không tự mở vòng sửa kế tiếp trong hồ sơ này.

Hồ sơ: `diagnose.py`, `diagnosis.json`, `screen.py`, `admission.json`, stdout/stderr gốc và `integrity.json`. Các fixture thử append trong checkout đã gỡ; không tạo file ngoài repo trong /tmp.
