# BETA-ANDROID05: contract domain và kiểm journal nguội

Ngày 07/11/2026. **Code/mock đã đạt; đóng gói và kiểm Android đang bị chặn bởi trần artifact. G1/SITL chưa chạy.**

## Đã sửa contract

Adapter khởi tạo domain reference rõ ràng và từ chối `start()` trước mọi lệnh/Activity khi thiếu hoặc sai bằng chứng domain. `status()` từ chối trước broadcast nếu domain chưa có. Không gán None để bỏ qua lỗi quan sát.

Binder mới dùng bộ đối chiếu domain gốc hiện có cho ứng dụng PRESENT: đọc trạng thái package, path và SHA APK, cold absence và thư mục private qua `run-as pwd -P`; ghi receipt, kiểm lại từ command gốc rồi mới gắn vào probe. Ràng buộc đúng candidate/source/package/serial/private directory, không cài lại, clear, reset hoặc dựng dữ liệu legacy giả. Các nhánh verifier migration/resume cũ vẫn hoạt động và có ca kiểm riêng.

Luồng fresh chỉ gọi binder sau khi đã kiểm TAR/registry và điều kiện genesis gốc. Guard pristine genesis không bị nới để nhận journal của g110 thất bại. Vì vậy bản sửa domain không tự cấp quyền mở Activity trên dữ liệu đang chưa đủ điều kiện.

## Bộ kiểm journal nguội

Đã chuẩn bị một driver forensic cô lập, slot mới m2405, chỉ dùng câu lệnh đọc thuộc whitelist và chuẩn bị reader trên emulator-5582. Driver không có lệnh Activity, broadcast receiver, install, clear, reset, archive hoặc flight authority.

Luồng dự kiến: admission thật → boot đúng AVD/APK/UID mới → xác minh ứng dụng không chạy → xuất toàn bộ private files hai lần theo đường ghi bền có giới hạn → kiểm capture/argv/byte SHA và cold absence sau đọc → đóng SDK/Guardian exit 0 → kiểm độc lập Registry17/AJ02 từ TAR gốc. Nguồn g110 lỗi, boot cũ và snapshot được pin SHA; không sửa receipt lịch sử.

Bộ giải mã yêu cầu chuỗi hash/high-water, original member set, genesis ancestry và không có transaction pending. OPEN được báo OPEN. Chỉ sự kiện CLOSE gốc đã kiểm mới cho phép nhãn closed; AJ02 23 byte/0 record không tự thành bằng chứng đóng. Kết quả forensic không phải qualification hoặc G1. Tên file thứ hai thuộc miền export cố định cũ, không mang nghĩa đã thực hiện close.

**Chưa có TAR nguội sau lỗi g110 trong bước này.** Snapshot trước lỗi vẫn chỉ chứng minh journal generation `bdee3859dfc841aaaa1e5e92e918e06d` có 0 record và đang OPEN lúc quan sát; chưa được phép kết luận trạng thái persist sau shutdown.

## Kiểm đã chạy

65 kiểm duy nhất đã đạt, gồm 13 ca domain/admission trước dispatch, 5 ca registry OPEN/CLOSE/pending, 7 ca capture thiếu/hỏng/sai argv/stderr và 40 ca hồi quy transport/QoS/SDK/registry/shutdown giữ lại. Các ca dùng mock, original replay hoặc socket/native component như ghi trong log; không phải 65 chuyến bay hay ca Android mới.

Đã parse nguồn Python và driver mới. Source gate giữ 169 file runtime, 540 product pins, 273 writer sites, 14 owner, 16 frozen leaf. Dự phòng metadata không đổi. Candidate gốc và candidate Android04 load lại thành công bằng nguồn giữ lại của chúng. Không có QA độc lập; một agent chuyển vai thiết kế/thi công/kiểm chứng.

## Admission đóng gói

Pure freeze forecast:

- Artifact hiện có: 23.834.624 byte.
- Object mới dự toán: 520.192 byte.
- Manifest và namespace dự toán: 241.664 byte.
- Tổng: **24.596.480 byte**.
- Trần 23 MiB hiện tại: **24.117.248 byte**.
- Vượt: **479.232 byte (468 KiB)**.

Guard đã từ chối trước khi tạo candidate hoặc actor. Đã hỏi quyền nâng riêng artifact lên 24 MiB; khi chưa được duyệt, không sửa trần, xóa bản cũ, loại pool hoặc chạy Android bằng source chưa được giữ đầy đủ. Dự toán này chưa bao gồm phần byte thay đổi source cap/reserve nếu được duyệt, nên phải kiểm lại sau khi cập nhật nhất quán.

Guard HostHealth 100 ms, writer/UI 200 ms, freshness 250 ms, metadata 100 MiB, sàn đĩa 10 GiB, fsync/đủ frame và mọi guard khác giữ nguyên. Không build/ký APK mới, không sửa candidate cũ, ENDURE hoặc bản bàn giao; không archive/reset journal.

Các thư mục test `planning/betaandroid05/codex-tmp-domain-*` được tạo và thu hồi sau từng ca kiểm capture; không giữ scratch ngoài repo, không tạo project copy hoặc dùng Docker.

## Phần chưa kiểm và điều kiện tiếp tục

Android forensic, trạng thái journal sau lỗi, native G1 và Android–SITL là **NOT RUN / NOT CHECKED**. Sau khi đóng gói được duyệt và admission thật đạt mới đọc nguội. Nếu journal vẫn OPEN hoặc có bất định thì dừng ở kết quả đó, không tự làm lifecycle. Chỉ khi domain, journal và qualification source đúng candidate đều đạt mới mở G1/SITL theo các cổng hiện có.

## Chứng cứ

- `planning/betaandroid05/TIP.md`, `ADR.md`: phạm vi và quyết định.
- `evidence/betaandroid05/tests02.json`: 65 kiểm với stdout/stderr/exit.
- `source-gate01.json`: closure nguồn dự kiến.
- `candidate-preview01.json`: từ chối đúng trần artifact, chưa tạo actor.
- `preservation01.json`: đối chiếu candidate giữ lại.
- `planning/betaandroid05/forensic.py`: driver đọc nguội hữu hạn.
- Nguồn dẫn xuất: `planning/betaandroid01/runtime/source/aeris_runtime/domain_contract.py`, `domain_forensic.py` và các điểm nối probe/runtime; chưa ghép vào candidate đã đóng băng.

**Disposition: READY cho code/mock trong phạm vi trên; NOT READY cho nghiệm thu Android/G1/SITL.**
