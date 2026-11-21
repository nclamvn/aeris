# Hồ sơ phục hồi riêng cho journal gián đoạn

Registry17 chỉ có CLOSE từ producer sở hữu stream, và archive hiện hành yêu cầu toàn bộ tập journal trực tiếp đủ chứng cứ terminal. Hai bản STATUS của generation G107 đều còn OPEN. Sau gián đoạn, byte có thể còn đầy đủ mà bằng chứng đóng vẫn thiếu. Việc chỉ đổi nhãn sẽ làm mất phân biệt này.

Mock thêm hồ sơ custody bên ngoài registry nguồn. Luồng đi qua nhận dạng producer đã mất, fence riêng theo generation, hai lần đọc nguyên bản dưới fence, PREPARE, giữ bản sao đúng byte và COMMIT. Bản sao có thể được xác minh lại mà không cấp quyền ghi hay thay trạng thái registry. Khi tiếp tục sau restart, mock đối chiếu đúng PREPARE, head, generation và fence, đồng thời giữ số lần commit hữu hạn. Kết quả INTERRUPTED_PRESERVED chỉ mô tả trạng thái lưu giữ chứng cứ.

Bản thử đầu giới hạn journal chưa có record. Dữ liệu chưa đủ, append đang pending, record chưa biết kết quả hoặc sổ phục hồi sai khiến luồng từ chối. Bằng chứng fence mới là dữ liệu tổng hợp để thử cơ chế. Các APK, guard, quota và dữ liệu thật dùng đúng phiên bản đã đóng băng.
