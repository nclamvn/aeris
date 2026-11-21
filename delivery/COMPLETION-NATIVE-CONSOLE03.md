# NATIVE-CONSOLE03

Đã xử lý thiếu 516 KiB `child_output` trong trần hiện có. Code, mock, bộ đọc candidate niêm phong và admission nguồn/host thật đã đạt. Lượt bootstrap thực tế dừng ở metadata entry trước khi mở SDK. Trạng thái vận hành: **NOT READY**.

## Phần đã hoàn tất

Console emulator SDK được ghi một lần thành raw gốc, giữ nguyên trần logic 500 KiB. Metadata chỉ giữ binding và receipt có giới hạn, với lease Guardian 8 KiB gắn đúng PID. Quyền Guardian được kiểm trước khi cấp lease, tạo file hoặc Popen. Không hoàn quỹ từ 45 lease lỗi cũ.

Quỹ được cấp trước từ các raw lane đã có trong chiến dịch, không lấy bớt trần AP:

| Phạm vi | Cần tối đa | Quỹ cũ |
| --- | ---: | ---: |
| Sáu bước bình thường, hai AP case và sáu console | 279.651.584 B | 829.443.840 B |
| Cận bảo thủ có thêm hai lượt sửa | 833.670.912 B | 1.105.925.120 B |

Cận hai AP case dựa trên `MetadataBudget.LIMITS['cases']`, được tick trước khi tạo case. Hai lượt sửa chỉ được tính dự phòng, không được tự động khởi chạy. Bộ tính nguồn hiện yêu cầu `child_output` đúng 2.080.768 B cho AP/backend, bằng số khả dụng; thiếu hụt còn 0 B.

Candidate duy nhất đã niêm phong:

- `planning/native-console03/runtime/polygon-capsule.zip`
- SHA-256: `b2efcc484696e60b45a69db85201d1f57a5d0860bee938b92455b58e0d045e7e`
- 21 delta, 59 member; source contract kiểm 223 file và 364 writer site.
- Artifact mới 28 KiB. Tổng theo guard 42.307.584 / 42.356.736 B, còn 49.152 B, giữ đủ dự phòng 5 MiB.

Hai giao dịch nén QA receipt không mất dữ liệu tiết kiệm 73.728 B để cấp quỹ cả candidate trước khi đóng gói. Byte/SHA, mode và mtime cũ giữ nguyên; thay đổi inode/flags vật lý được ghi nhận. Không tăng trần hoặc dùng dự phòng.

## Kiểm chứng và giới hạn bằng chứng

Mười ca trên MetadataBudget thật, chuỗi PID/PPID và pipe hệ điều hành với ngân sách mock đã kiểm: rỗng, đúng 500 KiB khó nén, vượt một byte, SDK giả lập exit 7, ghi ngắn, ghi 0, fsync lỗi, fsync quá hạn, lỗi xuất reference và thay inode cùng SHA. Các lỗi không được coi là đóng bình thường.

Sau đó chỉ thêm một kiểm tra quyền Guardian sớm. Bằng chứng byte delta tái dựng đúng source đã thử; các hàm drain/write/close/read không đổi. Source cuối được kiểm thêm: Root không có quyền bị từ chối trước mọi cấp phát; Guardian thật trong harness được chấp nhận; reservation lặp không tạo lease thứ hai; sai PID Guardian/SDK bị từ chối. Không gọi đây là mười lần chạy lại trên cùng toàn bộ file cuối.

Metadata quan sát tối đa: debit 8 KiB, binding 2.813 B, ledger 7.916 B logic / 8.192 B vật lý. Cận original và pending 128 KiB là cận source có sẵn, không phải đỉnh pending đã đo trực tiếp.

Bộ đọc ZIP thực tế, WorkbenchRuntime, APK/transport, profile mới, sáu driver qua `--inspect`, thứ tự đóng Guardian và nhánh raw retention đã qua kiểm. Các mock không chứng nhận SDK/Android hay nhiệm vụ bay.

## Admission thật và lượt thực thi

Lần screen đầu bị từ chối trước actor do tooling tạo tên coordinator thiếu hậu tố `specfix`. Bản sai và log được giữ. Bản đúng dùng nguyên 31.132 B mã, SHA không đổi, inode riêng và nlink 1; guard tự kiểm không bị nới.

