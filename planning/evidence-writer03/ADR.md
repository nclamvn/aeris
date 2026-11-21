# ADR: một writer cho pack, hai miền chứng cứ có chủ sở hữu

Root đọc pack đã commit; Guardian giữ encoder duy nhất trong bộ nhớ và một claim PID/lease/source/instance trong ledger. Không reattach encoder, không tiếp quản sau mất producer. Mọi ghi/seal/physical publication phải qua cùng claim.

Phép ps trước trust Guardian không được gửi qua Guardian IPC. Root ghi một record gồm argv, original stdout/stderr base64, SHA, exit và thời điểm vào sessions/root-guardian/host-queries. Đây là host_queries vốn đã có trần 1 MiB, không phân loại lại raw/ENDURE hoặc nới Guardian3MiB.

Mỗi query giữ 32 KiB từ host_queries trước capture. DiagnosticJob giữ thêm 16 KiB từ regular command_receipts trong cùng lease trước spawn, thay vì tới lúc lỗi mới rút emergency receipt. Đây là reservation trong trần cũ, không tăng trần; không hoàn tiền khi FAILURE_DRAIN. Hai producer kiểu nguồn cố định dùng chung API failure_reserved_write hiện có. Không cấp owner/path tùy ý; không dùng capability ghi lỗi để spawn, publish quyền hay nâng normal acceptance.

Các pool lịch sử và lease m5401 không thay đổi. Chưa lập hay mở slot mới. Ngân sách source mới phải được ghép vào dự toán campaign trước đóng gói thật; mock không chứng minh admission máy/runtime.

Chốt sau review: vai trò guardian/companion được ghi vào lease trước spawn. Claim chỉ được cấp cho PID của vai trò guardian đã bind; chờ enrollment có hạn trong đường startup, không thay deadline IPC/IO/input. Companion không được chiếm pack. Hai client Root của luồng bootstrap/create_case thực hiện hai phép ps độc lập, có ordinal bền vững và tối đa hai record; không dùng kết quả cũ làm freshness mới.
