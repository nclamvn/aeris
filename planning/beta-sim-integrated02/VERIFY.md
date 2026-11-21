# BETA-SIM G0–G4 · Hiện trạng triển khai

Trạng thái hiện tại: **NOT READY**. G0 đã đạt trong phạm vi nguồn/ngân sách/inspect và mock được kê khai. Hai lượt thực dừng tại bootstrap; bản cuối đã mở Guardian/emulator rồi bị guard single-writer chặn. Chưa đạt G1 và chưa chạy G2–G4. Đã hết hai vòng sửa đã chốt; không mở thêm slot. Xem delivery/COMPLETION-BETA-SIM-INTEGRATED02.md và completion.json.

Các số đo và trạng thái ngân sách dưới đây ghi nhận giai đoạn trước quyết định. Kết quả cập nhật nằm tại budget-authorized.json, lifecycle-proof.json và ingress-qualification.json. Báo cáo cuối phải đối chiếu cùng SHA mới.

| Cổng | Kết quả hiện có | Còn phải đạt |
| --- | --- | --- |
| G0 | Kiểm nguồn A9, khôi phục 57 đường dẫn đúng SHA, đối chiếu 13.583 đường dẫn baseline và tính ngân sách toàn mốc | Chốt phạm vi và quỹ toàn mốc, niêm phong một bộ APK–host–profile mới |
| G1 | Đo Inventory, cold cut, kiểm nguồn và tái xác minh trên filesystem thật. Bản prepare/consume qua 15 ca sai lệch và một giao dịch tích hợp mock từ nhận quyền tới đóng escrow/kiểm bước kế | Kiểm cùng code trong candidate mới qua launcher và đường commit thật. Timeout cũ chưa tái hiện nguyên giao dịch |
| G2 | Dependency runtime đã kiểm và APK nguyên gốc đã phục hồi đường dẫn | Cài mới, hai cold boot, native journey, persistence và SAF trên Android |
| G3 | Kế hoạch dùng cùng bộ cài, lượt ngắn trước 10 phút tích hợp | AUTO SITL với video/payload, đủ frame và hồ sơ review cùng phiên |
| G4 | Tiêu chí mất link, AP reboot, restart và receiver nằm trong dự toán corpus | Fault thực, thu hồi quyền, phục hồi hồ sơ và gói bàn giao được kiểm lại |

## Baseline

Hai font bị thiếu trong đồ thị 486 input đã phục hồi từ Git HEAD, đối chiếu đúng SHA đã ghim. 54 đường dẫn lịch sử được khôi phục từ bản sao đúng SHA, không ghi đè. Một đường dẫn native.apk trong candidate R2 được khôi phục bằng liên kết tới APK bất biến đã nằm trong pool. Tổng 57 đường dẫn. Tệp ghi được sao chép độc lập; alias chỉ áp dụng byte artifact bất biến trong các pool hiện có.

Đã kiểm lại 13.583 đường dẫn của các manifest lịch sử và snapshot A7/A8/A9. Nguồn R2 có 200 mục source và 486 input, qua loader kiểm đầy đủ. Lịch sử ENDURE và các hồ sơ lỗi vẫn thuộc baseline được bảo vệ. Không suy ra các đường dẫn vừa phục hồi đã hiện diện liên tục.

## Đo và thay đổi kiến trúc

Phép đo A9 đọc nguồn thật và giữ sáu khóa gốc. Inventory và cold cut chạy nguyên hàm của gói A9. Không thay giá trị quét bằng fixture. Inventory có hạn 2 giây được gọi bằng capability đúng kiểu trên object Budget quan sát, không gọi constructor/claim hoặc ghi ledger.

Trên lượt lưu trong runtime-trace.json, inventory 751 ms, cold cut 671 ms, source epoch 35 ms và đọc lại cut 22 ms. Chưa tái hiện timeout cũ trên toàn giao dịch dưới cùng tải máy, nên chưa kết luận lỗi đã sửa.

Bản mới chuẩn bị cold cut giữa hai lần đọc namespace, rồi consume bằng kiểm lại nguồn và 20.057 mục filesystem trước commit. Consume mất 458 ms trên cùng máy. Chuẩn bị mất 2.518 ms trong giai đoạn đọc nguội. Hạn công bố vẫn là 2.000 ms. Packet gắn với Budget, PID, thread, source epoch, cut và lần tiêu thụ duy nhất. Sai lệch đốt quyền consume và từ chối.

