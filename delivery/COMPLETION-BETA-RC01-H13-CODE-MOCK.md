# BETA-RC01 H13: hoàn tất code/mock, beta chưa nghiệm thu

Ngày 03/11/2026. Phạm vi mới nhất của anh: “Chỉ hoàn thiện code/mock lúc này”.

## Kết quả sử dụng

Đã chuẩn bị một runtime cô lập có kế hoạch kiểm thống nhất và một CLI cho các bước SDK → native → nhiệm vụ → lỗi/khôi phục → tích hợp. Kế hoạch ràng buộc cả bộ đọc Python và Node vào cùng nguồn đã kiểm, tránh sai lệch slot, bản chạy, số thế hệ journal hoặc bằng chứng đầu vào. Chưa chạy hành trình này trên Android–SITL với H13.

Phạm vi code/mock: đạt QA. Toàn milestone beta: NOT READY.

## Các thay đổi chính

| Yêu cầu | Đã thực hiện và kiểm bằng mock/replay | Còn thiếu thực tế |
| --- | --- | --- |
| Một kế hoạch chạy | 16 vai trò hữu hạn; slot, thời lượng, dự phòng thế hệ và ranh giới archive dùng cùng asset được pin | Chưa chạy kế hoạch H13 |
| Đúng bản và phiên | Hai cold boot mới phải cùng candidate và khác boot UUID; không dùng cặp SDK H11 hoặc m1001 làm cặp mới | Hai cold boot H13 chưa chạy |
| Tiếp tục đúng dữ liệu | Dùng anchor 83 file/9 thư mục, gen10/direct2; replay byte gốc, không quay về giả định 75 file | Chưa có phiên native H13 mới |
| Chỉ thử một lần | Sửa lệch tên cờ resume; chặn gọi lặp kể cả sau từ chối trước dispatch; không có g108 tự động | Chưa kiểm bằng runtime thật |
| CLI không mơ hồ | Từ chối cờ định danh trùng, viết tắt, override slot/run/seconds và sai driver/role; inspect không chạy actor | Chỉ được kiểm tại ranh giới mock |
| Đóng SDK có bằng chứng | Kiểm flight claims mâu thuẫn, argv/output sync gốc và capture thực; normal close không dựa riêng exit0 | Chưa có closure H13 thực |
| Giữ guard và dữ liệu | Source/writer contract, SHA/mode, nguồn cũ và gói bàn giao đều đã đối chiếu | Chưa có nghiệm thu liên tục 600 giây |

Đường health/physics/IPC nóng giữ nguyên H12; không đưa đọc role plan vào vòng frame. Không tuyên bố đã sửa nguyên nhân timeout G106.

## Kiểm chứng

- 52 phương thức kiểm Python hồi quy đạt.
- 19 tình huống Node tổng hợp đi qua bộ đọc đầy đủ đạt.
- QA độc lập có thêm 11 phương thức kiểm parser, role, raw và closure đạt. 24 predicate bites lồng bên trong không cộng thành kiểm sản phẩm riêng.
- Root đối chiếu 151 file nguồn, 28 file bổ sung và 291 product pins. Writer contract: 263 vị trí ghi tiềm năng, 14 owner, ngân sách tương lai 60.686.336 byte. Đây là kiểm cấu trúc/source, không phải số frame hoặc chứng nhận tính năng bay.
- Tính đóng gói thuần: dự toán tổng artifact 16.109.568 byte trong trần 20.971.520 byte, vẫn tính các pool cũ. Đây không phải admission vận hành, chưa tạo candidate hay thay bản được chọn.

Không chạy SDK/emulator, ArduPilot, Activity hay browser phục vụ runtime trong pha H13. Không build, ký hoặc cài APK; không commit/push hoặc sửa bản bàn giao.

## Vấn đề vẫn mở

G106 đã thất bại trước Activity vì HostHealth không phản hồi trong guard 100 ms. Trace xác nhận deadline miss; nguyên nhân chính xác còn UNKNOWN. Không đủ bằng chứng quy lỗi cho một tiến trình host cụ thể hoặc cho snapshot.

