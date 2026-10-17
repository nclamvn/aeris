# CyberHawk · Kế hoạch nghiệm thu và ưu tiên AERIS

15/10/2026 · **Ma trận đã lập; nghiệm thu sản phẩm chưa đạt/chưa kiểm.** Đây là tài liệu nội bộ để chuẩn bị, không phải đề xuất thương mại đã gửi khách.

- [Ma trận 30 tiêu chí](ACCEPTANCE-MATRIX.md): cấu hình/dữ liệu, cách kiểm, đối chiếu độc lập, PASS/FAIL đề xuất, gap, unknown và chủ trì.
- [Roadmap cập nhật](ROADMAP.md): 10 hạng mục, phụ thuộc, gate ra và những việc chuyển xuống sau.
- [Intake và kịch bản demo](INTAKE-AND-DEMO.md): thông tin cần lấy, gate bench/HIL/field và mẫu hồ sơ phép kiểm.
- [Dữ liệu máy đọc](acceptance-matrix.json) và [roadmap JSON](roadmap.json).

## Ba thay đổi quyết định

| Ưu tiên | Kết quả cần đạt | Hiện trạng và gap chính |
|---|---|---|
| P0 · Phase One | Dùng được đúng camera khách đang có, điều khiển/gimbal/video và thu ảnh gắn với nhiệm vụ | Chưa có model/firmware/API chính xác; chưa có camera thật để bench. P22/A28 mới chứng minh lớp giao thức/routing có giới hạn với peer giả lập |
| P0 · Dual-operator | Pilot giữ quyền bay, operator giữ quyền payload; bàn giao và mất kết nối rõ ràng | Từ nhóm Later/P2 chuyển lên P0. Chưa có hệ hai tay cầm thực, xác thực production hoặc chính sách handover/loss được duyệt |
| P0 · Nhiều payload | Nhận diện và gửi đúng thiết bị, thay tải theo cấu hình, hoạt động đồng thời trong ngân sách đã kiểm | Chưa chốt tổ hợp khối lượng/CG/điện/link/nhiệt. Không dùng số endpoint mô phỏng để chứng minh chở bốn tải |

Native HeraHub, ảnh/video thật, preflight/Home/AUTO và review là các gate dùng chung bắt buộc. AUTO63 vẫn PARTIAL; chưa có chuyến AUTO thật được nghiệm thu. Phase One, dual-operator và mọi cấu hình nhiều payload của CyberHawk đều **NOT_CHECKED ở cấp nghiệm thu khách hàng**.

Các nội dung NDAA, 45+ phút với Phase One/Starlink, fit backpack, môi trường và lead time phải có hồ sơ cấu hình/đối chiếu riêng. Ghi chú cuộc họp chưa chứng minh các claim đó. Chưa có email yêu cầu chính thức, ngày demo hoặc năm rollout xác nhận.

## Thứ tự làm tiếp

1. Chốt exact Phase One inventory, hai-controller topology, quyền/loss policy, tổ hợp tải và formal must/nice list; giữ field chưa biết là unknown.
2. Chuẩn bị contract/corpus Phase One + dual-operator authority + routing nhiều payload trong module cô lập. Có thể làm schema, negative replay và review trước SDK; không bịa lệnh API.
3. Đóng gate Home/AUTO; ghép native input/video và bench đúng cấu hình khi có quyền và phần cứng.
4. HIL lỗi → demo inspection có kiểm soát → ảnh/gói bên nhận → endurance/cấu hình → nghiệm thu/phát hành. Mỗi lớp có kết quả riêng.

AI nâng cao, tower automation rộng và thêm đồ họa simulator chuyển sau đường điều khiển/ảnh thực của khách. Thermal/corona/LiDAR lên P0 nếu requirements chính thức yêu cầu. Tính năng tránh vật cản là bonus trong ghi chú, nhưng không làm giảm yêu cầu an toàn khi bay gần công trình.

## Toàn vẹn và phạm vi lượt này

Kiểm đầu lượt phát hiện **125 đường dẫn bảo vệ thiếu**, không có sai SHA ở các file đọc được. Có font, gói ký và bằng chứng cũ trong danh sách; nguyên nhân chưa biết. Gate toàn bộ hồ sơ **FAIL_PREEXISTING_MISSING_PATHS**; không tự khôi phục/xóa hoặc viết lại lịch sử. Xem [hồ sơ sự cố](../../evidence/cyber64/preservation-incident.json).

Không sửa roadmap lịch sử, source/candidate, SOT hay ENDURE; không chạy lại soak, SITL/emulator, build/ký APK hoặc liên hệ khách. Dung lượng đầu lượt khoảng 28,6 GiB, ngân sách tài liệu 8 MiB, giữ sàn 20 GiB. Các báo cáo cũ được đọc và kiểm hash, không chạy lại phép kiểm phần mềm/phần cứng của chúng.

Chi tiết kiểm tài liệu: [planning verification](../../evidence/cyber64/planning-verification.json). Kiểm này không phải nghiệm thu flight hay đánh giá độc lập; một agent thực hiện các pha tuần tự.
