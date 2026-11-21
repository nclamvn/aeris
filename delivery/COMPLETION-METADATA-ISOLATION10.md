# METADATA-ISOLATION10

04/11/2026. **G1 native Android đạt. Chưa nghiệm thu Android–SITL.**

| Cổng | Kết quả | Dữ liệu đối chiếu |
|---|---|---|
| Mock khóa writer | PASS | Quét bị giữ có kiểm soát. Bản gốc commit sau 254,998 ms và từ chối đúng hạn 200 ms. Hai ca cùng điều kiện sau sửa commit bền vững trong 4,788 và 4,662 ms. |
| Đọc lạnh G108 | PASS, chỉ forensic | m1605 đóng bình thường, 24 lệnh chỉ đọc và 0 request điều khiển. TAR 272.384 byte khớp từng byte với G108 sau lần đóng thứ nhất. Đủ 90 file, 9 thư mục và workspace revision 1. |
| Hai cold boot | PASS | m1701 và m1702 có kernel boot khác nhau. Cả hai kiểm đúng APK và toàn bộ TAR, SDK/guardian/outer đều exit 0. Chỉ đọc, không mở Activity. |
| Native G1 | PASS | G109 hoàn thành sau 107,06 giây. Hai tiến trình Android khác nhau, 6 STATUS gốc, 4 lệnh quản lý đối chiếu đúng dữ liệu gốc. Workspace giữ nguyên sau restart. Hai journal mới đóng bền vững. |
| Android–SITL ngắn | BLOCKED trước khi launch | Guard journal yêu cầu 6 đang giữ + 2 của lượt mới + 2 theo kế hoạch + 2 dự phòng = 12, vượt trần 8. Kiểm nguyên bản từ chối lưu trữ journal OPEN cũ. |
| Android–SITL 10 phút | NOT RUN | Phụ thuộc lượt ngắn đạt. |

Kiểm kê định kỳ HostHealth giữ khóa cùng writer chỉ cho thư mục đang ghi và trạng thái ledger tại thời điểm quét. Quét lịch sử, source, artifact và AVD được thực hiện ngoài khóa, với kiểm đường dẫn, fingerprint và đối chiếu accounting. Hạn kiểm kê 2 giây vẫn tính từ lúc bắt đầu. Các đường kiểm admission, proof vòng đời và đóng phiên vẫn dùng quy trình đồng bộ gốc. Một stall khi đọc thư mục đang ghi vẫn có thể giữ khóa. Mock chứng minh cơ chế chờ khóa và tác dụng trong ca được tái hiện. Trace G108 cũ chưa xác định được chủ khóa hoặc nhánh quét cụ thể.

G109 ghi lại 12 thao tác UI từ quan sát HTTP gốc đến dispatch ADB trong 40,652–90,005 ms. 11 thao tác còn đủ dữ liệu chi tiết các chặng, thao tác cuối có dữ liệu HTTP và lệnh ADB gốc đủ để đối chiếu hạn 200 ms. Trace writer ghi nhận 28 thao tác và giữ hai mẫu cuối, 1,877 và 2,033 ms, không có cờ lỗi đóng băng trace. Đây là bằng chứng cho lượt G109, chưa phải phân bố độ trễ của toàn bộ writer hoặc tải SITL.

TAR cuối G109 có 98 file, 9 thư mục. So với mốc đọc lạnh, 90 file cũ được bảo toàn với phần registry chỉ nối thêm. Workspace revision 1 giữ đúng nội dung và head. Registry có 14 thế hệ, 6 journal trực tiếp, 8 archived, 0 record và 0 giao dịch pending. Journal OPEN cũ 08774b1ad5e0452abbf1f6ebf17c11b2 giữ nguyên, không có chứng cứ CLOSE. Lượt G108 vẫn giữ trạng thái FAIL và log gốc. Các lượt G109 không cấp lại quyền, không mở AP hay gửi lệnh bay.

Candidate thử `418e0c1edd044433e8fc63f6d2bd64b22bcfc423740fdeeeefed52e353a27110` dùng đúng APK development cũ. Không build hay ký APK mới. Tại admission G109 có khoảng 20,42 GiB trống, artifact 19.734.528 byte dưới trần 20 MiB, metadata còn dự phòng 1.306.624 byte. Giữ writer/UI 200 ms, HostHealth 100 ms, freshness 250 ms, giới hạn metadata, nguồn, dung lượng và quota journal gốc. Chưa đánh giá freshness của thao tác bay trong môi trường SITL ở mốc này.

- [Mock gốc và bản sửa](../evidence/betarc01/qa/G108-CENSUS-ISOLATION-BUILDER01.json)
- [Cổng QA source và mock](../evidence/betarc01/qa/METADATA10-INDEPENDENT-GATE01.json)
- [Kiểm đọc lạnh G108](../evidence/betarc01/qa/METADATA10-M1605-COLD01.json.gz)
- [Hai cold boot](../evidence/betarc01/ROOT-METADATA10-TWO-SDK-ACCEPTANCE01.json)
- [Đối chiếu độc lập G109](../evidence/betarc01/qa/METADATA10-G109-INDEPENDENT-COLD01.json)
- [Timing G109 và kết quả từ chối G2](../evidence/betarc01/qa/METADATA10-G109-ROOT-AND-G2-GATE01.json)
- [Kiểm bảo toàn cuối](../evidence/betarc01/qa/METADATA10-FINAL-PRESERVATION01.json)
