# EVIDENCE-WRITER03

Mục tiêu: loại bỏ hai writer cùng mở normal-evidence.pack và đóng lỗi không phụ thuộc quỹ receipt khẩn cấp còn dư. Chỉ sửa source overlay chưa niêm phong, kiểm bằng hai tiến trình Python thật; không tạo candidate, Android hay SITL trong phép kiểm này.

AC1: Guardian là writer duy nhất của pack, ràng buộc PID/lease/source/instance và từ chối Root, instance mới, takeover, ghi vật lý trực tiếp.
AC2: GuardianClient đọc launch đã commit như cũ, nhưng chứng cứ ps của Root nằm trong host_queries, không mở encoder của Guardian. Giữ kernel process-start proof và các kiểm socket/source hiện có.
AC3: trước spawn dự trù receipt từ regular command_receipts trong cùng lease; lỗi không hoàn lease, không dùng closure reserve; receipt chỉ chứng minh disposition, không cấp quyền/normal acceptance.
AC4: kiểm đa tiến trình qua GuardianClient, MetadataBudget, encoder/reader và DiagnosticJob thật; fault có chủ đích, prefix/receipt SHA và không ghi đè.
AC5: giữ nguyên toàn bộ hằng guard/quota, không sửa R1/R2/A7/A8/A9/m5401/ENDURE. Tách kết quả mock khỏi Android–SITL NOT_CHECKED.

Giới hạn: tối đa hai vòng sửa sau harness đầu tiên; nếu còn lỗi kiến trúc, ghi đúng blocker, không mở actor để đuổi READY.
