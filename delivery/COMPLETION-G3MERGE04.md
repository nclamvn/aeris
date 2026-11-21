# G3MERGE04: ghép candidate 40 MiB và kiểm Android thực

Ngày 09/11/2026, theo ngày hiển thị của client.

**Đã ghép, đóng gói và kiểm cài mới trên emulator. Chưa đạt qualification Android–SITL hoặc beta.** Lượt thực dừng đúng guard freshness 250 ms trước Activity; không mở SDK qualification, G1 hay SITL sau lỗi.

## Phần đã hoàn tất

- Trần artifact hiện hành của campaign mới là 40 MiB; dự phòng phiên bản vẫn 6 MiB. Metadata 100 MiB, HostHealth 100 ms, writer/UI 200 ms, freshness 250 ms, sàn đĩa 10 GiB và các dự phòng khác giữ nguyên. Speedup 1, bù nhịp 500 ms, đủ frame và fsync trước sensor không đổi.
- Candidate cô lập mới: `e27b36a804c4dd81823a4ca6dad4ca6f553049540e26436beee40bd37b812078`, ở `evidence/nativejournal17/candidates/`. Có 182 file runtime, 318 pin nguồn sản phẩm. APK development cũ được dùng nguyên byte; không build APK, ký mới hoặc thay candidate cũ.
- `android.py` chỉ nhận đúng ba sửa token đã replay, SHA256 `7b03ee78af2dca044b9f63c6f5b9fcaeda7d82283ab4bbdc9c0a8e23d15f60df`.
- 16 kiểm entry, 11 kiểm runtime và 20 kiểm QA độc lập đạt. Contractor chạy lại tập 27 kiểm entry/runtime; không cộng lượt chạy lại thành test mới. Bộ đọc nguồn thật kiểm đủ 8 input; command replay dùng code mới, đường dẫn ADB thực theo spec và fixture OS được khai báo, không coi mock là Android acceptance.
- Sửa điều phối admission theo đúng role/slot chưa dùng. Role tiếp theo không còn luôn preview lại slot cài đặt đã tiêu thụ; slot đã dùng vẫn bị từ chối.

Artifact thực của đủ 11 pool: 27.852.800 byte. Cộng dự phòng 6.291.456 byte thành 34.144.256 byte, dưới trần 41.943.040 byte. Không xóa hoặc miễn tính pool cũ để vừa quota.

## Kết quả Android thực, slot m2801

Root chạy một lần, exit 1 sau 167,906 giây. Profile mới ở `.local/betaintegrated01/betasim-g3-merge`; không dùng lại profile/slot lỗi cũ.

QA đọc lại 56 lệnh thật: toàn bộ exit 0, capture đầy đủ, stderr rỗng; kiểm SHA của 168 tham chiếu payload và 80 dòng tham chiếu trong proof. APK đã được cài với SHA đã pin, registry khởi tạo đúng. Hai bản private TAR 4.096 byte khớp nhau, replay cùng registry head, không có journal/pending hoặc quyền operator tự khôi phục.

Điểm dừng là `FRESH_INSTALL_PRE_ACTIVITY_FRESHNESS_250MS`:

| Mốc tính từ lúc kết thúc lấy TAR | Thời gian |
|---|---:|
| Hạn freshness | 250,000 ms |
| Kết thúc lệnh cold-after | 161,836 ms |
| Kết thúc lệnh boot-after | 328,330 ms |
| Đã quá hạn trước ghi proof và live_check cuối | 78,330 ms |

Hai capture sau TAR riêng đã chiếm 251,170 ms; phần khoảng cách còn lại là 77,159 ms chưa phân đoạn nguyên nhân. Trace đủ chứng minh hạn đã hết trước ghi proof, nhưng chưa chứng minh riêng chi phí fsync, lập lịch, GIL hoặc CPU của ADB. Không quy lỗi chung cho tải host khi chưa có đo tương ứng.

Ranh giới luồng còn sai: `run_owned(..., open_activity=False)` vẫn gọi `runner.before_activity()`, tạo permit Activity không được tiêu thụ trong bước cài nguội. Bước này không mở Activity nhưng đang chịu deadline của permit mở Activity. Không sửa hoặc thử lại candidate trong chính slot lỗi.

SDK/emulator đã được dừng sau lỗi; PID root 5362, Guardian 5722, emulator 5864 không còn, cổng 5582/5583 không còn listener. `SDKExit=0` thuộc `FAILED_DISPOSAL_NOT_NORMAL`, `forcedDisposal=true`, `durablyDrained=false`; Guardian process exit 1. Đây không phải đóng bình thường hay nghiệm thu. Activity, AP và lệnh bay đều chưa chạy.

