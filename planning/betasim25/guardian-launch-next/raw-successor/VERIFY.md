# Tích hợp lưu console raw vào candidate kế nhiệm C0

## Thiết kế

Gói overlay ràng buộc SHA của C0 `m5001`, APK kế thừa, escrow `m4901`, danh sách vai trò, guard, loader, seal writer và năm mô-đun đã biên dịch. Bộ nạp dùng byte ZIP đã kiểm SHA, áp ba bản vá theo đúng ngữ cảnh nguồn R2 và giữ nguyên candidate C0 gốc.

Bộ kiểm kê và cấp phát export dùng cùng hàm nhận diện receipt ở thư mục slot do `Campaign.case` phát. Quy tắc bổ sung chỉ áp cho slot và run của C0. Writer đối chiếu toàn bộ ngữ cảnh và SHA candidate của receipt trước khi ghi.

Luồng `WorkbenchRuntime.close_guardian` gọi writer sau khi kiểm đóng Guardian và SDK đạt. Writer yêu cầu xác nhận AP và backend đã đóng theo cùng ca, dùng cận AP raw của profile, tính block của raw và AP-state, giữ guard đĩa và giới hạn publication 200 ms. Writer lưu nguyên byte, đồng bộ file và thư mục, đọc lại SHA rồi mới cập nhật ledger hiện có. Nếu hết phần raw của ca, console vẫn truy xuất từ pack gốc. Nhánh lỗi dùng đường lưu và dự phòng cũ.

Raw console là bằng chứng sau export. TAR SAF trước đó giữ đúng phạm vi snapshot của nó. Pack gốc vẫn dùng cho kiểm shutdown và các tham chiếu prefix, vì vậy ghi raw chưa giải phóng quota Guardian. Fixture mô phỏng phép đọc lại một lần sau gián đoạn. Runtime giữ quy tắc không tự chạy lại.

## Nghiệm thu

| Yêu cầu | Kết quả |
| --- | --- |
| Đường gọi đóng Guardian từ mã nạp bằng ZIP | 10 kiểm mock đạt, gồm console khó nén 500 KiB và đối chiếu ledger |
| Ghi console lỗi hoặc thiếu quota | SHA sai, receipt sai, guard đĩa và quỹ raw đầy đều đi đúng nhánh, ledger không ghi bằng chứng sai |
| Phục hồi byte đã đồng bộ trước ledger | Đúng SHA, giữ nguyên inode |
| Giữ bản gốc | Pack gốc khớp từng byte. Bộ đếm quỹ cũ không thay đổi |
| Bàn giao `m4901` với C0 `m5001` | Chạy chỉ đọc dưới sáu khóa gốc, đối chiếu escrow, ledger, pack và PID ở hai đầu |
| Bảo toàn | Bốn manifest bảo vệ R1/ENDURE khớp SHA, mode và dung lượng. 223 đầu vào R2 khớp SHA |
| SITL, shutdown thực, deadline ở tải thật | NOT_CHECKED |

Mock thay thế tiến trình và phép đối chiếu SDK, dùng receipt do mã Campaign gốc phát, encoder V2 thật và ledger ghi file thật. Biên nhận cold xác nhận mã overlay theo SHA dưới sáu khóa, giữ registry trống và ghi số đo admission. Artifact của overlay được cộng vào dự toán cùng C0 và phần dự phòng. Không có quyền actor từ gói overlay này.

[Candidate overlay](candidate-raw-overlay.zip) · [Biên nhận mock](mock-receipt.json) · [Biên nhận sáu khóa](cold-receipt.json)
