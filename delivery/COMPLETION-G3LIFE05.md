# G3LIFE05: cài nguội và vòng đời metadata

Ngày 09/11/2026. **PARTIAL: cài nguội đã đạt trên Android/emulator; chưa đạt qualification SDK đầy đủ, G1 hoặc Android–SITL.**

## Kết quả đã chứng minh

Candidate cô lập: `730bef54185cae767769f4fc02980547224ac4f706f85261e9623e9be77ce177`. Runtime 182 file, 322 pin đầu vào; dùng nguyên APK development đã kiểm, không build hoặc ký APK mới. Các candidate/nguồn cũ và ENDURE không sửa.

Luồng `open_activity=False` hiện kết thúc bằng genesis nguội có kiểm chứng, không gọi `before_activity`, không tạo permit hoặc khai báo Activity ready. Consumer kiểm đúng schema bảy trường và đọc lại các lệnh gốc, TAR, registry, candidate/profile/boot/attempt qua bộ derive thật. Nhánh mở Activity giữ nguyên permit một lần và freshness 250 ms; ca trễ 328,329541 ms vẫn bị từ chối. Không dời timestamp để vừa hạn.

Metadata của các diagnostic đã đóng được xử lý theo vòng đời: giữ nguyên toàn bộ byte, membership/checksum và trần cũ; chỉ kết thúc phần dự phòng chưa dùng khi kiểm chứng producer đã mất và graph chạy mới không còn gọi writer cũ. Helper mới vẫn chạy checker/classifier lịch sử gốc trong child sạch trước mỗi role; không dùng báo cáo PASS lưu sẵn. Vùng diagnostic mới có trần vật lý cưỡng chế 1 MiB, ghi exclusive, khóa, fsync và kiểm trước mỗi lần ghi. Không hoàn quota từ escrow lỗi m2801.

Trước đóng gói, tổng metadata thực + tương lai + dự phòng là 104.321.024/104.857.600 byte, còn 536.576 byte. Artifact thực sau đóng gói 28.332.032 byte; cộng dự phòng 6.291.456 byte thành 34.623.488 byte, dưới trần 41.943.040 byte. Giữ metadata 100 MiB, artifact 40 MiB, dự phòng 6 MiB, HostHealth 100 ms, writer/UI 200 ms, freshness 250 ms, sàn đĩa và mọi guard nguồn/physics/frame/fsync.

## Kiểm đã chạy

- Entry: 25 kiểm, gồm 16 entry và 9 kiểm toàn adapter; bộ đọc nguồn thật kiểm đủ 8 input không mock.
- Runtime/lifecycle: 8 kiểm, gồm escrow thật, chuyển phần quota còn lại, từ chối active/order/tamper, quota vật lý và bảo toàn lỗi gốc khi output chẩn đoán lớn.
- Contractor chạy lại tập 33 kiểm kết hợp, exit 0 trong 2,947 giây. Không cộng lượt chạy lại thành test độc lập mới.
- QA độc lập: 12 kiểm. Consumer dương sử dụng derive/genesis thật đọc 32 lệnh/TAR/profile/boot/authorization từ fixture; không giả kết quả genesis. OS/guest/profile/namespace của mock được khai báo; đây không phải Android acceptance.
- Helper lịch sử đã chạy thật trước và sau runtime; kiểm đúng nguồn cũ trong child, raw checker và các khoảng trống lịch sử còn nguyên.

## Android thực trong emulator

| Cổng | Kết quả |
|---|---|
| m3001: cài nguội | PASS trong phạm vi cold genesis, root exit 0 sau 119,070 giây |
| m3001: đóng SDK/Guardian | Exit 0 bình thường, không forced disposal, durable drain hợp lệ |
| m3001: ledger/escrow | Ledger đóng; escrow commit bước 1, không còn active owner |
| m3002: cold boot và persistence | Raw SDK/persistence kiểm đạt; hai mẫu cách nhau 30 giây, TAR giữ đúng genesis |
| m3002: đóng SDK/Guardian vật lý | Exit 0 bình thường, raw closure hợp lệ |
| m3002: kết thúc owner | FAIL khi lưu diagnostic đóng; ledger vẫn OPEN, escrow active m3002 |
| Cold boot thứ hai, G1, SITL ngắn, tích hợp 10 phút | NOT RUN vì cổng trước chưa đạt |

QA sau chạy kiểm 40 receipt của m3001 và 24 receipt của m3002. m3001 có một lệnh `adb root` exit 1 do đường transport không chắc chắn đã đóng; giữ nguyên stdout/stderr/lỗi gốc, sau đó chỉ đọc wait/UID 0 và cùng boot để xác minh, không gửi lại lệnh root. 39 lệnh còn lại exit 0. Bộ genesis đọc lại 32 lệnh thuộc luồng cài đặt. m3002 có 24 lệnh exit 0, capture đầy đủ, stderr rỗng. Không làm phẳng lệnh nonzero thành thành công.

Không mở Activity/AP hoặc gửi lệnh bay. Không dùng SDK exit 0 riêng lẻ để nghiệm thu owner m3002. Sau lỗi không mở slot khác, retry, archive/reset hoặc hoàn quota. Các PID root/Guardian/emulator của cả hai lượt đã mất; cổng 5582/5583 không còn listener.

## Nguyên nhân chặn hiện tại

`METADATA_CLOSURE_RESERVE_EXHAUSTED:closure` phát sinh tại `darwin_disk11.flush`, sau khi SDK đã đóng bình thường và đã có proof persistence.

| Quỹ | Ban đầu | Sau m3001 | Sau m3002 lỗi |
|---|---:|---:|---:|
| CLOSURE tổng | 1.048.576 | 843.776 | 679.936 byte |
| Nhóm closure | 229.376 | 102.400 | 24.576 byte |
| Nhóm Guardian | 139.264 | 73.728 | 4.096 byte |