Screen `admission-r1` đạt, exit 0: nguồn, SDK/profile, sáu khóa, metadata, artifact và dung lượng host đều đạt. Máy nhận AC; free đo tại screen 61.630.271.488 B. Đây là kết quả trước thực thi, không phải quyền chạy lại sau lỗi.

Đã mở đúng một giao dịch `fresh-install`, slot m7201. Writer registry đi qua PREPARED, SEALED, COMMITTED; 20.480 B phí registry được giữ. Sau đó bootstrap thất bại:

```text
MetadataBudget.admit_with_baseline
  -> MetadataBudget.admit
  -> metadata_campaign.claim
  -> Escrow.claim
TimeoutError: PUBLICATION_TOTAL_DEADLINE
```

Đối chiếu source niêm phong: đây là deadline **2 giây của metadata entry** được truyền vào Escrow claim, không phải writer 200 ms hay giới hạn 180 giây của toàn lượt. Tổng lượt quan sát 180,406 giây không đủ để quy kết thời gian từng chặng. Nhận định 200 ms ban đầu đã được đính chính.

Lượt này chưa mở Guardian/SDK, chưa boot Android, chưa cài APK, mở Activity hoặc chạy SITL. Profile đã chuẩn bị hai file ini/config; không được gọi là profile chưa dùng hoặc tái sử dụng như fresh. Slot chỉ có khóa ledger rỗng, chưa có ledger hoặc escrow. Root 20899 và controller 20551 đã kết thúc; raw capture hoàn chỉnh giữ 6.663 B stderr và SHA gốc.

Không chuyển sang bước kế tiếp hoặc chạy lại slot này. Bản niêm phong, registry, profile, log và prefix lỗi đều được bảo toàn. Không archive/reset hay khôi phục quyền.

## Bảo toàn và việc còn lại

Kiểm độc lập cuối: 13.583 file bảo vệ, 0 thiếu, 0 đổi SHA; 45 lease cũ tổng 6.563.842 B vẫn giữ, hoàn quỹ 0 B. ENDURE và candidate cũ không đổi byte. Guard 100/200/250 ms, entry 2 giây, inventory 2 giây, đủ frame, fsync trước sensor, speedup 1 và cap 500 ms giữ nguyên. Không build/ký APK mới, không production hoặc thiết bị thật.

Việc còn lại để đi tiếp là đo và sửa giao dịch metadata entry/claim trên đường thực tế trong hạn 2 giây. Một phép đo chỉ đọc cho thấy resolve/verify/compile candidate mất khoảng 0,90–0,98 giây mỗi lần; nó nằm trong đường gọi entry. Đây là nghi vấn có số đo, chưa phải phân rã nguyên nhân của lượt lỗi. Cần đưa công việc chuẩn bị nặng ra ngoài cửa sổ commit bằng snapshot niêm phong có ràng buộc nguồn và vẫn kiểm lại identity/quyền trong cửa sổ, thay vì tăng timeout hoặc tiếp tục mở lượt lỗi.

## Hồ sơ

- `planning/native-console03-qa/final-review.json`: fault coverage và giới hạn mock.
- `planning/native-console03-qa/sealed-consumers-result.json`: kiểm candidate thật.
- `planning/native-console03-qa/close-order-result.json`: kiểm thứ tự đóng.
- `planning/native-console03-budget/final-sealed-budget.json`: quỹ artifact/raw/metadata.
- `planning/native-console03/admission-r1.stdout`: screen host thật đã đạt.
- `planning/native-console03/fresh-install-execute-result.json`: lượt duy nhất, không tự retry.
- `evidence/betarc01/reports/native-console03-supervisor.terminal`: terminal và SHA raw capture.
- `planning/native-console03-qa/failed-m7201-independent.json`: trạng thái cuối và toàn vẹn.
- `planning/native-console03/bounded-diagnosis.json`: source/timing và phần nguyên nhân chưa đo.
- `planning/native-console03-qa/DEADLINE-ERRATUM.json`: đính chính deadline bằng source niêm phong, giữ báo cáo trước đính chính.

Không commit/push trong tác vụ này. Không tạo bản sao dự án hoặc scratch ngoài repository; fixture mock tạm đã được dọn bởi harness, log kết quả được giữ.
