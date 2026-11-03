# Guardian ADMISSION04: ghi đúng quyết định ngân sách

Ngày 03/11/2026. Nhánh `integration/beta-sim`. Phần source/mock đã qua QA độc lập. **Chưa nghiệm thu runtime hoặc Beta**: admission đĩa hiện không đạt nên không tạo candidate mới, không mở SDK/emulator hoặc Android–SITL.

## Thay đổi đã kiểm

Trong cùng khu vực active source, Guardian giữ nguyên biểu thức đọc `disk_usage(repo).free`, lời gọi `case_budget(..., seconds)` và phép so sánh `b['admitted'] is True`. Bản ghi lấy chính các giá trị của `b` đã dùng để quyết định, không đọc lại dung lượng hay tính ngân sách lần nữa để suy đoán.

Trường `startupCaseBudget` được ghi vào các hồ sơ đã có: `guardian/failure.json`, `guardian/closure.json` và `guardian/phase-timing.json`. Nó chứa `actualFreeBytes`, `requiredFreeBytes`, `admitted`, thời lượng được chọn, ngữ cảnh candidate/module và khoảng monotonic bắt đầu/kết thúc của phép đọc–tính. Timestamp là khoảng bao quanh phép đọc và tính toán, không được gọi là thời điểm syscall chính xác.

Nếu lỗi xảy ra trước khi đánh giá ngân sách, bản ghi dùng NOT_REACHED/NOT_CAPTURED và null cho dữ liệu chưa có. Nếu ngân sách đầu vào đã đạt rồi một bước khác lỗi, trạng thái là STARTUP_ADMITTED; nó không được diễn giải thành nguyên nhân lỗi sau đó hoặc admission hiện tại. Snapshot là chẩn đoán, không cấp quyền chạy actor.

Đường ghi `closure.json` được bảo vệ hẹp: khi đã có lỗi vận hành gốc, lỗi serialize/lưu chẩn đoán chỉ trở thành ghi chú phụ, không che mất lỗi admission. Khi chưa có lỗi gốc, lỗi lưu closure vẫn gây thất bại như trước. Thiếu bằng chứng không được công bố thành đóng bình thường.

58 phương thức Python và 19 kịch bản Node đạt ở cả Builder và QA độc lập; QA chạy thêm hai ca lỗi ở ranh giới `emulator.run`. Phần này kiểm dưới/bằng/trên ngưỡng, đúng một lần đọc, thay giá trị provider sau phép đọc, lỗi trước khi có b và lỗi serialize/lưu hồ sơ. Các ca từ chối chạy thân hàm thật tới ranh giới trước actor với process start bị cấm. Kiểm lỗi ghi closure khi chưa có primary dùng chính nhánh source đã biên dịch trong fixture; không gọi đó là đóng runtime thật thành công. Đây đều là kiểm mock, chưa phải bản ghi SDK thật của bản sửa.

## Admission mới và quyết định dừng

Kiểm source-only sau QA, không tạo slot/ledger/actor:

| Cổng | Kết quả |
| --- | --- |
| Metadata và future reservation | PASS |
| Artifact hiện có | PASS |
| Nguồn điện theo entry 30%/stop 20% gốc | PASS, pin 81%, không giả AC |
| Cổng dành cho runtime | Đều đóng |
| Dung lượng cho lượt 180 giây | FAIL |

Giá trị của lần recheck: trống **11.607.154.688 byte (10,81 GiB)**; cần **12.663.480.960 byte (11,79 GiB)**. Thiếu **1.056.326.272 byte**, khoảng 0,98 GiB. Đây là preview tài nguyên mới, không phải một lần Guardian đã khởi động hoặc bản ghi refusal thực tế của ADMISSION04.

Đã dừng trước freeze và runtime. m1301/m1302 vẫn chưa sử dụng; chưa tạo authorization launch hoặc chạy lại slot m1201. Khi điều kiện thực tế đạt, có thể tiếp tục từ cùng HOLD04 và QA gate hiện tại, không cần thay source chỉ vì cổng tài nguyên đang từ chối. Vẫn phải kiểm/freeze/admission mới và các prerequisite SDK/G1 thật trước SITL. Lỗi Guardian RPC 100 ms cũ vẫn chưa được xác định nguyên nhân sâu hoặc chứng minh sửa hiệu suất.

## Bảo toàn và giới hạn

HOLD04: `125197677551d0d69a27e55121457a45143c22fe1f46e52fad9b84419da01976`.

Giữ 155 file source, 321 pin (320 pin cũ giữ nguyên), 269 writer site, 14 owner/future 60.686.336 byte. Sáu preimage giữ byte của phần source cũ đã thay. Chỉ cập nhật kế hoạch SDK hữu hạn sang m1301/m1302 và thêm baseline m1201 đã đóng làm root lịch sử thứ 25; không nâng failure cũ thành PASS, không bỏ prerequisite m1001 hay phép đối chiếu private TAR.

Giữ HostHealth 100 ms, writer 200 ms, freshness input 250 ms, lease 200 ms, frame/fsync, speedup 1/cap 500 ms, journal/authority/PID/clock/source/native/export/video và mọi giới hạn dung lượng gốc. Không build/ký/cài APK, không thêm dependency hoặc cây runtime. Không tự dừng ứng dụng hay xóa dữ liệu. Không khởi động lại tự động.

Kiểm cuối 10.752 đường dẫn baseline đạt; hai candidate cũ vẫn khớp 155 source hash/mode 0444 mỗi candidate; ENDURE và 20 file m1201 giữ nguyên. Đây là bảo toàn tại thời điểm kiểm, không phải khẳng định mọi đường dẫn luôn hiện diện liên tục. 98 đường dẫn đã thiếu từ trước không được phục hồi, stage hoặc xóa thêm. HEAD vẫn là `30afe0e`; lượt sửa mới chưa commit/push.

Một thao tác preview đầu tiên thiếu biến môi trường candidate DIR đã bị scope guard từ chối trước mutation. Sau đó khai báo đúng ngữ cảnh prospective placeholder cho source-only preview; không tạo candidate thật hoặc nới kiểm scope. Chi tiết được giữ trong bản recheck.

Các hồ sơ chính, tính từ repository:

- TIP: `planning/betarc01/ACTIVE-GUARDIAN-ADMISSION04.json`.
- Source: `planning/betarc01/active/source/aeris_runtime/emulator.py`; HOLD/note: `planning/betarc01/active/BUILDER-HOLD04.json`, `ADMISSION04-NOTE.md`.
- QA: `evidence/betarc01/qa/ADMISSION04-INDEPENDENT-GATE01.json`, `ADMISSION04-INDEPENDENT-QA01.json.gz`.
- Recheck: `evidence/betarc01/qa/ROOT-ADMISSION04-RESOURCE-RECHECK01.json`.
- Bảo toàn: `evidence/betarc01/qa/ROOT-ADMISSION04-FINAL-PRESERVATION01.json`.

Không có scratch ngoài repo hoặc fixture cần dọn. Giữ các preimage và báo cáo làm audit trail.
