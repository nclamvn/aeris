# Dùng đúng khóa của Registry17

Registry17 dùng khóa Java FileChannel độc quyền toàn file trên guard.lock. Android libcore triển khai khóa này bằng POSIX fcntl. Helper chẩn đoán dùng cùng primitive, kiểm boot/UID/dev/inode và chỉ mở file đã tồn tại bằng O_NOFOLLOW. Khóa flock riêng sẽ không chứng minh đối kháng đúng với writer gốc.

Một quan sát ghi lại tiến trình cũ đã mất không tự tạo fence. Một lần giữ khóa thành công chỉ có ý nghĩa nếu quá trình cạnh tranh độc lập bị chặn đúng inode trong cửa sổ giữ và có thể lấy lại sau release. Chứng cứ này chỉ bao phủ đường ghi cùng tuân thủ JournalGuard17. Giữ độc lập với permission archive, chuyển trạng thái registry và quyền điều khiển.

Lượt Android thật cần một role chẩn đoán hữu hạn có pin, nguồn admission gốc và đủ chứng cứ AVD hiện tại. Role forensic của milestone trước chỉ chứa luồng đọc lạnh sau lượt thất bại, nên không được dùng như đường gọi helper cho G109 thành công.
