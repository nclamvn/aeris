# Hoàn tất khôi phục 790 đường dẫn theo Plan02

Ngày 07/11/2026. **Đã khôi phục đủ790/790 bằng đúng byte khớp SHA gốc, không ghi đè file đang có.** Không chạy Android, SITL, build/ký APK, campaign hoặc thao tác phục hồi journal g110.

## Phạm vi được cho phép

Người dùng cho phép khôi phục đúng790 đích của `evidence/workspace-review07/restoration-plan02.json`, SHA256:

`e3c554d476ade18d16f700a2724889d6f47de06262bea01052b404bf957ef6e2`

Plan và các bản ghi chuẩn bị được giữ nguyên byte. Quyền thực thi mới được ghi riêng trong `restore790-attempt01/authorization.json`, không sửa ngược Plan hoặc báo cáo lịch sử. Ngoại lệ duy nhất đối với đóng băng là phục hồi các đường dẫn đang thiếu trong danh sách đã duyệt, không thay nội dung một file hiện hữu.

## Thực hiện

- Đo lại disk/HEAD/index và kiểm lại mọi nguồn trước khi ghi; đủ sàn10GiB cùng dung lượng còn phải khôi phục và dự phòng256MiB.
- 361 đích lấy từ Git blob, kiểm Git SHA-1, SHA-256 và số byte. 429 đích lấy từ file hiện hữu, kiểm SHA-256 và số byte. Không sinh lại fixture hoặc thay bằng dữ liệu mới.
- Mỗi đích dùng một inode mới, ghi qua file tạm độc quyền cùng thư mục, fsync, đặt mode rồi công bố bằng thao tác không thay thế đích. Nếu đích xuất hiện thì phải kiểm đúng byte và giữ nguyên hoặc dừng khi xung đột. Không nối hardlink từ donor vào dữ liệu bảo vệ.
- Kiểm đọc lại từng file và lưu receipt bền vững sau mỗi đích. Không xóa hoặc thay gói nguồn; không giả mtime cũ hay suy ra các đường dẫn đã hiện diện liên tục.

Kết quả: **790 file được khôi phục, 0 file bị ghi đè, 0 file cần bỏ qua do đã xuất hiện lại.** Tổng byte theo đường dẫn805.047.565, khoảng768MiB. Mode theo Git/Plan hoặc nguồn đã ghi trong Plan; các đích dùng Git object ngoài tracked tree và không có mode riêng dùng0644. Mọi target được kiểm lại SHA, size, mode và nlink1; donor file và target có inode độc lập. Không còn file tạm của tác vụ.

8 kiểm an toàn trên fixture host đã đạt trước khi thao tác thật, gồm nguồn sai, đích có sẵn, đích xuất hiện trong lúc ghi, symlink/traversal và lỗi sau công bố. Đây không phải kiểm Android hay chứng nhận tính năng bay.

## Toàn vẹn sau phục hồi

| Phạm vi | Kết quả |
|---|---|
|790 đích của Plan02|790 khớp SHA/size/mode; không ghi đè|
|25 manifest bảo vệ|SHA manifest nguyên vẹn|
|68.626 đường dẫn bảo vệ|Không còn đường dẫn thiếu;68.624 nội dung khớp SHA lịch sử|
|Hai nội dung khác snapshot|README.md và docs/ROADMAP.md, không thuộc790 đích; giữ nguyên|
|30 symlink có sẵn trong tập file|Nội dung đích được hash riêng và khớp; không tạo hoặc đổi symlink|
|82 symlink có target string được ghim|Đều khớp target string|
|49 candidate giữ lại|9.647 tham chiếu/object được kiểm, không lỗi|
|Runtime staging hiện hành|171 file khớp source gate; closed contract giữ nguyên|
|Git|HEAD vẫnb02220b; không staged, không còn tracked path bị thiếu|

