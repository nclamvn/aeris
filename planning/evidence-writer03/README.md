# EVIDENCE-WRITER03: source/mock đã kiểm

Bản sửa cô lập chưa niêm phong, dựa trên ZIP runtime-r2 a83f7c6983f7cf53bc44d9f5d7505489464458a968e8ee4066ea5c6e2c9c6cf2. Không thay source/candidate cũ. Không dùng thư mục này làm candidate vận hành.

Chạy từ gốc repo, không cần cài dependency:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 planning/evidence-writer03/verify.py
PYTHONDONTWRITEBYTECODE=1 python3 planning/evidence-writer03/finalize.py
```

verify tạo namespace .ew03-* trong repo và tự xóa sau từng ca. Mỗi ca có subprocess Python mới, OS pipes/ps thật, ledger/flock/fsync thật, encoder/reader thật. Helper dùng control socketpair để điều phối lỗi, không gọi SDK/emulator/ArduPilot. Mock ánh xạ thư mục tạm, metadata inventory 0 và sourceIdentity fixture 111…111; không phải SHA của một candidate đã được cấp quyền. allow_mock chỉ mở ánh xạ namespace thử, không cấp quyền actor thật.

Bằng chứng cuối ở verify.json, integrity.json và mock-evidence/<case>/manifest.json. Reader đóng băng đọc lại reference đã commit; stdout/stderr, PID thật, ledger, pack, query record và receipt có SHA. Các log happy-first/second/third và concurrent/early-claim-harness-first ghi lại lỗi thiết lập harness, không phải lần bay thất bại. Báo cáo Verify do cùng một agent thực hiện, không phải review độc lập.

Thay đổi ở source/metadata_budget.py, emulator.py, host_health.py, diagnostic_job.py và evidence_ownership.py. owned_output.py là bản tham chiếu không đổi byte. source.diff chỉ ra khác biệt với R2; implement.py tái tạo bốn module sửa từ R2, helper evidence_ownership.py là source mới.

Trước candidate tiếp theo: ghép các file vào cùng một ZIP, làm mới source manifest/pins và kiểm closed contract toàn pipeline, rồi tính lại ngân sách toàn campaign với 14 lease lịch sử cách ly giữ nguyên. verify không cấp slot, không bàn giao writer m5401, không hoàn tiền hay cho phép tiếp tục từ phiên lỗi. Android–SITL, SDK exit 0 và G1–G4 vẫn NOT_CHECKED ở bản sửa này.