Lượt STATUS-only m1001 trước đó đã đóng bình thường, giữ đúng raw 83 file và không có quyền bay. Counter thời gian hoàn tất lớn nhất là 12,062083 ms; raw của mẫu lớn nhất đã bị ghi vòng. Tám mẫu raw cuối có thời gian lớn nhất 0,487917 ms. Phạm vi mẫu này không chứng minh lỗi G106 đã được sửa, không thay SDK qualification và không nghiệm thu beta.

G1 H13 chưa chạy. G2, G3 và G4 chưa đạt điều kiện tiên quyết. Chưa có bằng chứng tích hợp liên tục 10 phút của bản H13, và chưa nghiệm thu HeraHub/payload thật hay production.

## Bảo toàn

Root kiểm lại tại thời điểm kết thúc: 10.690 đường dẫn thuộc baseline bảo vệ khớp SHA, kích thước và mode; các HOLD H11/H12 nguyên vẹn; bốn gói bàn giao riêng còn đúng byte. Repo public và workspace tiếp nhận giữ nguyên commit và sạch. Repo gốc giữ nguyên HEAD cùng 98 tracked deletions đã tồn tại từ trước, không khôi phục hoặc stage các đường dẫn đó.

HOLD01 chưa được nghiệm thu được giữ nguyên cùng sáu preimage; HOLD02 thay thế sau sửa QA. Không viết lại ENDURE, không khôi phục quyền hay tự dọn bằng chứng. Đây là đối chiếu tại thời điểm kiểm, không chứng minh mọi đường dẫn luôn hiện diện liên tục trong lịch sử. Fixture kiểm thử của tác vụ đã dọn; không có bản sao toàn dự án hoặc dependency mới trong /tmp.

## Bước tiếp theo

Khi anh cho tiếp tục runtime: kiểm điều kiện host và admission thực tế, đóng gói đúng source đã QA, kiểm hai cold boot mới cùng bản, rồi G1 với hai phiên native và độc lập đối chiếu dữ liệu/đóng phiên. Sau G1 mới kiểm polygon/corridor cùng video/payload, mất link, AP reboot và restart. Chỉ chạy 600 giây liên tục sau các lượt ngắn đạt. Giữ HostHealth100 ms, writer200 ms, freshness250 ms, lease200 ms, sàn đĩa10 GiB cùng reserve/forecast và các guard khác. Nếu guard lỗi, bảo toàn lần thử và dừng; không tự chạy lại hoặc nới thước đo.

Giá trị đã đo trong pha này là tính nhất quán và khả năng từ chối bằng chứng sai bằng code/mock. Chưa đo lợi ích hiệu năng hoặc độ ổn định bay của H13. Đối chứng LLM không áp dụng cho phần kiểm chứng xác định này.

## Tài liệu và bằng chứng

- [Runbook và lệnh mock](../planning/betarc01/runtime-h13/H13-RUNBOOK.md)
- [HOLD02](../planning/betarc01/runtime-h13/BUILDER-RUNTIME-H13-HOLD02.json)
- [QA độc lập](../evidence/betarc01/qa/H13-INDEPENDENT-QA-GATE01.json)
- [Root kiểm source và dự toán](../evidence/betarc01/qa/ROOT-H13-SOURCE-PACKING44.json)
- [Root kiểm bảo toàn cuối](../evidence/betarc01/qa/ROOT-H13-FINAL-PRESERVATION45.json)
- [Trạng thái tiếp tục](../evidence/betarc01/ROOT-H13-WORKING-STATE02.json)

HOLD02 SHA-256: 0cae60615921338ea80498030cfbcef6404d4d5f23cb9fb9c1b82a7309e1b972.
QA gate SHA-256: f61fc96f7f23550009ca2b37fc208b439326dfadb6afe2404a7cf06a52413c9a.
