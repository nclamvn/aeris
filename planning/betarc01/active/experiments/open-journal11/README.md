# OPEN11 — kiểm hồ sơ journal trước archive

Chạy từ thư mục gốc AERIS. CLI đọc bản TAR, head và các tham chiếu đã ghim, rồi trả JSON qua stdout. Lấy SHA của manifest ghim từ quyết định độc lập cùng hồ sơ. Tự tính SHA của một manifest mới chỉ kiểm tra toàn vẹn khi truyền, không xác lập xuất xứ.

```sh
OPEN11=planning/betarc01/active/experiments/open-journal11
python3 -B "$OPEN11/preflight.py" --pins "$OPEN11/pins-g109.json" \
  --pins-sha256 1fd6f0a234b5f4eb5d187d6ce9198db7e974e2a75ea1d10c00d607d924576d47
python3 -B "$OPEN11/preflight.py" --pins "$OPEN11/pins-m801.json" \
  --pins-sha256 791b49d6ade655e9e234c92df78fd09ea3ef89a86dd0944c9665eb6f862eb143
python3 -B "$OPEN11/test_preflight.py"
```

Hai manifest mẫu chứa đường dẫn tuyệt đối được ghi trên máy tạo bằng chứng. G109 trả mã 2 và `BLOCKED_DIRECT_OPEN_OR_UNRESOLVED`. M801 trả mã 0 và `OFFLINE_ALL_DIRECT_UNUSED_CLOSED_EVIDENCE_ELIGIBLE_FOR_REVIEW` vì đủ hai hồ sơ đóng gốc của G105 trong bản thu lịch sử đó. Mã 0 chỉ biểu thị đủ bằng chứng để xem xét offline. Mọi kết quả đều ghi `archiveAuthorized:false`, `liveDeviceStateEstablished:false` và `authorityRestorable:false`. CLI có đúng hai tham số đọc, và chỉ ghi stdout.

Verifier gốc kiểm định cấu trúc TAR, AJ02, chuỗi registry, toàn bộ thành viên và các receiver archive. Cổng OPEN11 yêu cầu head cuối khớp neo đã ghim, áp dụng yêu cầu CLOSE cho toàn bộ thành viên trực tiếp, sau đó đối chiếu STATUS gốc theo nonce, PID, process epoch, khóa producer và bytes trong TAR. Phạm vi positive là toàn bộ journal `UNUSED`. Journal đã dùng cần cổng bằng chứng mật mã riêng. Báo cáo kèm SHA của các verifier được dùng. Mẫu G109 yêu cầu cả tám SHA khớp candidate đã đóng băng. Mẫu M801 ghi các khác biệt khi chạy bằng verifier hiện tại trên hồ sơ lịch sử.

G109 có sáu journal trực tiếp và tám journal đã lưu trữ. Generation `08774b1ad5e0452abbf1f6ebf17c11b2` có 23 byte, 0 record và registry OPEN. Phép kiểm dừng tại cổng registry, nên cột nguồn CLOSE của năm journal khác chưa được đánh giá ở lần replay này. `InputJournal.close()` chỉ đóng journal mà chính producer đang sở hữu. `PREVIEW` và `APPLY` kiểm tra toàn bộ tập active. `RECOVER` đi qua cùng `apply` và `beginArchive`, với cờ cho phép xử lý trạng thái archive đang dở. `beginArchive` vẫn đòi các thành viên CLOSED hợp lệ. Giao thức hiện có không có thao tác đóng orphan này. Việc chỉ định tập con, tạo CLOSE mới trong bản sao hoặc lấy PID đã kết thúc làm bằng chứng đều không đáp ứng điều kiện archive. [InputJournal](../../../../../native/nativejournal17/src/vn/rtr/aeris/mission/InputJournal.java#L14), [JournalLifecycle17](../../../../../native/nativejournal17/src/vn/rtr/aeris/mission/JournalLifecycle17.java#L34), [JournalRegistry17](../../../../../native/nativejournal17/src/vn/rtr/aeris/mission/JournalRegistry17.java#L100), [JournalLifecycleReceiver17](../../../../../native/nativejournal17/src/vn/rtr/aeris/mission/JournalLifecycleReceiver17.java#L17)

Chín phép kiểm gồm hai lượt replay gốc, bản sao có chuỗi registry hợp lệ chứa CLOSE tự tạo, UNRESOLVED, head tổ tiên, thiếu thành viên, pending, định danh sai, thiếu nguồn STATUS và mô hình positive. Chỉ mô hình positive dùng dữ liệu STATUS giả lập ở biên đã khai báo trong test. Các thư mục fixture tạm trong checkout được dọn khi kết thúc.