m3001 đã dùng 126.976 byte của nhóm closure cho diagnostic IPC server/client, host-disk, writer trace và terminal. m3002 thừa kế phần còn lại; trước lần ghi disk trace lỗi chỉ còn 36 KiB. Kích thước chính xác của lần ghi thất bại không được lưu, nên không suy đoán; source giới hạn file disk trace ở 64 KiB. Sau đó 12 KiB nữa được dùng cho hồ sơ lỗi. CLOSURE tổng còn 664 KiB nhưng nhóm con đã cạn.

Đây là lỗi ownership/vòng đời: pipeline đang dùng quỹ đóng khẩn cấp cho cả đóng bình thường và truyền phần đã cạn sang role sau. Guardian cũng chỉ còn 4 KiB; sửa riêng disk trace hoặc tăng một bucket sẽ không giải quyết toàn pipeline. Không phải lỗi freshness cũ, thiếu đĩa, sai persistence hoặc SDK shutdown -6.

Ledger m3002 vẫn OPEN và escrow active; `failed=null` trong local ledger không đủ để xem là thành công. Terminal owner ghi FAILED, root exit 1 và escrow chưa commit phải được ưu tiên. Các lỗi cleanup phụ (flush trùng, monitor disposition) được giữ trong terminal, không che lỗi quota gốc.

## Bảo toàn

Đối chiếu 404 file nguồn cũ và 122 file của m2601/m2701/m2801: không đổi SHA/membership. Hai slot mới được giữ đầy đủ và có fingerprint. Diagnostic cũ vẫn đúng seal, vẫn tính byte thực; không viết thêm vào các cây đã đóng.

Kiểm lịch sử cuối vẫn `INCOMPLETE_KNOWN_GAP` / `STABLE_KNOWN_GAP_ONLY`: một cache lịch sử thiếu và hai khác biệt tài liệu đã biết, không có delta mới. Không sửa lịch sử ENDURE hoặc tuyên bố đường dẫn đã hiện diện liên tục. Source integrity lịch sử không thay qualification của candidate mới.

Không có bản sao toàn dự án, cài dependency, Docker build, APK build/signing hoặc commit/push. Chỉ dọn fixture mock tạm do kiểm thử tạo; không xóa dữ liệu/bằng chứng của người dùng.

## Quyết định kiến trúc tiếp theo

Cần sửa một ranh giới chung ở MetadataBudget, thay vì vá từng hàm flush: `LIVE → NORMAL_DRAIN → CLOSED`, hoặc khi lỗi thì `FAILURE_DRAIN`.

Normal drain chỉ được cấp bằng capability gắn nguồn/role/PID sau khi đã thu hồi và drain toàn bộ ingress/writer. Ghi đóng bình thường dùng các owner bình thường hiện có; diagnostic đóng có đường dẫn cố định dùng pool lifecycle hiện có với đúng giới hạn file. Không nhận owner tùy ý từ caller, không mượn hoặc tăng quota. Khi lỗi phải thu hồi capability trước, dừng normal IO và dùng nguyên các quỹ CLOSING để giữ bằng chứng; không rollback byte đã ghi, không reset/hoàn escrow lỗi hay flush lại file đã durable.

Phải chứng minh tổng byte thực, phần owner tương lai và quỹ khẩn cấp không vượt 100 MiB, qua mock đủ 21 role và fault injection ở từng ranh giới đóng. Không âm thầm nạp lại quỹ closure cho mỗi role; cũng không lấy dự toán một owner đang hoạt động để tuyên bố đủ ngân sách cả chiến dịch. Normal SDK exit 0 chỉ là một điều kiện, không tự cấp capability hoặc commit escrow.

Thiết kế này đã được xác định nhưng **chưa triển khai trong candidate 730bef**. Lượt thực đã chạm điểm dừng có giới hạn của TIP; không tạo vòng candidate/slot nối tiếp để che lỗi. Chỉ kiểm Android–SITL tiếp khi contract ownership mới, mock và admission đủ bằng chứng.

## Hồ sơ

- `planning/betasimrc02/g3life/TIP-ADR.md`, `derivation01.json`: phạm vi và derivation hữu hạn.
- `evidence/betasim-g3-life/closed-diagnostics01.json`: seal writer đã đóng; SHA256 `7808a1047caa0ea07da5028253c35d5375f840792d6ee5b82a601e7a7a3b9330`.
- `qa/packaging-gate01.json`: seal source/replay, SHA256 `40a8b2bded4362341da3e48b7c7d0d2ec8b9ec99165e86e804b2515c3fbe20b8`.
- `fresh-install-readback01.json`: đối chiếu raw genesis, normal closure, ledger và escrow bước 1.
- `evidence/betarc01/m3001/`, `m3002/`: raw proof, lệnh, failure và closure gốc.
- `qa/post-run01.json`: QA độc lập sau chạy, SHA256 `a07d86cb5a9973d5d4ba88066faf53f2d5ba78b2e60cbab0ab6185a9e9334a18`.
- `history-431960159295458/result.json`: kiểm lịch sử cuối, SHA256 `ae97548d7b14a6a2673f4e319c5e860046f164b942293edac5e6a7274cd17fb8`.
- `final-readback01.json`: fingerprint nguồn, slot, actor closure, guard và lý do từ chối bước sau.

**Trạng thái sản phẩm: NOT READY cho beta/G1/SITL. Giá trị đã đạt: cài nguội kết thúc hợp lệ trên Android, chuyển quota sau normal close được kiểm thật, và xác định được điểm sai kiến trúc của ngân sách đóng bằng dữ liệu gốc.**
