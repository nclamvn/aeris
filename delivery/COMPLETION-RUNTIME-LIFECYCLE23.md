# LIFECYCLE23: mô hình ngân sách toàn vòng đời

**Source và mock đã hoàn tất trong các trần hiện có. Android–SITL chưa chạy vì admission dung lượng đĩa chưa đạt. Không tăng thêm quỹ.**

## Kết quả thực hiện

Đã thay mô hình fresh-install riêng lẻ bằng một đường source có ngân sách cho bảy vai trò theo thứ tự: cài mới → SDK cold boot 1 → SDK cold boot 2 → native G1 → archive-native → AUTO polygon → AUTO corridor. Các cổng candidate, genesis, firmware, SDK, quyền, preflight và nghiệm thu nhiệm vụ gốc vẫn bắt buộc khi thực thi. Mô hình metadata vẫn giữ toàn bộ21 vai trò; đây chưa phải bằng chứng chạy hết21 vai trò hay đạt beta10 phút.

1. **Raw và control dùng một mô hình chung.** Arena128 KiB giữ stdout từ đầu và stderr từ cuối, đọc lại đúng nguyên bản từng stream. Vẫn giữ cả giới hạn128 KiB cộng dồn và128 KiB mỗi vai trò. Giữ chỗ trước OS read, không đọc thêm một byte để thử quota. Hết quota phải ghi incomplete và dừng, kể cả process trả exit0.
2. **Control có upper bound xác định.** Context/cursor/intent/result của toàn bảy bước có bound7680 byte trong8 KiB; terminal độc lập vẫn4 KiB. Tổng arena128 + control8 + terminal4 =140 KiB, cộng đúng1 MiB chẩn đoán cũ =1164 KiB. Không dùng tỷ lệ nén quan sát được để chứng minh.
3. **Baseline được ghi qua ngân sách thật.** Workbench dùng Inventory → claim/giữ quỹ owner campaign → ghi/fsync/đọc lại original → kích hoạt. Chưa hoàn tất thì actor, attach và writer thông thường bị chặn. Lỗi sau khi lưu kích hoạt, kể cả lỗi ghi poison tiếp theo, không tạo lại quyền từ file trông như LIVE.
4. **Một quỹ được chuyển tiếp qua vòng đời.** Không đặt lại remaining giữa các vai trò. Hồ sơ attempt/case mới dùng bố trí phẳng, giữ nguyên nội dung canonical và các guard số lượng. Bound cả21 vai trò là956 KiB trong owner campaign1 MiB, gồm một nhánh baseline lớn128 KiB. Kiểm lượng bằng các bộ ghi thật trong mock đo debit420 KiB,43 checkpoint,21 liên kết ledger; normal-close trong phép kiểm này được mô hình hóa và không phải SDK/native closure thật.
5. **Bỏ phép cộng trùng cùng file vật lý.**10 manifest active, tổng1.024.000 byte cấp phát, đã nằm trong artifact union nhưng bị cộng thêm vào metadata. Chỉ bỏ khoản cộng trùng khi đúng đường dẫn và toàn bộ stat khớp trong cùng cut. Các file vẫn trong graph, vẫn đọc/kiểm SHA hiện tại, vẫn chịu trần artifact; không thay kiểm hiện tại bằng ASOF. Các ca thiếu observer, stale stat, file khác cùng nội dung, symlink và hardlink không nhận credit.
6. **Bỏ kiểm source tĩnh khỏi khóa ledger.** Đo thật cho thấy require_closed_contract mất2,435540 và2,333961 giây. Kiểm này nay chạy ngoài khóa; khi vào khóa phải đọc trạng thái mới và kiểm lại source epoch/danh tính/phase/quyền. Không khôi phục counter cũ hay dùng cached PASS. Guard100/200/250 ms và hạn giao dịch2 giây không tăng.
7. **Đóng lỗi giữ đúng nguyên nhân và mức chắc chắn.** Sau lỗi raw/cursor/result, terminal giữ nguyên nhân đầu tiên, lỗi control phụ, counts/SHA received/captured/durable, EOF và result-commit. Không gọi cursor là bằng chứng đã nhận byte và không diễn giải sparse zero thành dữ liệu quan sát. Journal ACTIVE/ghi dở không tự tiếp tục hoặc cấp lại quyền.

## Ngân sách đọc thật trên source cuối

Đây là báo cáo SOURCE_ONLY trước actor, không phải receipt thực thi. Raw stdout gốc được lưu nguyên văn, không tái tạo sau phép kiểm.

