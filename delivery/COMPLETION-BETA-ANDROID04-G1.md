# BETA-ANDROID04: hai cold boot đạt, G1 còn lỗi tích hợp native

Ngày 07/11/2026. **Hai cold boot PASS. G1 FAIL; Android–SITL NOT RUN. Chưa đạt beta stable.**

Máy đã nhận AC thật. Đã đo lại admission, chạy tiếp m2302 trên nguyên candidate/APK/AVD của m2301, kiểm byte gốc và normal closure rồi mới mở g110. Không đổi guard hoặc dùng kết quả của candidate khác.

## Kết quả thực

| Cổng | Kết quả |
| --- | --- |
| m2301, cold boot thứ nhất | PASS: private/genesis nguyên byte, exit 0 |
| m2302, cold boot thứ hai | PASS: boot UUID khác lượt đầu, private/genesis nguyên byte, exit 0 |
| G1 g110 | FAIL: adapter đọc thuộc tính `application_domain_ref` chưa được khởi tạo khi ghi quan sát native đầu tiên |
| Android–SITL g201 | NOT RUN: chưa có nghiệm thu G1; slot chưa tạo |

Candidate: `f8804d3a1aaee331b8309f0820427d785bc4fd5bc2e4e0e8a4a562f1df15cd96`.

APK SHA256: `6ead6b3d0173d94a35c77d60748225bf10fb337fc1ed60eee389f1e3c7b8d20f`, không build hoặc ký lại.

Hai boot độc lập:

- m2301: `d1357695-b69a-4d4c-89ad-279a60aba157`.
- m2302: `ad9b51aa-f70d-4b65-a74f-ecebbbe1b9a6`.

Đã replay các command/TAR gốc, registry head, application UID/APK, sync, yêu cầu dừng console, audit và closure. Cả hai emulator, Guardian và root driver đều exit 0. Chưa cấp quyền điều khiển hoặc thực hiện chuyến bay.

## Trạng thái IPC

Bộ đếm trao đổi client ghi 727, 822 và 671 lần tương ứng m2301/m2302/g110; không có first-failed-sequence IPC. Maximum completed exchange lần lượt 17,58 / 70,86 / 64,89 ms, đều dưới 100 ms. Những mẫu maximum đã bị vòng diagnostic thay thế, nên các số này là counter toàn lượt, không phải replay đầy đủ raw của từng maximum. Không dùng chúng làm bảo đảm hard realtime hoặc vận hành dài hạn.

Cấu hình ưu tiên luồng server được đối chiếu lại trong trace gốc: native thread ID khớp các server row giữ lại, class yêu cầu và quan sát đều USER_INTERACTIVE 33. Các guard PID, socket/source/challenge, whole exchange 100 ms, writer 200 ms và freshness 250 ms giữ nguyên. Lỗi g110 lần này không phải IPC timeout.

## Lỗi G1 chính xác

Trong `product_native09.py`, bằng chứng `application_domain_ref` chỉ được tạo bởi `install_selected()`. Driver fresh ở `planning/betaandroid02/runtime/native.py` dùng đường kiểm genesis và cold TAR mới, không gọi nhánh thiết lập domain cũ đó. Khi gọi `start()`, Activity đã được mở; `status()` đọc snapshot thành công rồi lỗi khi ghép proof có trường chưa tồn tại.

Đây là thiếu hợp đồng tích hợp giữa **fresh bootstrap và adapter quan sát**, không phải sửa bằng cách gán `None` cho hết lỗi. Nhánh cũ đồng thời đòi dữ liệu ứng dụng legacy, nên không được gọi giả hoặc bỏ qua verifier để đạt G1.

Snapshot cuối được đọc từ command gốc exit 0, capture complete:

- PID Android 2058, process epoch `0af5c498234b44a68bdc6e6d816d90e8`.
- Input chưa configured, không pending, sequence 0.
- Journal generation `bdee3859dfc841aaaa1e5e92e918e06d`, 23 byte, 0 record, trạng thái quan sát lúc đó OPEN, chưa durably drained.

Đây là snapshot trước khi producer mất, không phải TAR nguội sau lỗi hoặc bằng chứng journal đã đóng. Không suy từ 0 record ra an toàn để tự đóng, archive, xóa hay reset. Giữ AVD và toàn bộ dữ liệu cho bước xác minh tiếp.

## Phạm vi còn thiếu và cách sửa tiếp

Trước lượt G1 mới cần hoàn thiện một đường admission native có kiểu rõ ràng:

1. Tạo và cold-verify bằng chứng domain cho profile fresh từ các original package/APK/private-path/genesis; giữ nhánh legacy riêng và kiểm đầy đủ.
2. Chặn `start()` trước khi mở Activity nếu domain chưa được xác minh, để lỗi thiếu prerequisite không phát sinh journal mới.
3. Đọc nguội, xác minh producer đã mất và trạng thái journal của g110 trước mọi quyết định lifecycle. Không tự archive hoặc làm lại genesis.
4. Kiểm mock cả đường fresh và legacy, sau đó candidate/slot mới theo đúng guard. Không ghi đè hoặc chạy lại g110; không cấp G1 từ hai SDK boot đơn thuần.

Bản sửa domain này chưa được ghép hoặc nghiệm thu trong lần chạy hiện tại. Không tuyên bố hành trình khảo sát → preflight → Fly → review đã đạt; lỗi xuất hiện ở quan sát native đầu tiên.

## Bảo toàn và vệ sinh

47 manifest và 7.601 tham chiếu source/external/retained được đối chiếu, không thấy sai SHA hoặc đường dẫn thiếu trong phạm vi đó. Candidate hiện tại load lại thành công. Không sửa source/app gốc, candidate cũ, ENDURE, bản bàn giao hoặc receipt lỗi.

Các PID emulator, Guardian, power helper và companion Node của ba lượt đã kết thúc. G110 được ghi đúng là failed disposal, không đổi exit 1 thành normal closure. Không mở AP/SITL, ARM/AUTO hoặc lệnh payload. Không phát acceptance G1, không tự retry và không ký mới.

Artifact vẫn 23.834.624 / 24.117.248 byte; metadata 100 MiB, sàn đĩa 10 GiB và mọi guard khác giữ nguyên. Không tải dependency, tạo project copy/builddir hoặc dùng Docker. Không có scratch mới cần dọn trong lần tiếp tục này.

Kiểm do một agent thực hiện; không có tuyên bố QA độc lập. Các kiểm mock trước đó không chứng nhận hành trình native vừa thất bại.

## Chứng cứ

- `evidence/betaandroid04/two-cold-verification01.json`: replay/closure của cặp cold boot cùng candidate.
- `sdk-m2302-run01-console.json`: root driver lượt hai, stdout/stderr và exit 0.
- `g1-admission01.json`, `g1-run01-console.json`: admission và log lỗi G1 đầy đủ.
- `g1-failure-diagnosis01.json`: command/snapshot gốc và nguyên nhân thiếu prerequisite.
- `verification02.json`: closure, IPC, kiểm bảo toàn và PID cuối.
- `evidence/betarc01/m2301`, `m2302`, `g110`: toàn bộ original command/trace/TAR và closure.

**Disposition:** bảo toàn cặp boot đã đạt và g110 thất bại; G1/SITL tiếp tục khóa đến khi hợp đồng domain và dữ liệu journal sau lỗi được xử lý có bằng chứng.