15 ca kiểm gồm thay byte, thêm/xóa file, thay inode với cùng byte, alias ở cha/lá, đổi nguồn, clone packet, sai Budget/thread, quá hạn, tạo thành phần từ đường dẫn trước đó vắng và root chồng lặp. Giao dịch mock tích hợp gọi method đã vá từ MetadataBudget qua prepare → consume → claim → baseline → đóng ledger/escrow, sau đó đọc nguội đúng bước kế. Inventory/host của phép mock vẫn dùng adapter thử; báo cáo không nâng thành nghiệm thu candidate hay Android.

Mã source_delta.py tạo đúng hai module thay đổi từ preimage A9. Draft đã compile nhưng chưa tái sinh closed contract hoặc niêm phong candidate. Cùng tác giả xây dựng và kiểm thử.

## Ngân sách toàn mốc

Các trần hiện tại không cấp chỗ cho một bản kế nhiệm sau khi giữ đủ baseline và 5 MiB dự phòng.

- Artifact cũ 36.954.112 byte, cộng dự phòng 5.242.880 byte đã vượt trần 42.029.056 byte đúng 167.936 byte.
- Dự toán ba phiên bản, mỗi bản tối đa 52 KiB, cần trần tổng 42.356.736 byte. Thiếu 327.680 byte (320 KiB). Đây là tổng quỹ một lần cho bản đầu và hai bản sửa, không tự retry.
- Phong bì chẩn đoán mới tối đa ba lượt × 148 KiB, tổng 454.656 byte (444 KiB). Tính cả log cũ và log mới trong metadata.
- Kế hoạch 21 vai trò cần thêm 647.168 byte (632 KiB) Guardian so với số dư có thể dùng của owner gốc.
- Đĩa đáp ứng dự toán toàn chuỗi khoảng 32,78 GiB và sàn 10 GiB. Nguồn AC được quan sát ở đầu và trong lượt chuẩn bị.

Phương án corpus 15 vai trò bỏ sáu biến thể polygon/corridor lặp, vẫn có cài mới, hai cold boot, native journey, polygon, corridor, ba điểm archive kiểm chứng, mất link, AP reboot, quan sát AP mới, restart và tích hợp 600 giây. Tối đa 6 journal gồm hai dự phòng. Guardian còn dư 90.112 byte theo mô hình nguồn; metadata dự toán 105.189.376/105.906.176 byte. Đây là phương án thiết kế, runtime hiện hành còn schema 21 vai trò và chưa thực thi kế hoạch 15 vai trò.

Quyết định đã được yêu cầu một lần cho toàn mốc. Chưa áp dụng tăng trần hay mở actor.

[Đo trên runtime thật](runtime-trace.json) · [Ngân sách toàn mốc hiện hành](budget-whole.json) · [Phương án corpus 15 vai trò](bounded-plan-proposal.json) · [Giao dịch draft mock](draft-transaction.json) · [Phục hồi font](restoration.json) · [Phục hồi lịch sử](restoration54.json)


## Cập nhật triển khai sau phê duyệt

- Hợp đồng 15 vai trò đã được ghép đồng bộ vào manifest, quyền, journal/escrow, Inventory, retention và dự toán.
- Cả sáu chương trình driver được biến đổi từ byte source đã ghim và compile; đủ 15 CLI inspect chạy qua code thật, không actor/slot.
- 31 trạng thái codec và lịch journal đã kiểm bằng mô hình. Chưa thay cho archive, mất link hoặc reboot trên Android.
- 15 ca fault của prepare/consume đã đạt. Giao dịch mock thành công đã đi tới đóng escrow và xác minh đúng bước kế. Bộ ca sai lệch toàn giao dịch đang kiểm lại trên một ZIP bất biến; giữ log lượt trước, không cộng nó vào kết quả cuối.
- Quỹ toàn mốc vừa trần hiện có sau quyết định: Guardian còn 90.112 byte, campaign còn 274.432 byte trong phần owner có thể dùng. Bản đầu bị từ chối vẫn được giữ và tính đủ artifact.