Không tuyên bố toàn bộ68.626 file khớp vô điều kiện: hai tài liệu hiện hữu đã khác snapshot lịch sử trước tác vụ và không được ghi đè. Với các symlink cũ không có target string được manifest ghim, chỉ xác nhận payload SHA và sự hiện diện của symlink trước phục hồi, không suy ra lịch sử target string.

Receipt đầu `protected-integrity.json` tách30 symlink ra trước khi hash và đặt chúng vào danh sách chưa phân loại `unexpectedFileAliases`. `symlink-content-verification.json` kiểm payload, sự hiện diện trước tác vụ và các target string có nguồn. `final-verification02.json` tổng hợp kết quả này. Các receipt đầu được giữ nguyên, không sửa để che khác biệt.

## ENDURE và guard

- Source snapshot ENDURE20:2.007/2.009 nội dung khớp,0 thiếu; hai khác biệt là README/ROADMAP nêu trên.
- Controller ENDURE20:5/5 khớp. Controller ENDURE27:17/17 khớp.
- Tập stable914 của ENDURE27: **914/914 khớp,0 thiếu,0 lệch SHA**.
- Đã phục hồi gói signed9 tại `delivery/releases/endure20-revision2/aeris-1.15.1-seq9.aeris-software` đúng SHA `089c47ee97302213ab5a93bf3bc9293212cb0b07eec1300ad8182cd1390cdbc0`. Không ký mới, không sửa byte gói, trust hoặc selection.
- HostHealth100ms, writer/UI200ms, freshness250ms, artifact24MiB, metadata100MiB, sàn disk10GiB và các guard khác giữ nguyên. Dung lượng lúc kiểm cuối khoảng17,8GiB; không dùng số này làm admission cho runtime.
- Nguyên bản g110/m2405 và producer được replay chỉ đọc, giữ đúng hash. Journal g110 vẫn OPEN,0 record; không thực thi cơ chế đóng/phục hồi, archive, reset hoặc cấp quyền.

Đây là nghiệm thu phục hồi file, không phải PASS ENDURE24h, G1, SITL hoặc Beta. Không sửa receipt lịch sử; không cộng khoảng chạy hoặc tuyên bố đường dẫn gốc hiện diện liên tục qua các lần mất/phục hồi.

## Phần còn lại

18 file sửa và119 file untracked tồn đọng trước cuộc rà soát được giữ nguyên byte, không tự commit, xóa hoặc revert. Tác vụ này chỉ bổ sung công cụ và hồ sơ phục hồi mới. Nguyên nhân các đường dẫn bị mất vẫn chưa xác định; không quy kết tác nhân từ mẫu nội dung trùng nhau.

Không có commit/push trong tác vụ phục hồi này. Các file tracked vừa khôi phục đúng byte/mode Git nên tự hết trạng thái deleted, không tạo thay đổi xóa hoặc thay đổi source trong Git.

## Hồ sơ sự cố và nghiệm thu

Thư mục: `evidence/workspace-review07/restore790-attempt01/`.

- `authorization.json`, `preflight.json`: quyền, Plan SHA và kiểm trước ghi.
- `rows.jsonl`:790 receipt theo từng đường dẫn.
- `result.json`: kết quả thực thi, HEAD/index không thay đổi.
- `targets-verification.json`: đọc lại từng đích độc lập.
- `protected-integrity.json`, `symlink-content-verification.json`: toàn bộ tập bảo vệ và giới hạn symlink.
- `candidate-integrity.json`, `endure-integrity.json`: candidate và snapshot ENDURE.
- `git-and-workspace.json`: trạng thái Git và byte phần tồn đọng.
- `g110-and-guard-integrity.json`: replay nguyên bản, closed source contract và guard.
- `final-verification02.json`: kết quả tổng hợp cuối.

Không tạo bản sao project, không dùng Docker, không giữ scratch bên ngoài repo. Các file tạm do kiểm an toàn và phục hồi tạo ra đã được thu hồi.
