# BETA-SIM25: một bản tích hợp, một chuỗi nghiệm thu

Ngày 11/11/2026. Phạm vi được giao: hoàn thành cả milestone, không chỉ sửa một lỗi hay tạo một slot. Contractor thiết kế và kiểm; Builder triển khai; QA kiểm độc lập. Đây là phần mềm điều khiển xác định, không thêm agent/LLM vào vòng điều khiển.

## Kết quả và cổng nghiệm thu

G0: chứng minh ngân sách cho đủ 21 bước hiện có, từ cài mới đến integrated-600; kiểm phát/đọc capsule, journal, đóng lỗi, dữ liệu thiếu/sai và gián đoạn qua đường gọi thật. Mock không cấp quyền chạy thiết bị.

G1: khóa đúng một bộ APK development, host và profile. Cài mới và hai cold boot phải cùng danh tính nguồn/candidate, khác boot UUID, đóng exit 0. Nguồn đã seal không được sửa.

G2: hành trình Android khảo sát, preflight, Fly và review; polygon/corridor ngắn đạt trước corpus ba polygon và ba corridor. Video là nguồn host được đo, camera/gimbal là mock được ghi rõ, không giả ảnh thật hoặc thực thi phần cứng từ ACK.

G3: mất link, AP reboot, quan sát AP mới và app restart. Thu hồi quyền, không tự phục hồi quyền; journal OPEN chỉ được xử lý theo chứng cứ gốc và khóa đã xác minh. Xuất/nhập và receiver phải đối chiếu byte, SHA và danh tính.

G4: chỉ sau các cổng trước mới chạy integrated-600, giữ đủ 600 giây liên tục cùng video/payload rồi đối chiếu raw, review và persistence. Không cộng khoảng ngắt thành thời gian đạt. Một lỗi thật dừng chuỗi; không tự retry hoặc mở phiên bản khác để tìm PASS.

## Nguyên nhân chặn đã xác định

CAPSULE24 đã khóa, chỉ cấp kinh phí thực thi cho bảy role. Manifest nhiệm vụ có 21 role không có nghĩa 14 role sau đã được cấp quyền. Bộ mã intent còn chấp nhận đúng 600 giây, trong khi supervisor chọn 1200 giây cho workload tích hợp 760 giây. Phải sửa hợp đồng toàn chuỗi bằng mock trước đóng gói, không đợi lỗi tại G4.

Quỹ chẩn đoán toàn cục hiện có 1.191.936/1.191.936 byte. Trần hiện hành áp dụng mọi file trong evidence/betasim-g3-life. Đổi nhãn, tạo pool khác, chuyển hoặc nén file cũ không làm trần này được giữ nguyên. Không được dùng chúng để lách admission.

Đề xuất cần quyết định riêng: một trần chẩn đoán toàn mốc 1.646.592 byte (1608 KiB), giữ nguyên mọi original tại đường dẫn cũ. Cấu thành: 1164 KiB lịch sử thực, cộng tối đa ba cohort 148 KiB (một bản đầu và hai dự phòng chỉ được dùng sau quyết định rõ ràng). Mỗi cohort: raw 128 KiB, control 16 KiB, terminal độc lập 4 KiB. Không có quỹ sửa vô hạn; quỹ này không chứng minh metadata hoặc quyền cho một lần sửa.

**Quyết định người dùng 11/11/2026:** “Cho phép quỹ toàn mốc 1608 KiB”. Quyền này chỉ đổi trần chẩn đoán toàn mốc thành 1.646.592 byte; không thay metadata/artifact, guard thời gian, nguồn hay sàn đĩa. Source mới phải ghi nhận quyền này cùng SHA của TIP sau khi chốt. Việc cấp thêm dung lượng không tự cấp quyền cho slot, actor hoặc khôi phục quyền cũ. Chỉ mở runtime sau source/mock, ngân sách cùng cut và các cổng thực tế đạt.

## Bất biến và ngân sách

Giữ nguyên source/candidate cũ, slot lỗi và ENDURE; không xóa, hoàn quỹ, sửa lịch sử hoặc tự archive. HostHealth 100 ms, writer 200 ms, freshness 250 ms, speedup 1, catchup 500 ms, đủ frame, fsync trước sensor, exit 0, nguồn và sàn đĩa 10 GiB giữ nguyên. Metadata 101 MiB; artifact 40 MiB và dự phòng 6 MiB giữ nguyên. Không ký production.

Dự phòng chẩn đoán hai cohort không chứng minh hai bản sửa có thể chạy: mỗi bản sửa còn phải có nguồn mới đã kiểm, candidate/profile/slot riêng hợp lệ, ngân sách metadata còn lại và artifact thực cùng dự phòng 6 MiB tại cùng cut. Không được hoàn khoản của owner lỗi. Milestone trước hết khóa và kiểm đúng một bản đầu; lỗi live phải giữ lại và dừng để quyết định theo nguyên nhân.

Mọi byte chẩn đoán cũ/mới vẫn phải được tính đủ trong metadata và dung lượng đĩa. Giới hạn raw 128 KiB vừa toàn cohort vừa từng role giữ nguyên: cạn quota phải lưu sự thật INCOMPLETE và dừng, không tuyên bố bảo đảm chứa mọi lỗi vô hạn. Không suy ra full campaign funding từ một kết quả source-only hoặc test xanh.

Phân loại rõ: source, mock và census chuẩn bị tĩnh tại planning/betasim25 thuộc tài liệu/nguồn của Contractor, đã tiêu tốn dung lượng thật và được phản ánh trong free disk. Chúng không phải root ghi metadata của actor và không cấp tín dụng metadata. Không actor nào được đẩy log, raw, terminal hay control ra đây để né trần. Original khi chạy vẫn chỉ được ghi vào các root có owner/Inventory hiện hành, tính đủ trong 101 MiB cùng raw/counter riêng. Báo cáo cuối của Contractor tại vùng chuẩn bị giới hạn 32 KiB, chỉ chứa kết quả đối chiếu và tham chiếu SHA, không chứa bản sao log/raw của actor. Không thêm writer runtime hay mở rộng Inventory để chứa tài liệu chuẩn bị.

## Cách triển khai và giới hạn vòng sửa

Một khu vực chuẩn bị planning/betasim25; không sao chép cả dự án. Builder trước hết tạo planner dựa trên source thật, kiểm 21 role, timeout, worst-case layout, quỹ giữ lại, metadata/artifact/disk và yêu cầu quyền còn thiếu. QA kiểm độc lập bằng ca âm. Root chạy lại và đọc số thực.

Được lắp một runtime cô lập chưa seal từ CAPSULE24 để kiểm hợp đồng toàn chuỗi trong lúc chờ quyết định ngân sách. Giữ trần thực thi cũ và trạng thái NOT ADMITTED. Chỉ sau quyết định ngân sách và mock đầy đủ mới seal một lần rồi đóng gói. Tối đa một đợt sửa tổng hợp trước seal; không sửa source sau seal. Dự phòng không cho phép lặp actor thất bại. Mọi phát hiện cần đổi điều đã chốt báo Contractor; thay trần phải có quyền người dùng.

Trạng thái chỉ được ghi READY trong phạm vi đã đo. G0 code/mock không phải Android acceptance; Android không phải Hera/Phase One thật; cả hai không chứng nhận bay thương mại.
