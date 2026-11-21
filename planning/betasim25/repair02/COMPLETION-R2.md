# BETA-SIM25 R2 | Bản vá slot và kết quả admission

Yêu cầu của lượt này là ghép bản vá slot vào bản kế tiếp, kiểm qua đường khởi động, rồi chạy Android–SITL ngắn nếu admission đạt. Lượt 10 phút phụ thuộc vào kết quả lượt ngắn. Trần artifact là 40 MiB và khoản dự phòng tối thiểu là 5 MiB.

Bản nguồn R2 cô lập đã lấy slot cài mới `m4901` từ release plan được khóa SHA. Cùng một phép đối chiếu case root được dùng khi kiểm nguồn reader, kiểm trước khi mở Guardian và vào trình cài đặt. Bản nguồn gồm 198 file đóng gói, 483 pin đầu vào và 317 điểm ghi. Đã so lại cấu hình thời gian 100/200/250 ms, sàn đĩa 10 GiB, tốc độ mô phỏng 1×, giới hạn bù 500 ms, đủ frame và fsync trước sensor với R1.

Chạy lại độc lập đạt 6/6 ca trong 13,582 giây. Ca đối chứng tái hiện lỗi từ chối slot mới của bộ kiểm R1. Các ca R2 đi qua supervisor đến ranh giới tạo tiến trình con, bộ nạp driver đến ranh giới tạo owner và `WorkbenchRuntime.bootstrap` đến kiểm nguồn điện trong adapter Guardian. Chúng kiểm cả slot lạ, trần artifact, nguồn điện yếu và hành vi từ chối dùng lại hồ sơ bàn giao R1. Tiến trình, quyền và phần ghi state chưa được cấp đều dùng mock trong các ca đó.

Admission chỉ đọc của bản nguồn trả exit 2. Dung lượng đĩa đạt 47.227.240.448 byte so với 35.197.598.080 byte yêu cầu. Hai điều kiện trong ứng dụng vẫn chặn lượt thực.

- Dự toán theo đúng file của bản R2 và cách đóng gói hiện tại là 794.624 byte bổ sung. Pool hiện dùng 36.311.040 byte. Giữ dự phòng 5 MiB trong trần 40 MiB chỉ còn 389.120 byte, thiếu 405.504 byte. Dự toán đã tái sử dụng các object khớp SHA và chưa tính phần bổ sung để bàn giao R1. Quy tắc cấp artifact riêng của R1 chỉ nhận candidate R1.
- Hồ sơ bàn giao khóa với ledger `m4701` và danh sách slot của R1 nên từ chối bộ slot R2. Đo trên ledger gốc `m4801` cho thấy quỹ campaign còn 999.424 byte. Giữ chỗ 24.576 byte cho registry theo mô hình hiện tại chỉ còn 974.848 byte, thấp hơn yêu cầu 978.944 byte ngay trước baseline. Quỹ chẩn đoán còn đúng 151.552 byte cho lượt cuối. Khoản lease 245.760 byte của R1 vẫn nằm trong sổ lỗi và không được tính làm tiền khả dụng.

Candidate R2 chưa được đóng gói. Chưa tạo slot, profile hay tiến trình thật của lượt R2. Bài Android–SITL ngắn và bài 10 phút đều chưa chạy. Đã đối chiếu SHA, mode và kích thước của 12.799 file bảo vệ gồm 301 file ENDURE, 445 file lượt trước, 220 file nguồn R1 và 28 file bằng chứng R1. Không có file thiếu hoặc sai lệch trong các bộ này. Manifest và closure của candidate R1 qua kiểm lại.

Để mở lượt tiếp trong cùng các trần, cần chứng minh một lần cả hai việc. Cấu trúc đóng gói cần lưu các bảng pin trùng một lần và kiểm SHA từ mọi đường đọc. Bàn giao cần ràng buộc bằng chứng và khóa của `m4801`, giữ các khoản treo đã ghi và đối chiếu phần nghĩa vụ baseline đã trả từ biên nhận của đúng lượt. Đo lại kích thước và ngân sách toàn vòng đời trên chính bản đã ghép trước khi đóng gói.

- [Kiểm mock qua đường khởi động](test_startup_path.py)
- [Dự toán artifact trên bản R2](forecast.json)
- [Kết quả admission chỉ đọc](source-admission-refused.json)
- [Đối chiếu quỹ từ ledger R1](predecessor-capacity.json)
