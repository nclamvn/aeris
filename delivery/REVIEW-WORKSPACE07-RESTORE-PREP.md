# Rà soát workspace và chuẩn bị khôi phục đúng SHA

Ngày 07/11/2026. Mốc Git giữ nguyên: `b02220b79c346f27e6726ff166083108f60720af`, nhánh `integration/beta-sim`.

**Đã tìm được nguồn khớp SHA cho đủ 790 đường dẫn thiếu. Chưa khôi phục, commit, push, chạy Android hoặc thay guard.**

## Kết quả

| Phạm vi | Kết quả |
|---|---:|
| File tracked thiếu theo Git | 288 |
| Đường dẫn thiếu theo manifest bảo vệ | 730 |
| Trùng giữa hai tập trên | 228 |
| Tổng đường dẫn cần chuẩn bị khôi phục | **790** |
| Đã có nguồn khớp SHA | **790/790** |
| Mâu thuẫn SHA đích trong tập thiếu | 0 |
| Dung lượng khôi phục theo tổng đường dẫn | **805.047.565 byte, khoảng 768 MiB** |

Đã đối chiếu đúng SHA của 25 manifest được ghim, tổng hợp 68.626 đường dẫn bảo vệ và kiểm sự hiện diện. Không tuyên bố đã hash lại toàn bộ 68.626 file đang có. Nội dung nguồn dùng để khôi phục được kiểm riêng, không dựa vào tên file.

361 đường dẫn có nguồn từ Git object. Blob được đọc trực tiếp, kiểm lại Git blob SHA-1, SHA-256 và số byte; không tạo checkout hoặc bản sao project. 429 đường dẫn dùng file hiện hữu có SHA-256 đúng. Kiểm cuối đã đọc lại 231 đường dẫn donor file khác nhau. Hai nhóm cuối gồm 98 fixture được tìm thấy nguyên bản tại `evidence/operator01/journal-fixtures06/`: không sinh lại fixture hoặc lấy kết quả một lượt test mới làm bản gốc.

Kế hoạch đầy đủ, gồm target, SHA, số byte, nguồn file hoặc Git object và trạng thái chuẩn bị:

- `evidence/workspace-review07/restoration-plan02.json`
- `evidence/workspace-review07/restoration-plan02.csv`

Plan01 giữ lại giai đoạn chưa tìm ra hai nội dung fixture. Plan02 là bản hoàn chỉnh hiện tại; không sửa ngược lịch sử tìm kiếm.

## Các thay đổi còn lại

Trước tác vụ này có **18 file sửa và 119 file untracked**, ngoài 288 đường dẫn tracked thiếu:

- 1 file sửa là `docs/ROADMAP.md`, thêm liên kết tới workstream fresh-install.
- 17 file sửa thuộc workspace runtime cũ `planning/betarc01/active/source/aeris_runtime`. Trong đó 8 file giống hệt bản đã lưu trong runtime cô lập của milestone vừa push, 9 file khác phiên bản hiện tại. Không tự ghi đè, revert hoặc gom vào commit khác.
- 119 file untracked gồm 16 báo cáo, 18 file demo AUTO survey và 85 file chuẩn bị/runtime/thử nghiệm lịch sử, kể cả các gói preimage. Không tự xóa các gói để làm sạch workspace. Công cụ rà soát tạo thêm trong tác vụ này được ghi riêng, không cộng vào 119 file tồn đọng ban đầu.

Workspace active cũ không còn đúng snapshot HOLD09: 15/159 source, 6/68 additional inputs và 3/455 product pins khác snapshot đó. Đây là so sánh với một HOLD lịch sử, không đủ để quy kết sửa trái phép hoặc lỗi dữ liệu. Không dùng báo cáo HOLD09 để nghiệm thu nguyên trạng workspace active hiện tại. Muốn lưu nhóm này cần phân loại tiếp thành mốc lịch sử riêng, ghim nguồn và kiểm đúng phạm vi; không nhập lẫn vào candidate hiện hành.

