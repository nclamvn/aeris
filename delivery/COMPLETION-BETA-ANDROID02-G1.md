# BETA-ANDROID02: qualification native G1

Ngày 07/11/2026. **PARTIAL / NOT READY cho G1.** Đã triển khai adapter qualification cho profile cài mới, kiểm mock và chạy Android thực. Một cold boot đã đóng bình thường; cold boot thứ hai bị guard IPC 100 ms từ chối. Chưa mở Activity G1 hoặc Android–SITL. Không tuyên bố beta stable.

## Kết quả sản phẩm

APK development hiện có được giữ nguyên byte, không ký lại. Qualification mới ràng buộc đúng candidate, APK, AVD, boot UUID, UID thật 10126 và genesis đã thu từ Android, thay các giả định UID/8-journal của bản legacy bằng hợp đồng fresh riêng. Registry vẫn kiểm chuỗi hash, high-water, pending, byte AJ02 và disposition; không tự archive hoặc khôi phục quyền.

Candidate được kiểm cuối: `f25421039bbc61698b22e426ba1b88d6d47f820776adcce5ac9f479633826cb8`.

APK SHA256: `6ead6b3d0173d94a35c77d60748225bf10fb337fc1ed60eee389f1e3c7b8d20f`.

Candidate chứa 165 file nguồn runtime. Nguồn APK không đổi. Artifact dùng 22.614.016 / 23.068.672 byte, tính cả các pool cũ. Admission trước các lượt đã đạt; dung lượng đĩa không phải lỗi chặn của lượt cold boot thứ hai.

## Các cổng đã kiểm

| Cổng | Kết quả | Bằng chứng / giới hạn |
| --- | --- | --- |
| Adapter và mock/replay | PASS trong phạm vi 24 ca | Genesis/registry, boot và định danh, không phục hồi quyền, bộ đối chiếu đóng SDK; không thay bằng chứng UI thực |
| Candidate / nguồn giữ lại | PASS | Bốn candidate được load lại bằng package của chính nó; 45 manifest, 7.212 tham chiếu source/external/retained đều khớp |
| Android cold boot m2001 | FAIL, giữ nguyên | Dữ liệu private còn nguyên, nhưng đường đóng vẫn tìm báo cáo SDK định dạng cũ; Guardian exit 1 |
| Android cold boot m2101 | PASS | Boot mới `75137520-4117-44c2-ac1c-e08536ed16fe`; hai mẫu cách 30 giây, TAR/private nguyên SHA, emulator/Guardian/root exit 0; replay lại cả yêu cầu dừng và audit gốc |
| Android cold boot m2102 | FAIL, giữ nguyên | Phản hồi IPC HostHealth 121.442.459 ns, vượt 100.000.000 ns. Challenge/identity đúng; lỗi không được bỏ qua |
| Hành trình native G1 g110 | NOT RUN | Điều kiện hai cold boot đạt trên cùng candidate chưa đủ; slot chưa tạo |
| Android–SITL ngắn g201 | NOT RUN | Chưa có nghiệm thu native G1 đúng candidate |

Không cộng cold boot m1905 của candidate cũ vào cặp qualification mới. Không dùng m2001 hay m2102 thất bại làm bằng chứng đạt. Không chạy lại hoặc ghi đè slot đã dùng.

## Hai sửa lỗi có đối chứng

1. Khi thay slot thực thi, bộ kiểm kê trước đó coi m1701/m1702/g109 là thư mục ngoài phạm vi. Nhánh mới giữ danh sách storage hữu hạn riêng với danh sách được phép thực thi. Toàn bộ byte lịch sử vẫn được đếm, không cấp quyền chạy lại slot cũ.
2. Driver fresh ghi `fresh-sdk.json`, còn bước đóng Guardian chỉ đọc `coldboot-h13.json`. Đã tái hiện lỗi từ m2001 và nối bộ đối chiếu fresh vào cùng bước đóng. Nhánh này kiểm lại nguồn APK/candidate, mẫu boot và TAR từ command gốc trước khi cho dùng boot identity. Quy tắc kiểm peer, một yêu cầu dừng, hạn 25 giây, exit 0, sync và audit không đổi. m2101 xác nhận bản sửa hoạt động trên Android.

## Chẩn đoán lượt m2102

Client và server giữ được cùng nonce và đúng byte request/response. Trao đổi số 550 mất **121,44 ms**. Không sai challenge hoặc source/campaign binding. Đoạn từ bắt đầu đến kết thúc xác minh peer PID mất **79,20 ms**; riêng đoạn C được ghi nhận khoảng **1,69 ms**. Chờ nhận phản hồi khoảng **41,84 ms**. Các đoạn có thể lồng nhau; không cộng chúng như số liệu độc lập.

Đây là bằng chứng thời gian tại các đoạn được giữ lại. Chưa chứng minh nguyên nhân gốc là host scheduler, GIL hoặc tải của tiến trình khác. Không gọi lỗi này là mất GPS, sai APK, thiếu dung lượng hay hỏng private journal. Phần việc tiếp theo phải đo/sửa đúng đường IPC này, giữ hạn 100 ms, rồi dùng cặp slot mới trên candidate mới nếu thay mã; không mở chuyến bay khi qualification còn thiếu.

## Bảo toàn và dừng đúng phạm vi

Giữ HostHealth 100 ms, writer/UI 200 ms, freshness 250 ms, sàn đĩa 10 GiB, artifact 22 MiB, metadata 100 MiB, đủ frame, fsync trước sensor, speedup 1/cap 500 ms. Không đổi app/source gốc hoặc candidate cũ; chỉ sửa staging cô lập và tạo candidate dẫn xuất. Không sửa ENDURE, bản bàn giao hoặc receipt lịch sử. Các lỗi trong lượt mới được giữ nguyên, không sửa thành PASS.

Đã kiểm các PID emulator, Guardian và power helper của ba lượt; không còn tiến trình thuộc tác vụ. Không có AP, lệnh bay, ảnh thực hoặc quyền điều khiển được tạo. Không build/ký APK mới, không tải dependency, không tạo bản sao project hay thư mục build tạm, không dùng Docker.

Kiểm chứng do một agent thực hiện, không có tuyên bố QA độc lập. Nghiệm thu native UI/persistence và bay chưa chạy là **NOT CHECKED**, không phải đạt ngầm.

## Chứng cứ để tiếp tục

- `evidence/betaandroid02/candidate03.json`: candidate/APK được chọn.
- `evidence/betaandroid02/source-gate05.json`: closure nguồn và các ngân sách giữ nguyên.
- `evidence/betaandroid02/tests-final01.json`: log 24 kiểm mock/replay cuối.
- `evidence/betaandroid02/sdk-m2101-run01-console.json`, `sdk-m2102-run01-console.json`: stdout/stderr và exit thực.
- `evidence/betarc01/m2001`, `m2101`, `m2102`: command gốc, TAR/registry và các closure.
- `evidence/betaandroid02/ipc-diagnosis01.json`: đối chiếu trace client/server từ byte gốc.
- `evidence/betaandroid02/verification01.json`: kiểm candidate, tham chiếu, replay/closure và PID cuối.

**Disposition:** giữ candidate và bằng chứng; không chạy G1/SITL qua cổng thiếu. Qualification G1 vẫn NOT READY cho đến khi đủ hai cold boot bình thường và hành trình native được kiểm thật.
