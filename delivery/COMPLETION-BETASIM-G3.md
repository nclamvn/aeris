# G3: vòng đời gián đoạn, journal OPEN và AP reboot

Ngày 07/11/2026. **Hoàn tất code/mock trong bản cô lập. Chưa nghiệm thu Android–SITL hoặc beta ổn định.**

Đã nối thành một pipeline: gián đoạn dự kiến → quan sát tác động gốc → thu hồi quyền → lưu review gián đoạn → đóng capture/tiến trình → SDK exit 0 → kiểm chứng lạnh → chốt ledger/escrow. Đóng tiến trình không đồng nghĩa nghiệm thu nhiệm vụ. Lỗi kiểm chứng giữ nguyên bằng chứng, đánh dấu ledger lỗi và chặn chuyển bước.

| Phạm vi | Hành vi đã triển khai | Giới hạn |
|---|---|---|
| Mất link, reboot AP, restart native dự kiến | Đối chiếu CRC, context/nonce, WAL và review accepted=false; không dùng seal hoàn thành bay | Tác động và actor trong kiểm là mô phỏng |
| Journal mất producer | Ràng buộc UID, boot kernel, PID/start ticks, khóa ghi, byte gốc và registry head/counters; chỉ EMPTY đã commit RECOVER_UNUSED mới được mở producer kế tiếp | USED/pending/partial giữ UNKNOWN, chặn tiếp tục, không archive/reset hay khôi phục quyền |
| AP mới sau reboot | Vai trò quan sát riêng, run/boot khác, CRC heartbeat/position và boot clock mới; kiểm không có ingress/Activity hoặc MAVLink TX của ứng dụng | Không cấp quyền, không chứng minh trạng thái mặt đất, lưu EEPROM hay hoàn thành bay |
| Capture và đóng luồng | Giữ đủ frame, servo kế tiếp chưa nhận, fsync trước sensor; backend drain trước khi dừng AP; đối chiếu clock host–guest đúng miền | Timing và hiệu suất host thực chưa kiểm |
| Đóng AP/clock | Kiểm footer gốc, EOF, terminal SHA, drain và lỗi console; chỉ chấp nhận clock kết thúc tự nhiên 0 hoặc SIGTERM do supervisor có bằng chứng | SDK vẫn bắt buộc exit 0; không nới guard |
| Ngân sách và chuyển bước | Giữ chung ledger/escrow; kiểm lạnh nặng chạy sau khi actor/SDK đã đóng; phân giải kế hoạch ngoài vòng physics | Chuyển được điều kiện đầu vào G4 trong mock, chưa có nghiệm thu G4 |

Bộ kiểm cuối đạt **255 kiểm theo test framework: 78 G3 và 177 hồi quy cũ**. QA tách vai đã thực hiện thêm tám nhóm kiểm đối kháng; không còn P1 trong phần semantics được rà soát. Số kiểm không phải số chuyến bay hay tỷ lệ hoàn thiện sản phẩm.

Các parser và bộ kiểm lạnh chạy trên byte theo định dạng gốc, gồm raw frame/model, WAL, CRC, clock, TAR/registry và native DTO/ACK. Actor, SDK và tác động lỗi là mock. Kiểm ledger dùng logic ghi/khóa/fsync thật nhưng đầu vào dung lượng được mô phỏng; 16 bước tiền nhiệm là fixture schema được ghi rõ, bốn vai trò G3 đi qua bộ kiểm lạnh thật và G4 chỉ được kiểm claim quota. Không coi đây là nghiệm thu G0–G2 hoặc 21 hành trình sản phẩm.

Đã chốt 182 file runtime, 317 pin nguồn và fingerprint toàn bộ 210 file của phần triển khai. Kiểm lại 68.626 đường dẫn bảo vệ: không có sai lệch mới; 456 pin bên ngoài và nguồn candidate gốc không drift. Hai khác biệt README/ROADMAP có từ trước được giữ và công khai trong hồ sơ. Giữ nguyên source/candidate cũ và lịch sử ENDURE; không tạo AVD, build APK/helper, ký hoặc chạy Android/SITL. Các thư mục kiểm tạm đã tự dọn, cache Python phát sinh của G3 đã dọn; không tạo bản sao toàn dự án ngoài repo.

Giữ HostHealth 100 ms, writer/UI 200 ms, freshness 250 ms, speedup 1, catch-up 500 ms, mọi giới hạn actor/native/registry/request, artifact 32 MiB, metadata 100 MiB, export 192 MiB, sàn đĩa 10 GiB cùng dự phòng và guard nguồn. Không tự archive, xóa bằng chứng, retry hay hoàn lại counter.

Phần cần kiểm thật sau này: biên dịch và ràng buộc helper Java/DEX, xác minh khóa/process/commit trên đúng emulator, qualification SDK, lượt Android–SITL ngắn rồi mới xét tích hợp 10 phút. Hiện thiếu android.jar/d8 và không có quyền chạy các bước đó trong nhiệm vụ này. Dự toán admission toàn chiến dịch còn từ chối dung lượng; không hạ guard để vượt cổng.

Nguồn và hướng dẫn: `planning/betasimrc02/g3/HANDOFF.md`.
Tái kiểm: `python3 -B planning/betasimrc02/g3/verify.py`.
Bộ hồ sơ: `evidence/betasim-g3/completion01.json`, `verification03/report.json`, `source-gate04.json`, `final-source-readback01.json`, `preservation-after02.json`, `qa/FINAL-REVIEW.md`.
Các kết quả FAIL và bản sửa lỗi fixture trước đó vẫn được giữ, không viết lại thành PASS.