Đã parse 47 file Python trong tập thay đổi/untracked tại lúc kiểm, không thấy lỗi cú pháp. Không chạy test, build, SDK hoặc mô phỏng trong tác vụ rà soát này; parse không thay nghiệm thu hành vi.

## Candidate và ENDURE

49 manifest candidate giữ lại, 7.997 tham chiếu nguồn/retained object/frozen input đều khớp SHA. Runtime staging 171 file cũng khớp source gate của milestone g110. Không sửa candidate hoặc nguồn giữ lại để làm khớp kết quả.

So với snapshot ENDURE lịch sử:

- Source manifest 2.009 đường dẫn: 1.989 khớp, 18 thiếu, 2 tài liệu hiện hữu khác SHA snapshot.
- Controller ENDURE20: 5/5 khớp. Controller ENDURE27: 17/17 khớp.
- Tập stable914 của ENDURE27: 913 khớp, 1 thiếu, không có file hiện hữu lệch SHA trong tập này.
- Gói `delivery/releases/endure20-revision2/aeris-1.15.1-seq9.aeris-software` đang thiếu đường dẫn gốc; donor khớp SHA đã có trong plan. Tất cả đường dẫn thiếu nêu trên đều thuộc danh sách790.
- Hai tài liệu khác snapshot source là `README.md` và `docs/ROADMAP.md`. Giữ nguyên phiên bản hiện hữu, không tự phục hồi đè bằng tài liệu lịch sử.

Đây là kiểm snapshot và đường dẫn hiện tại, không phải kết luận ENDURE đạt, source gốc hiện diện liên tục, hay đã khắc phục sự cố. Không sửa receipt, trust, controller, campaign hoặc dữ liệu ENDURE. Nguyên nhân mất file chưa được xác định; mẫu lặp nội dung không đủ để kết luận ai hoặc công cụ nào đã xóa.

## Bước thực hiện sau khi được giao khôi phục

1. Dùng đúng Plan02; đo lại dung lượng và kiểm HEAD/index, target vẫn thiếu, donor vẫn khớp SHA ngay trước khi ghi.
2. Tạo độc quyền, không ghi đè file xuất hiện lại, không nối hardlink tùy tiện vào nguồn bảo vệ. Kiểm byte/SHA, mode thích hợp và ghi bền sau mỗi file. File Git còn kiểm blob/mode của HEAD.
3. Giữ tất cả gói gốc và hồ sơ sự cố. Không xóa file, không trả quota, không archive/reset journal, không đổi guard hoặc khởi động runtime.
4. Kiểm lại manifest sau phục hồi, nhất là signed9, source/candidate và các đường dẫn ENDURE. Chỉ sau đó mới phân loại những thay đổi code tồn đọng để xem xét lưu Git riêng; không commit các đường dẫn mất thành xóa.

**Tác vụ hiện tại chỉ chuẩn bị. Chưa có file đích nào được ghi.** Kiểm cuối xác nhận HEAD, tập288 file Git thiếu và byte của các file sửa/untracked có sẵn giữ nguyên; index không có thay đổi staged. Chỉ tạo công cụ và hồ sơ rà soát mới. Dung lượng cuối lúc kiểm khoảng19,8GiB, không phải admission cho Android.

## Chứng cứ

- `inventory01.json`: snapshot Git, manifest và phạm vi kiểm.
- `remaining-changes02.json`: phân loại phần tồn đọng, tách công cụ kiểm mới.
- `restoration-plan02.json` / `.csv`: nguồn khôi phục đã xác minh cho790 target.
- `endure-check01.json`: so sánh snapshot ENDURE chỉ đọc.
- `candidate-check01.json`: candidate giữ lại và source gate171.
- `final-check01.json`: kiểm donor, target absence, HEAD/index và giới hạn tác vụ.

Các file chứng cứ nằm tại `evidence/workspace-review07/`. Không tạo project copy hoặc scratch ngoài repo, không dùng Docker, không commit/push trong tác vụ này.
