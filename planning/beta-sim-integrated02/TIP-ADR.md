# BETA-SIM tích hợp G0–G4

Đầu ra là một bộ APK–host–profile dùng chung, cài Android mới, hoàn thành hành trình khảo sát/preflight/Fly/review và SAF, bay nhiệm vụ SITL cùng video/payload 10 phút rồi kiểm mất link, AP reboot và restart.

Giữ A7/A8/A9, R1/R2, ENDURE và toàn bộ bằng chứng lỗi. Giữ trần artifact 42.029.056 byte gồm dự phòng 5 MiB, metadata 101 MiB, guard 100/200/250 ms, publication 2 giây, speedup 1/cap 500 ms, sàn đĩa 10 GiB và đầy đủ frame. Giới hạn hai vòng sửa tích hợp. Không mở slot hoặc actor trước bằng chứng G0/G1.

G0 kiểm nguyên bản dependency và lập dự toán toàn vòng đời. File thiếu có bản đúng SHA được phục hồi riêng, không ghi đè, có hồ sơ. G1 đo đường gọi thật trên cùng filesystem bằng namespace và dữ liệu bảo vệ riêng. Inventory, cold cut, claim, fsync và nguồn chạy mã production. Dữ liệu giả lập và seam thay thế phải được kê khai.

Thiết kế tách chuẩn bị đọc nguội khỏi phần commit chỉ triển khai sau khi có trace định vị. Kiểm trạng thái được chụp và tái xác minh có thứ tự dưới khóa. Quá hạn, alias, sai byte, stale nguồn, cạnh tranh hoặc gián đoạn phải từ chối. Không tăng deadline hoặc dùng fixture PASS để mở actor.

Ngân sách chốt toàn mốc theo nguồn hiện hành, ba phiên bản tối đa và log tối đa cho từng trường hợp. Nếu thiếu, hoàn tất bộ sửa/kiểm và đưa ra một dự toán tổng. Chưa đủ quyền vượt trần thì không đóng gói hoặc mở lượt vượt trần.

Các cổng G2/G3/G4 dùng candidate cùng SHA, hồ sơ đóng trước khi chuyển vai trò. G3 có lượt ngắn trước tích hợp liên tục 10 phút. Fault G4 kiểm riêng sau lượt bình thường. Bàn giao gồm APK, host, profile, hướng dẫn, checksum và receiver. Chỉ hoàn tất khi mọi cổng có bằng chứng. Tự kiểm cùng tác giả, không tuyên bố reviewer độc lập.

## Quyết định đã duyệt ngày 16/11/2026

Người dùng đã chấp thuận corpus 15 vai trò và ngân sách toàn mốc. Bản quyết định máy đọc được là authorization.json. Corpus giữ đầy đủ loại nhiệm vụ và loại lỗi, bỏ sáu biến thể polygon/corridor lặp. Không dùng kết quả cũ làm PASS cho candidate mới.

Trần artifact toàn mốc là 42.356.736 byte, trong đó giữ 5.242.880 byte dự phòng. Metadata 105.906.176 byte, Guardian 3.145.728 byte. Chẩn đoán tối đa ba phong bì 151.552 byte, tổng 454.656 byte. Tối đa ba phiên bản phần mềm, bản đầu và hai vòng sửa. Không tự chạy lại slot lỗi. Giữ nguyên 100/200/250 ms, publication 2 giây, speedup 1, cap 500 ms, fsync trước sensor và đầy đủ frame.

Kế hoạch thực thi chính thức bám manifest:

| Cổng | Đầu ra phải có |
| --- | --- |
| G0 | Byte gốc, budget toàn vòng đời, một SHA APK–host–profile, mock giao dịch và nhánh inspect thật của đủ 15 vai trò |
| G1 | Cài mới, hai SDK cold boot, native survey → preflight → Fly mock → review, persistence và SAF |
| G2 | AUTO polygon và corridor, readback nhiệm vụ, video/payload cùng phiên và review |
| G3 | Mất link, AP reboot, quan sát AP mới trong context riêng và native restart, quyền cũ bị thu hồi |
| G4 | 600 giây bay tích hợp liên tục sau lượt ngắn đạt, đóng toàn bộ actor, replay và kiểm receiver |

Các lần archive là thao tác có chỉ định trong kế hoạch, xác minh byte/counter/registry trước và sau. Journal OPEN hoặc thiếu chứng cứ phải chặn; kế hoạch không cấp quyền reset, xóa hoặc archive mặc định. Mọi receipt phát hành sau kiểm bằng chứng gốc, không chỉ dựa vào exit 0 hoặc ACK.

Bản đầu de6bd86c… đã niêm phong nhưng bị từ chối ở kiểm schema đọc escrow lịch sử, trước actor và trước slot. Giữ nguyên bản đó và tính đủ byte trong phiên bản kế nhiệm. Bản kế nhiệm hỗ trợ đọc context lịch sử 21 bước và write authority đúng manifest 15 bước. Toàn bộ kiểm phải gắn một ZIP bất biến trong cả lượt; không dựng lại source theo từng subprocess.

## Bootstrap và epoch, sau lượt thực đầu

Lượt m5301 đã commit baseline và ledger, bàn giao writer, consume audit; dừng tại Campaign.attempt trước Guardian/emulator vì kiểm đường dẫn vẫn ép candidate dạng thư mục dù bước nạp đã xác minh ZIP. Giữ nguyên m5301, registry, escrow OPEN và toàn bộ capture. Đây là một lượt lỗi, không phải cold boot hay chuyến bay đạt.

Bản sửa cuối dùng cùng bộ đọc ZIP cho Campaign và Workbench. Không đổi giới hạn record 8 KiB, hạn công bố 2 giây hoặc clock 5.400 giây. Mock mở rộng gọi Campaign.create/attempt thật sau admit thay vì chỉ dừng ở claim ledger.

Counter là giới hạn theo vai trò đang chạy: ContinuationPermit đã tạo bộ đếm mới cho mỗi slot được khai báo. WriterPermit đầu tiên lại sao chép counters của producer cũ, làm guardianRows bắt đầu ở 4.200/4.200 dù chưa tạo Guardian mới. Bản sửa thống nhất đường đầu với continuation. Bộ đếm cũ vẫn nằm nguyên trong ledger gốc và historicalCounters của lineage, gắn counterOriginLedgerSHA256; native journal/counter không bị sửa. LIMITS vẫn giữ nguyên, kiểm 4.201 bị từ chối. Mỗi slot có đúng một lần nhận quyền và có ledger riêng, không dùng epoch mới để chạy lại slot lỗi.

Ngân sách byte tách khỏi counter sự kiện: chỉ dùng remaining thật của m5301, trừ phí registry mới, giữ normal/emergency reserve còn lại. Bảy lease cũ và lease baseline chưa đóng mới được cách ly, tổng tám lease / 1.400.832 byte, không hoàn quỹ và không cấp lại quyền actor cho token cũ. Producer/controller cũ phải vắng; đọc escrow, registry và toàn bộ file gốc theo SHA dưới sáu khóa hiện hành. Không đóng giả escrow OPEN, không archive/reset hồ sơ cũ.

Các thư mục runtime-r1 và runtime-r2 ở đây là revision của milestone mới. Chúng không phải hai candidate lịch sử R1/R2 mà người dùng yêu cầu đóng băng. Base candidate lịch sử vẫn là 99a987c3… và APK 6ead6b3d… nguyên byte.