## Admission sau lượt lỗi

Nguồn AC 100%, đĩa khoảng 52 GiB; không bị chặn bởi đĩa hay trần artifact 40 MiB. Dự toán chỉ đọc cho role SDK kế tiếp, bao gồm metadata thực, toàn bộ phần tương lai và phần dự phòng diagnostic còn lại, là 105.017.344 byte so với trần 104.857.600 byte: vượt 159.744 byte (156 KiB). Giữ nguyên từ chối, không nâng metadata, bỏ dự phòng hoặc xóa hồ sơ. Slot SDK kế tiếp chưa được mở và cũng chưa có predecessor cài mới đóng hợp lệ.

## Bảo toàn và bàn giao

- 206 file nguồn đóng băng của G3READER/G3COMMAND và 76 file của hai slot m2601/m2701 không đổi SHA/membership. Slot m2801 mới giữ đủ 46 file, có fingerprint riêng; không archive, reset hoặc retry.
- Kiểm lịch sử cuối: 68.626 đường dẫn, 68.623 khớp; vẫn đúng một cache lịch sử thiếu và hai khác biệt README/ROADMAP đã ghi nhận. Không có sai lệch bất ngờ, lỗi manifest/link/candidate mới. 53 manifest candidate/10.554 tham chiếu được đối chiếu. Checker gốc vẫn FAIL; companion chỉ kết luận `STABLE_KNOWN_GAP_ONLY`, không xóa khoảng trống lịch sử hay tuyên bố đường dẫn hiện diện liên tục.
- Không sửa lịch sử ENDURE, source/candidate cũ, quyền operator hay guard. Không có nghiệm thu bay, 10 phút hoặc 24 giờ trong task này.
- Chỉ dọn fixture mock tạm do test tạo. Không có bản sao toàn dự án, cài dependency, Docker build hoặc dữ liệu thử bị xóa. Không commit/push trong task.

Hồ sơ chính:

1. `planning/betasimrc02/g3merge/TIP-ADR.md`: kiến trúc, ngân sách và giới hạn vòng thử.
2. `evidence/betasim-g3-reader/merge04/artifact40-authorization01.json`: quyền tăng riêng artifact, không phải chữ ký phần mềm.
3. `merge04/qa/packaging-gate01.json`, `qa/verification01.json`: seal source/replay, không cấp quyền execution.
4. `merge04/candidate-publication01.json`, `packaging-preview01.json`: đóng gói, dự toán và CAS reuse.
5. `evidence/betarc01/m2801/`: raw command, proof cài đặt, lỗi và closure gốc.
6. `merge04/qa/post-run01.json`: QA độc lập dữ liệu Android thực, SHA256 `dfe2c844004abbadb4b4fab3bb1e419c31c0d34d3ba463e5eb83f97a326d9ba8`.
7. `merge04/final-readback01.json`: fingerprint bảo toàn/slot mới và admission cuối, SHA256 `444b2322e0551b7165b798336189183e3f098abc9c166da55b6abfe838351f02`.
8. `evidence/betasim-g3-gate/check-20261108T214205138670Z/result.json`: kiểm bảo toàn cuối, SHA256 `316b0e2a28068ac0ea7ce98a45209de65c95469f003e9818f49c56c5f035d92a`.

## Bước tiếp theo có giới hạn

Tách kết thúc cài nguội/genesis khỏi permit mở Activity. Permit 250 ms chỉ được tạo ngay trước dispatch Activity thật, với phép kiểm cuối đồng bộ có bằng chứng và không đưa toàn bộ TAR replay vào đường deadline. Không dời timestamp cho vừa hạn, bỏ kiểm trạng thái hoặc nới 250 ms.

Đồng thời đối chiếu ngân sách metadata còn lại với ledger/vòng đời writer đã đóng, giữ mọi byte lịch sử và dự phòng bắt buộc; nếu vẫn vượt thì báo từ chối thật. Mock phải bao phủ `open_activity=False`, hai lệnh post-TAR có độ trễ như trace thực, pending/producer/boot thay đổi và từ chối dispatch quá hạn. Chỉ sau đó mới đóng một candidate/slot mới, qualification hai cold boot exit 0 bình thường, G1 native rồi SITL ngắn. Không thêm tính năng mới hoặc tự nối tiếp vòng thử thất bại hiện tại.
