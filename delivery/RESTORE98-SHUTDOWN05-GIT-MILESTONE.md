# Phục hồi 98 đường dẫn và mốc source SDK shutdown05

Ngày 03/11/2026. Phạm vi: kho private `nclamvn/aeris`, nhánh `integration/beta-sim`. Không thay đổi kho bàn giao.

## Phục hồi và toàn vẹn

Khôi phục đủ 98 file đang thiếu, tổng 38.140.043 byte, từ đúng Git blob của commit gốc `30afe0e52420f7361423062382ca3ae35a909535`. HEAD và index của từng file khớp trước khi phục hồi. Sau phục hồi, từng file khớp Git blob SHA-1, SHA-256, size và mode; không ghi đè file có sẵn. Không còn tracked path bị thiếu.

Danh sách đầy đủ: [RESTORE98-SHA256.json](RESTORE98-SHA256.json), SHA-256 `8f213ced336347b69a383ca587a1f1afadc38a1bccec6d9090fc8cdefdd0e07b`.

Các file phục hồi không xuất hiện như sửa/xóa trong commit mới vì byte của chúng giống hệt commit gốc. Bản ghi này xác nhận sự kiện phục hồi; không suy ra các đường dẫn hiện diện liên tục trước đó. Toàn bộ file tạm atomic của tác vụ đã được dọn, gói/evidence gốc được giữ nguyên.

Kiểm toàn vẹn sau phục hồi: 10.798 đường dẫn bảo vệ, 156 source HOLD06, 44 input bổ sung, 322 pins và ba candidate cũ đều khớp fingerprint tại thời điểm kiểm. Không viết lại ENDURE, lịch sử các lần lỗi hoặc báo cáo QA đã đóng. Các báo cáo STATUS trước đó có nội dung “98 file thiếu” là snapshot trước phục hồi; phần hiện trạng đường dẫn đó được cập nhật bởi biên bản này.

## Phần source được lưu tại mốc này

- ADMISSION04: ghi đúng free/required/admitted của chính lần so sánh startup gốc, không suy luận từ truy vấn dung lượng về sau.
- SDK shutdown05/HOLD06: một lệnh đóng đúng emulator sở hữu, vẫn yêu cầu actual SDK exit0 và guardian exit0; lỗi đóng không thể đi tới terminal tích cực. Giữ đủ EOF, sync, census/audit và đối chiếu thứ tự thời gian gốc.
- Lưu TIP, HOLD04/05/06, preimages/diff, mock và báo cáo phạm vi đã kiểm. Không sửa source/candidate đóng băng, không thay SDK/profile, build/ký APK hoặc khởi động runtime.

HOLD06 SHA-256: `07cc5ec0ae6ac3edbea413259f8176e9457a2dc12b8b57e7fef2503591c905ac`.

QA gate nguồn/mock SHA-256: `0bbadb92c3623f1345ff6077031191c8ae9e3430046c4ee49d69e746a9fbdc38`.

## Kiểm lại trước commit

Root chạy lại đúng các mock đã QA: 70 phương thức Python, 19 mô hình Node và source gate ở chế độ chỉ đọc, tất cả exit0. Source và các input được ghim giữ nguyên checksum sau kiểm. QA độc lập trước đó còn có 8 kiểm biên, trong đó ca ghép census sau shutdown vào trước shutdown đã bị từ chối. Không cộng lặp các lượt kiểm thành chứng nhận chất lượng sản phẩm.

Raw/runtime/evidence host vẫn theo chính sách `.gitignore`; không đưa credentials, APK, ảnh đĩa, runtime output hoặc gói bàn giao riêng vào commit. Các receipt đầy đủ được giữ cục bộ:

- `evidence/betarc01/qa/ROOT-RESTORE98-PRECHECK01.json`
- `evidence/betarc01/qa/ROOT-RESTORE98-RESULT01.json`
- `evidence/betarc01/qa/ROOT-RESTORE98-INTEGRITY01.json`
- `evidence/betarc01/qa/ROOT-RESTORE98-MOCK01.json`, SHA-256 `97cf64b48fa7483062edf9fc4fa88a39b0f6de4edb1ca6c1b80ab7624ec07d55`

## Giới hạn sản phẩm còn lại

Source/mock đạt, nhưng qualification SDK mới và Android–SITL ngắn chưa chạy do điều kiện nguồn ở lượt trước không đạt. Chưa chứng minh SIGABRT -6 đã hết trên SDK thực tế, chưa nghiệm thu beta. Giữ exit0, freshness250ms và toàn bộ guard; không retry slot đã dùng, không nâng ngưỡng hay thay thế bằng PASS từ mock. Bước còn lại là qualification hai cold boot cùng candidate, rồi G1/native và Android–SITL ngắn khi admission thật đạt.

## Ngoại lệ trình bày của chứng cứ diff

`git diff --cached --check` trên source/tài liệu thông thường đạt. Kiểm cả bản patch lưu nguyên byte báo đúng một dòng tại `planning/betarc01/active/SHUTDOWN05-SOURCE.diff:150`: dòng ngữ cảnh rỗng trong unified diff có ký tự khoảng trắng dẫn đầu. Giữ nguyên byte bản patch đã ghim SHA trong HOLD05/HOLD06; không sửa chứng cứ chỉ để xóa cảnh báo hình thức. Đây không phải dòng source mới có trailing whitespace.
