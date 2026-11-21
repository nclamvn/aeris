# GUARDIAN-BUDGET05

Source/mock đã sửa thiếu 581.888 byte Guardian. Chưa có candidate thực thi mới, chưa chạy Android/SITL.

Bản sửa tách quyền ghi pack và nguồn trả tiền. Guardian vẫn là writer duy nhất; dữ liệu vẫn ở cùng metadata pack V2 và giữ nguyên reader/logical SHA. Chỉ producer đúng kiểu/PID/thread/lease được dùng nguồn trả tiền đã chốt: SDK console → child_output; host audit → monitor; closure/phase-timing → lifecycle. Không chuyển dữ liệu sang raw hoặc chuyển các khoản chi/lease lịch sử. Cả ba pool đều là pool metadata hiện hữu, không thêm tiền.

SDKConsoleOutput là adapter có kiểu cố định trong emulator.py. Generic OwnedOutput và MemberStage đóng băng vẫn giữ nguyên. MetadataBudget tạo stage qua factory nguồn, ràng buộc claim trước serialize; admission.json dùng đúng cap encoder 8 KiB thay cho khoản giữ 132 KiB. Console 500 KiB, audit 2 MiB, 64 permits, batch 8, 4.200 row và các deadline giữ nguyên.

Từ gốc repo, tái tạo source cô lập và kiểm:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 planning/guardian-budget05/implement.py
PYTHONDONTWRITEBYTECODE=1 python3 planning/guardian-budget05/factor_adapters.py
PYTHONDONTWRITEBYTECODE=1 python3 planning/guardian-budget05/verify.py
PYTHONDONTWRITEBYTECODE=1 python3 planning/guardian-budget05/feasibility.py
PYTHONDONTWRITEBYTECODE=1 python3 planning/guardian-budget05/check_draft.py
```

Phải chạy implement rồi factor_adapters theo thứ tự; factor không phải lệnh áp lặp trên source đã factor. Các lệnh không tạo candidate hay phát quyền actor. Namespace .gb05-* tự dọn; bằng chứng cuối lưu trong evidence/<case>. Các file *inspect.txt là preimage tham khảo, không phải runtime.

verify: 9 ca process/pipe/fsync/ledger/codec thật, với sourceIdentity và inventory giả lập. NORMAL_DRAIN ở một ca là fixture cấp quyền giả lập, không phải chứng minh lifecycle Android. Console-underfunded cố ý làm hỏng số dư fixture, yêu cầu báo capture incomplete và không lấy tiền từ Guardian; không được gọi ca này là capture thành công.

admission-source.json: đọc source/funds thực dưới sáu khóa, margin Guardian +44.800 byte. Đây là feasibility của source CHƯA NIÊM PHONG. Không phải runtime admission.

draft-manifest-check.json: manifest/pins/closed contract và 32 delta được kiểm khứ hồi trong RAM; không lưu ZIP. ZIP dự kiến 27.733 byte, tối thiểu allocated 28.672 byte. Artifact đang dùng đủ 42.356.736 byte gồm dự phòng 5 MiB, nên không còn chỗ đóng gói dù chưa tính bootstrap mới. Không viết đè C4, sử dụng dự phòng hay phát candidate ngoài sổ để vượt cổng.

Các mức SourceDeclared là cận và hard stop, không bảo đảm mọi tổ hợp log cực đại của tất cả nhiệm vụ đều chạy thành công. Việc phối hợp toàn campaign/AP/native, timing 100/200/250 ms trên runtime và Android/SITL vẫn phải được nghiệm thu sau khi có candidate hợp lệ.
