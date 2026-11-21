# BETA-CLEAN01 · Cài sạch và nhiệm vụ ngắn tái lập

**Kết quả người dùng cần.** Một bộ APK development, host runtime và profile đã khóa chạy từ dữ liệu trống. Người kiểm lấy được hai biên bản cold boot có UUID khác nhau và một hồ sơ Android–SITL từ preflight đến review, xuất SAF và kiểm lại ở receiver.

| Cổng | Phép kiểm bắt buộc | Biên nhận quyết định |
| --- | --- | --- |
| C0 · Hợp đồng trước actor | Một role plan sinh slot, run, cấu hình, AVD index và bảng vai trò của các reader. Gọi selector, bộ ghi và GuardianClient thật từ đồ thị source đã ghim, đọc file và Unix socket trong fixture. Kiểm slot cũ, slot ngoài plan, SHA sai và pack hỏng. | SHA nguồn và byte đã replay, tiến trình fixture, cổng bị chặn đầu tiên |
| A0 · Admission | Chứng minh trên cùng candidate và cùng lần kiểm đĩa, artifact kể cả dự phòng, metadata, Guardian, quỹ chẩn đoán và quyền writer dưới sáu khóa. Dự toán riêng lần cài sạch để thấy chi phí từng bước. Áp dụng cổng toàn chiến dịch hiện hành khi quyết định mở actor. | Dung lượng cần/có, từng quỹ còn thiếu, candidate/slot/escrow đúng SHA |
| G1 · Cài sạch | Xác nhận vùng dữ liệu mới, đọc đúng bản ghi Guardian vừa ghi, cài APK. Hai cold boot theo đúng profile, UUID khác, cùng APK/host/profile, xuất byte gốc và đóng exit 0. | Receipt cài, hai UUID, nguồn/tiến trình/exit và review lần khởi động |
| G2 · Nhiệm vụ ngắn | Một polygon chuẩn. Qua Home/preflight, upload/readback, thực thi SITL, hạ cánh/disarm, đóng review, xuất SAF và receiver đối chiếu SHA. | Raw AP/native, review, SAF và kết quả đối chiếu receiver |

G1 và G2 là cổng con của lộ trình beta. Bài 600 giây, corpus rộng, fault và Hera thật cần bằng chứng riêng. Tập trung sửa seam launch được ghi nhận ở R1/R2. Chỉ đưa một draft qua A0, dự trù tối đa một vòng sửa trước niêm phong và một lượt cho mỗi slot được cấp. Lượt lỗi giữ nguyên và dừng để xác định nguyên nhân. Giữ deadline 100/200 ms, freshness 250 ms, các guard nguồn, đĩa, artifact, metadata, quota, R1/R2, ENDURE và nguyên tắc không tự retry.

Chuỗi đến polygon lấy đúng sáu vai trò từ bộ kiểm hiện hành, gồm cài sạch, hai cold boot, native gate, archive journal đã chứng minh chưa dùng và polygon. Chỉ thực hiện archive khi có đủ chứng cứ theo quy tắc hiện hành. Người phụ trách phát hành kiểm A0 và quyết định có mở lượt. Người kiểm runtime đối chiếu bằng chứng theo đúng candidate ở G1 và G2. Đợt này cùng một tác giả viết và chạy fixture nên kết quả mang phạm vi tự kiểm.

Đợt này ưu tiên tái hiện và sửa hợp đồng kế nhiệm tại C0. Khi A0 từ chối, hồ sơ dừng ở trạng thái chuẩn bị, với từng điều kiện thiếu và quyết định cần giải quyết. Tổng chi phí được kiểm trước khi phát hành candidate.
