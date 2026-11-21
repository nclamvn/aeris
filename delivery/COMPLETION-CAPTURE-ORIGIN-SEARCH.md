# G3LIVE: tìm bản gốc cache capture, 08/11/2026

Kết quả: **chưa tìm được bản gốc đúng SHA trong phạm vi đã kiểm; chưa khôi phục và chưa mở emulator**.

Đường dẫn cần phục hồi: `research/gcs34/__pycache__/capture.cpython-314.pyc`.
SHA-256 bắt buộc: `b237c2d8bb63f12e8e87f5845e735ddf1df350d2ee581cae2fe470f1ef8c90ed`.

## Tìm kiếm và giới hạn chứng cứ

- Kiểm file bytecode hiện hữu trong Downloads, Documents, Desktop và thư mục visualizations: 6.415 tên, 6.414 header, 5 ứng viên được băm, không khớp. Đây là lọc tên/header có giới hạn, không chứng minh toàn máy không còn file.
- Kiểm Git cả đối tượng không reachable trong tập blob 16–32.768 byte: 9.192 blob, 58.249.790 byte, không khớp. File cache không được Git theo dõi; blob lớn hơn chưa đọc.
- Đọc catalogue 1.114 archive vật lý trong repo cùng archive lồng có giới hạn: 18.250 tên thành viên, không tìm thấy ứng viên. Có 55 catalogue ngoài/lồng không đọc được, phần lớn fixture lỗi cố ý; các archive toolchain được loại trừ. Không giải nén cả dự án.
- Kiểm riêng ba workspace tiếp nhận/liên quan: 9 archive vật lý, 134 thành viên, không ứng viên. Không cộng hai lượt thành số archive độc lập vì có thể trùng nhau.
- Không có snapshot Time Machine cục bộ được liệt kê. Finder thấy một thư mục không liên quan ở gốc Trash; không duyệt thư mục đó. CLI không có quyền đọc Trash. Không kết luận đã tìm hết Trash hay mọi bản backup.
- Lượt quét có iCloud bị ngắt vì file placeholder, không được tính là bằng chứng tìm kiếm hoàn tất.

Source `capture.py` vẫn khớp SHA gốc. Không biên dịch lại source để thay thế cache, không dùng một file cùng tên nhưng khác SHA.

## Kiểm lại G3LIVE

Dự toán dung lượng, artifact và metadata đều đạt. Lần đo có 59.283.861.504 byte trống, so với yêu cầu toàn chiến dịch 35.188.160.896 byte. Trạng thái công cụ vẫn là `WHOLE_CAP_FORECAST_ONLY_FRESH_NATIVE_ADMISSION_REQUIRED`: dự toán không phải chứng nhận được mở runtime.

Đối chiếu hiện diện 68.626 đường dẫn bảo vệ: còn thiếu đúng cache trên. Kiểm nội dung 210 file G3 cũ và 218 file G3LIVE không có drift; contract source đóng đạt. Không lặp lại kiểm hash toàn bộ 68.626 file trong lượt này; giữ nguyên báo cáo full audit sau phục hồi 679 đường dẫn ở `evidence/betasim-g3-live/restore679-post/protected01.stdout`.

Cổng toàn vẹn chưa đạt; chữ ký/candidate, profile mới và qualification native còn phải kiểm theo quy trình trước khi mở emulator. Không tạo AVD/profile, chạy Android/SITL, đóng gói hay ký APK trong nhiệm vụ này. Không đổi guard, source/candidate đóng băng hay lịch sử ENDURE.

## Bước tiếp theo

Nguồn còn có thể cung cấp đúng byte là backup filesystem cũ giữ cả `__pycache__`, hoặc bản sao nguyên trạng của thư mục research từ ngày 14/10/2026. Khi có nguồn đó, chỉ phục hồi nếu băm đúng SHA nêu trên, không ghi đè file hiện hữu, rồi kiểm lại toàn vẹn/admission. Chưa có cơ sở tự bỏ file khỏi manifest hoặc cho runtime đi qua cổng đang chặn.

Chi tiết và fingerprint nguồn kiểm: `evidence/betasim-g3-live/capture-origin-search-20261108/verification01.json`.