| Miền | Kết quả |
| --- | --- |
| Metadata hiện tại + future + diagnostic còn lại |41.984.000 +62.783.488 +143.360 =104.910.848 /105.906.176 byte |
| Metadata còn dư |995.328 byte =972 KiB |
| Chẩn đoán cũ + future toàn bảy bước |1.048.576 +143.360 =1.191.936 byte =1164 KiB |
| Artifact hiện tại + dự phòng gốc |33.353.728 +6.291.456 =39.645.184 /41.943.040 byte |
| Owner campaign bound |978.944 /1.048.576 byte |
| Đĩa tại lần source audit |34.076.753.920 <35.197.598.080 byte |
| Đĩa tại lần Contractor kiểm lại |33.659.633.664 <35.197.598.080 byte, thiếu1.537.964.416 byte, khoảng1,43 GiB |
| Đĩa tại lần chốt cuối |33.489.788.928 <35.197.598.080 byte, thiếu1.707.809.152 byte, khoảng1,59 GiB |

Quỹ metadata, chẩn đoán và artifact đã đạt. Blocker còn lại của admission là `diskWholeAdmitted`. Dung lượng là quan sát host tại thời điểm đọc, có thể thay đổi; không lấy số cũ làm quyền launch.

Contractor kiểm lại các hằng guard/owner/counter với CAMPAIGN22: bằng nhau. Giữ metadata101 MiB, artifact40 MiB và6 MiB dự phòng, HostHealth100 ms, writer200 ms, freshness250 ms, speedup1, catchup500 ms, không bỏ frame, fsync trước sensor, cùng các guard nguồn/đĩa/source/quyền khác.

## Kiểm chứng cuối

- Contractor chạy đúng22 phương thức kiểm riêng biệt: **22/22 PASS,57,785 giây**. Trong đó13 phương thức do QA độc lập viết. Không cộng các lần thử fixture/import/assertion ban đầu vào số PASS.
- Bao phủ mọi prefix0..7, normal stdout gần1,7 KiB mỗi bước để vượt giả định8 KiB cũ, quota+1, exit0 nhưng chưa EOF, byte0, dữ liệu khó nén, partial pwrite/fsync, cursor fork, sửa range đã commit, result-write poison và nguyên nhân IO bị lỗi CRC che khuất.
- Terminal có bound3840/4096 byte; child-failure tự chứa có bound3084/4096 byte; logical hard8 KiB giữ nguyên.
- Bootstrap/carry/quota/fault dùng Budget, Inventory, Escrow và publisher thật ở chế độ mock. Transport dùng pipe/process và H13 DATA fixture; không giả kết quả admission/claim/write thành PASS. Những fixture này không phải native hay bay thật.
- Source cuối:194 file runtime,18 helper,376 pin,306 điểm ghi,14 owner. So với307 điểm cũ: bỏ2 mkdir attempt/case, thêm1 open publisher baseline có owner.16 frozen leaf giữ nguyên.
- Kiểm SHA toàn source/helper/pin sau seal đạt. Đối chiếu21 vùng/file bảo vệ đầu/cuối không khác nội dung, mode hoặc tập đường dẫn, gồm source/CAMPAIGN22/candidate cũ và ENDURE. Toàn bộ thư mục fixture đã dọn; không tạo bytecode, dependency, build cache hoặc scratch copy ngoài repo.

## Chưa chạy và giới hạn

Chưa tạo candidate C0, profile/AVD, authority capsule hay mở Android–SITL mới. Chưa có nghiệm thu SDK cold boot, native G1, AUTO polygon/corridor hoặc chuyến tích hợp10 phút cho source này. Không ký production và không sửa source/candidate/ENDURE cũ.

Baseline normal12 KiB là profile workload đã khai báo cho AVD được chọn, không phải tuyên bố mọi AVD đều nhỏ như vậy. Original tới128 KiB vẫn được giữ bằng lease có sẵn; nếu vượt profile normal thì dừng trước actor. Owner lỗi không được hoàn quỹ và không tự retry/archive/reset.

Trạng thái: **SOURCE/MOCK READY; RUNTIME NOT READY do guard đĩa.** Mô hình ngân sách đã được sửa và kiểm trong trần, nhưng chưa được gọi là beta stable hay nghiệm thu trên Hera.

## Hồ sơ và cách kiểm lại

- Source manifest: `planning/betasimrc02/runtime-lifecycle23/source-manifest.json`
- SHA256: `e4ce9099b033aa9c57e86d6cf1f4780a4155f3d7e8cfee025b6264059a100904`
- Source-only audit gốc: `planning/betasimrc02/runtime-lifecycle23/qa/source-only-audit.json`
- SHA256 audit: `80c2f9159642ab128893ff75ba1b6e006b2543d329adb635f6ed1096e28e2210`
- Provenance: `planning/betasimrc02/runtime-lifecycle23/qa/source-only-audit.provenance.json`
- Quyết định và phạm vi: `docs/ADR-RUNTIME-LIFECYCLE23.md`, `delivery/TIP-RUNTIME-LIFECYCLE23.md`.

Lệnh đọc admission: `python3 -I -S -B planning/betasimrc02/runtime-lifecycle23/campaign_admission.py --goal corridor`. Exit2 là bị chặn, không phải quyền launch. Chỉ sau admission mới đạt ở thời điểm chạy mới đóng gói và đi theo chuỗi gốc; không sửa source đã seal hoặc chạy lại `--seal` để lách gate.
