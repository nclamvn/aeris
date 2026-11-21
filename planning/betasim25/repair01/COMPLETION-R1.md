# BETA-SIM25 R1 | Kết quả lượt cài mới

R1 đã đóng gói và qua admission chỉ đọc. Lượt duy nhất ở cổng fresh-install dừng với exit 1 trước khi mở Guardian. G1 chưa đạt, chưa chạy Android–SITL ngắn hoặc 10 phút. Trạng thái beta tích hợp vẫn chưa đạt.

| Mục | Kết quả |
| --- | --- |
| Candidate | `bf9139b37d36a773cf4403f6f392b4035a5554a37a615e541d354042629ea9f3` |
| Artifact | 36.311.040 / 41.943.040 byte, dùng 644 KiB dự phòng, còn 5 MiB + 380 KiB |
| Admission đã đo | 48.396.386.304 byte trống, yêu cầu 35.197.598.080 byte, nguồn AC, metadata dự toán 105.140.224 / 105.906.176 byte |
| Lượt thực | `fresh-install`, slot `m4801`, exit 1, trước Guardian, emulator, Activity và AP |
| Bằng chứng | `FAILED_STOP_NO_RETRY_NOT_ACCEPTANCE`, 0 vai trò hoàn thành, 3.869 byte stderr kiểm được từ raw arena |

`bootstrap/admission.py` giữ hằng `m4701`. `require_fresh_capacity` đọc hằng đó khi `start_guardian` kiểm slot `m4801` và trả `FRESH_OWNER_FRESH_SLOT_AND_CAPS`. `run_owned` cũng đọc hằng đó. Kiểm reader trước đó xác nhận chính hằng cũ, còn mock trước đóng gói bỏ sót phép thử đường gọi khởi động thực với slot mới.

Bản vá độc lập dùng role plan đã khóa SHA để lấy case root cho cả ba điểm kiểm. Bốn kiểm chạy lại trên fixture đã đạt, gồm cho slot đúng qua đến ranh giới kiểm nguồn, từ chối slot sai và giữ các điều kiện dung lượng, nguồn, artifact, metadata, quyền actor. Kiểm dừng ở ranh giới mock. Bản vá chưa áp vào R1 đã đóng băng.

Registry ghi PREPARED, SEALED và COMMITTED. Escrow còn active ở `m4801` và ledger giữ trạng thái `FAILURE_DRAIN`. Đã kiểm lại 12.799 file bảo vệ, 445 file lượt trước và 220 file nguồn R1 theo SHA, mode và kích thước. Không có sai lệch. Candidate cũng qua kiểm lại manifest và closure. Không chạy lại, không mở slot khác và không thu hồi quỹ từ lượt lỗi.

- [Admission của candidate](r1-selected-admission.json)
- [Đối chiếu chỉ đọc và SHA bằng chứng](r1-readonly-verification.json)
- [Bản vá và kiểm hồi quy](postflight-slot-proof/TIP-VERIFY.md)
