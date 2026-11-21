# OPEN11. Kiểm điều kiện archive journal

04/11/2026. **Preflight chỉ đọc đã qua kiểm. Journal OPEN của G109 tiếp tục chặn archive và SITL.**

## Phạm vi và kết quả

| Cổng | Kết quả | Chứng cứ |
|---|---|---|
| Mock cổng kiểm archive | PASS | Chấp nhận tập CLOSED có hồ sơ đúng. Từ chối head lùi, journal thiếu, pending, UNRESOLVED, định danh sai, STATUS gắn sang generation khác và CLOSE tự tạo có hash hợp lệ nhưng thiếu STATUS gốc. |
| Đối chứng lịch sử m801 | PASS trong phạm vi hồ sơ | Hai journal trực tiếp có bằng chứng đóng từ G105, đối chiếu đúng TAR và STATUS/ACK gốc. Kết quả chỉ phản ánh mốc m801. |
| Đối chiếu G109 | BLOCKED | Journal `08774b1ad5e0452abbf1f6ebf17c11b2` còn OPEN trong tập sáu journal trực tiếp. |
| Archive | NOT RUN | Không có CLOSE gốc và chưa đạt điều kiện all-direct của giao thức Registry17. Không gửi PREVIEW, APPLY hoặc RECOVER. |
| Android–SITL ngắn | BLOCKED trước khi launch | Guard yêu cầu `6 + 2 + 2 + 2 = 12` vị trí journal, giới hạn 8. |
| Android–SITL 10 phút | NOT RUN | Chỉ mở sau khi lượt ngắn đạt. |

## Bằng chứng gốc

TAR G109 có 297.984 byte, SHA256 `b8b3ee3f8cf01f02f9f170a20482983d49222b498e370fece576a5ce110e83b8`. Đối chiếu toàn bộ chuỗi registry với head cuối `1b6ea44999389fe9365b9e61ad5396309f84fb5d0ce74aa388ab4b1b1f6fa723` và receiver của archive gốc. Journal cần xử lý có 23 byte và 0 record. Hai dòng gốc của generation là GEN_BEGIN ở dòng 13 và GEN_COMMIT ở dòng 14. Kiểm độc lập đối chiếu 17 STATUS/ACK gốc trên G105, G107, G108 và G109. Năm journal có bằng chứng đóng. Hai STATUS G107 của journal còn OPEN, cùng PID, epoch và producer key, đều ghi worker chưa kết thúc và journal chưa drain. Kết thúc tiến trình hoặc cold boot không tạo ra chứng cứ CLOSE.

Mã nguồn khớp APK đã đóng băng chỉ ghi CLOSE qua `InputJournal.close()` của producer đang sở hữu stream. Mở Activity mới tạo generation mới. RECOVER quản trị đi qua luồng archive với cờ khôi phục và vẫn yêu cầu bộ journal đủ điều kiện. Registry G109 không có giao dịch pending. Journal OPEN giữ nguyên bytes và tiếp tục chiếm quota.

Preflight mới nằm trong experiment cô lập. Công cụ kiểm nguyên bản TAR theo profile H7, head hiện tại, candidate/APK/source, toàn bộ journal trực tiếp và bản ghi STATUS/ACK của từng journal đủ điều kiện. Bản ghi dương là kết quả kiểm hồ sơ để review. Nó không tạo plan, gọi thiết bị hoặc cấp quyền archive. Công cụ tập trung vào tập journal UNUSED, còn archive journal có record tiếp tục dùng đường kiểm P-256 và nguồn được phê duyệt hiện hành.

## Bảo toàn

Cổng OPEN11 đạt 9 phép kiểm, gồm hai lượt đối chiếu hồ sơ gốc. Ngoài ra, 22 ca Registry17 trên JVM, 14 ca Python archive và 15 ca Node P-256 đều đạt. Chỉ dùng fixture cục bộ và hồ sơ gốc. Đối chiếu lại 11.252 đường dẫn bảo vệ trước đó, 246 file các lượt gần nhất và 7 candidate bất biến. Giữ hạn 200 ms, freshness 250 ms và toàn bộ guard, source/candidate đóng băng và ENDURE. Không thay APK hay phân loại lại journal OPEN. Thư mục lớp JVM và fixture do kiểm thử tạo đã dọn sau kiểm.

- [Hướng dẫn chạy cổng chỉ đọc](../planning/betarc01/active/experiments/open-journal11/README.md)
- [Đối chiếu gốc G107 và G109](../evidence/betarc01/qa/OPEN11-ROOT-ORIGINAL-REPLAY01.json)
- [Kiểm bảo toàn](../evidence/betarc01/qa/OPEN11-PRESERVATION01.json)
- [Kết quả preflight G109](../planning/betarc01/active/experiments/open-journal11/REPLAY-G109.json)
- [Đối chứng m801](../planning/betarc01/active/experiments/open-journal11/REPLAY-M801.json)
- [QA độc lập và phép thử CLOSE tự tạo](../evidence/betarc01/qa/OPEN11-INDEPENDENT-QA01.json)
