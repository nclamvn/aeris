# Phát hành quyền và nhận writer cho A7

## Hợp đồng

Giữ nguyên byte ZIP A7, launcher, APK, R1/R2 và ENDURE. Supervisor chạy từ thư mục planning đã nằm trong kiểm kê metadata hiện hành. Nó đọc đúng source đã ghim trong ZIP và dùng phép kiểm admission của A7. Bước kế chỉ được chuẩn bị khi escrow gốc xác nhận đủ các bước đã đóng và PID trước đã thoát.

Sau khi kiểm nguồn, profile, SDK, đĩa, điện và sáu khóa, supervisor phát hành đúng hai tệp host/authorization cho vai trò hiện tại. Tệp ghi độc quyền, fsync, đọc lại và ràng buộc bằng SHA-256. Tiến trình phát hành chuyển sang launcher với cùng PID và thời điểm tạo. Launcher đọc lại biên nhận, giữ sáu khóa, kiểm registry gốc rồi tiêu thụ audit trong tiến trình nhận writer. Driver chỉ chạy khi registry, audit, candidate, vai trò, slot và SHA chương trình đều khớp.

Giới hạn lưu chẩn đoán là 128 KiB raw, 16 KiB điều khiển và 4 KiB kết thúc, dùng chung cho một chuỗi. Bước tiếp theo cần exit 0, EOF đầy đủ, SHA log gốc và trạng thái escrow đã đóng. Hạn 600/1.200 giây của supervisor và các guard 100/200/250 ms, artifact 40 MiB với 5 MiB dự phòng, metadata 101 MiB, nguồn, đĩa và pacing đều được giữ.

## Phép kiểm trước khi mở slot

Đã kiểm sáu cặp host/authorization với serializer và schema gốc trong thư mục tạm. Kiểm từ chối ghi đè, SHA sai, nhảy bước, trace đổi byte và tiến trình exit khác 0. Tiền kiểm host đọc SHA của các phụ thuộc SDK hiện có và xác nhận cổng 5582/5583 khả dụng. Trên namespace thật, `sdk-first` bị chặn khi `fresh-install` chưa có hồ sơ đóng.

[Tiền kiểm host](supervisor-preview.json) · [Kiểm sáu cặp biên nhận](supervisor-control.json) · [Thử bỏ bước](supervisor-negative.txt)

## Bàn giao trên registry thật

Supervisor phát hành biên nhận host và quyền thực thi `fresh-install` cho SHA ZIP A7. Registry thật đi đủ `PREPARED → SEALED → COMMITTED`. Kiểm lại SHA từng mắt xích, thời điểm tạo tiến trình và PID 47632 trùng từ phát hành, registry, nhận writer đến `audit-consumed`. Đã xác nhận PID thoát và raw stderr đủ 5.155 byte khớp SHA.

**Chuỗi sáu bước chưa nghiệm thu.** Sau khi nhận writer, driver A7 đặt `AERIS_CANDIDATE_DIR` thành đường dẫn ZIP. Bộ kiểm kê cũ dùng thư mục cha của biến này để xác minh pool R2 và trả `EXACT_SELECTED_PARENT_ARTIFACT_SCOPE`. Tiền kiểm đã xác minh source và biên dịch cả sáu driver, còn phép kiểm kê sau khi driver đặt môi trường chưa được bao phủ. Phép đối chứng chỉ đọc tái hiện đúng lỗi với ZIP và xác nhận constructor chấp nhận thư mục R2 khi SHA của phiên vẫn là SHA ZIP. Phép đối chứng chưa chứng minh phần còn lại của driver.

Lượt thực tế đã niêm phong kết quả lỗi và giữ nguyên registry, quyền đã tiêu thụ, profile AVD mới với hai tệp cấu hình và toàn bộ log. Slot `m5001` vẫn trống. Android và SITL chưa chạy. Năm bước còn lại chưa cấp quyền. Phần cần sửa thuộc hợp đồng đầu vào trong candidate đã niêm phong và cần một lượt được cấp riêng để giữ nguyên quy tắc một lần.

[Đối chiếu registry và tái hiện](supervisor-live-verification.json)
