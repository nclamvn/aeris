# BETA-SIM25 · Chọn gói runtime và kiểm bàn giao m4901

**Admission `REFUSED`.** Trình chọn bản kế nhiệm đã nạp gói 48 KiB và kiểm m4901 dưới sáu khóa gốc. Registry kế nhiệm chưa được ghi. Android–SITL `NOT_CHECKED`.

## Quyết định kiến trúc

Trình chọn kiểm SHA-256 của ZIP trước khi nạp, ràng buộc byte từng mô-đun đã nạp với danh mục ZIP hoặc R2 đã niêm phong, và giữ riêng danh tính của gói kế nhiệm, APK, R2 và guard plan. Chi phí artifact dùng số block thực cấp phát. Bước kiểm bàn giao giữ sáu khóa trong cùng phiên qua đối chiếu PID, ledger, escrow và admission. Registry chỉ được ghi khi admission đạt và danh tính runtime, registry cùng slot kế nhiệm đều đã được ràng buộc.

## Kết quả kiểm

| Điều kiện | Kết quả | Bằng chứng |
| --- | --- | --- |
| Chọn gói trong dư địa 52 KiB | Đạt ở trình chọn cô lập | ZIP 46.225 byte, cấp phát 49.152 byte. Tổng artifact gồm dự phòng 5 MiB là 41.938.944 byte, dư 4 KiB dưới trần 40 MiB. |
| Mock đường nạp, khóa và Guardian | Đạt trong phạm vi mock | Python và Node kế thừa đủ sáu khóa fixture và mất quyền ingress khi EOF. Hai ca Guardian bootstrap đi qua đường đọc thật của pack. Ba kiểm regression xác nhận từ chối SHA sai, phát hiện PID còn sống, từ chối thiếu khóa hoặc khóa bận và giải phóng khóa đã lấy. |
| Kiểm nguội m4901 | Đạt phần xác minh tiền nhiệm | Sáu khóa gốc được giữ đồng thời. Năm PID cũ vắng ở hai đầu phiên. Ledger, escrow, pack và SHA gốc khớp. Bảy lease cách ly giữ đủ 1.150.976 byte. |
| Giữ log Guardian | Đạt với fixture lossless, thiếu quỹ khi xét khởi chạy | Fixture đọc lại đủ 500 KiB console khó nén, gồm phần lỗi, theo đúng byte. Nguồn admission đòi 2.852 KiB từ quỹ chung sau khi trừ 200 KiB giữ cùng mục đích. Ledger còn 2.220 KiB. |
| Đĩa, kiểm nguồn toàn pipeline và ghi bàn giao | Đĩa đạt tại thời điểm đo. Kiểm nguồn và ghi registry chưa đạt. | Đĩa có 39.654.141.952 byte, cần 35.197.598.080 byte. Bộ kiểm `pipeline_contract.artifact_cap_contract` của R2 từ chối module ZIP ở `ARTIFACT_CAP_MODULE_SOURCE_ORIGIN`. |
| R1, R2 và ENDURE | Đạt trong phạm vi đã đối chiếu | Bốn danh mục R1/ENDURE khớp 12.799, 445, 220 và 28 mục theo byte, mode và SHA. Candidate R2 và bằng chứng m4901 qua kiểm chỉ đọc. Git vẫn ghi nhận 141 đường dẫn tracked vắng trong checkout rộng hơn, ngoài phạm vi phục hồi lượt này. |

## Điều kiện còn thiếu để mở lượt

Phần Guardian thiếu 632 KiB trước khi tạo actor. Trong mô hình hiện hành, kể cả ghi nhận được toàn bộ 516 KiB lease console như khoản trùng, vẫn thiếu 116 KiB. Lúc admission chưa có commit console mới để ghi nhận khoản trùng. Vì vậy kiểm giữ nguyên cận log, giữ cách ly lease lỗi và trả `REFUSED`.

Cần ràng buộc bộ kiểm toàn pipeline với cả mô-đun ZIP đã xác minh và mô-đun kế thừa đúng SHA, đồng thời chứng minh mức cấp phát Guardian trong trần hiện có bằng cận theo từng pha, gồm đuôi log lỗi và đóng khẩn cấp. Chỉ sau khi các cổng này đạt mới ghi registry mới dưới sáu khóa và mở lượt ngắn.

Biên nhận [mock](mock-receipt.json) và [admission thực](cold-admission.json). Các fixture khóa và console do phép kiểm tạo đã được dọn tự động. Không tạo AVD hoặc slot mới.
