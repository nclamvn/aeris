# BETA-ANDROID03: pipeline IPC và hai cold boot mới

Ngày 07/11/2026. **PARTIAL / NOT READY cho G1.** Đã sửa pipeline, đóng gói candidate trong trần23 MiB được duyệt, chạy hai slot Android mới. m2201 đạt cold replay và normal exit 0; m2202 bị guard100 ms chặn do receive timeout. G1 và Android–SITL chưa mở.

## Đã triển khai

Client gửi truy vấn chỉ đọc nonce+instance ngay sau connect, rồi kiểm kernel peer PID trước khi đọc/chấp nhận phản hồi. Không gửi lệnh, quyền điều khiển, payload/input hoặc credential. Phép đo100 ms vẫn bao trọn trao đổi; socket inode, PID, source/campaign binding, challenge, sampler/audit và freshness vẫn bắt buộc. Profiler và raw buffer giữ nguyên. Không trừ thời gian đo hoặc bỏ frame.

Trên Darwin, server giữ kết nối sau khi gửi reply cho đến khi client đóng, với socket timeout100 ms hiện có, để LOCAL_PEERPID vẫn kiểm được kết nối sống. Mất kết nối hoặc sai peer vẫn bị từ chối, không dùng PID cache hay fallback. Trace version4 kiểm thứ tự mới; vẫn đọc bản ghi gốc v2/v3, từ chối relabel.

Chỉ nâng artifact22→23 MiB theo quyền người dùng, đồng bộ central cap và reserve trong dự toán. Metadata100 MiB, sàn đĩa10 GiB, HostHealth100 ms, writer200 ms, freshness250 ms, speedup1/cap500 ms, fsync trước sensor và toàn bộ guard khác không đổi. Mọi pool cũ vẫn được tính.

Candidate: `f9d913d792221cdcf06686ee8ac17a64cd5cc934085498d28f5e5d5c0bf4c8 ca` (165 file nguồn runtime).

APK SHA256: `6ead6b3d0173d94a35c77d60748225bf10fb337fc1ed60eee389f1e3c7b8d20f`, giữ nguyên byte, không ký lại.

Artifact thực:23.248.896 / 24.117.248 byte. Preflight ban đầu vượt trần22MiB152KiB được giữ riêng trong `packaging-admission01.json`; đó là hồ sơ trước quyền nâng trần, không phải kết quả admission cuối. Admission từng lượt Android mới đã đạt trước launch.

## Kiểm đã chạy

| Phép kiểm | Kết quả và phạm vi |
| --- | --- |
| Mock/replay | 33 ca đạt:9 IPC/order/guard/cold-format,10 registry,10 SDK identity/replay,4 shutdown |
| Đối chứng thứ tự IPC | AF_UNIX/kernel PID thật với health mock và cùng70 ms peer wait/40 ms server wait. Bản gốc0/5 đạt,116,08–120,80 ms; bản mới5/5 đạt,74,97–75,74 ms |
| m2201, cold boot 1 | PASS. Boot mới `ce1ff7c6-6496-4ada-b000-635fee6782aa`; mẫu cách30 giây, private TAR/genesis nguyên byte; sync, console-stop, emulator/Guardian/root exit 0 được replay lại |
| m2202, cold boot 2 | FAIL, giữ nguyên. Timeout chờ phản hồi trong giai đoạn chờ Android ready; chưa hoàn thành cổng cold qualification |
| G1 g110 | NOT RUN, slot chưa tạo, vì thiếu cặp cold boot đạt |
| Android–SITL g201 | NOT RUN, vì G1 chưa đạt |

Bộ đếm toàn lượt m2201 ghi maximum completed exchange46.896.125 ns; mẫu raw tương ứng đã bị vòng diagnostic thay thế nên đây là số từ counter, không phải replay đầy đủ raw lớn nhất. m2202 có completed maximum14.609.208 ns nhưng counter đó **loại các timeout chưa có exchange_end**; tuyệt đối không dùng14,6 ms để che lượt thất bại.

## Lượt thất bại mới đã làm rõ điều gì

m2202 client 208 gửi đủ95 byte truy vấn và kiểm đúng Guardian PID; peer interval khoảng0,29 ms. Client không nhận byte response nào, receive span khoảng115,98 ms rồi từ chối. Không có phản hồi nào được chấp nhận sau lỗi.

Server 208 bắt đầu bản ghi khoảng115,79 ms sau client connect hoàn tất. Khi kiểm peer, requester đã đóng nên server không đọc được nonce, kernel trả lỗi kết nối và không thể join byte request/response của lần này. Vì vậy đây là **server phục vụ muộn**, không phải challenge sai, lỗi private TAR hoặc độ trễ của client peer check cũ.

Audit inventory gần nhất không trùng cửa sổ lỗi; chưa đủ bằng chứng để quy nguyên nhân cho metadata scan, profiler, GIL hoặc host scheduler. Đối chứng profiler trước đó chỉ đo chi phí microsecond và không tái hiện stall100 ms; không coi profiler là nguyên nhân đã được chứng minh.

Bản sửa chứng minh đã bỏ chờ nối tiếp và một cold boot thực đạt. Nó chưa chứng minh giải quyết hoàn toàn độ trễ phục vụ trên host này. Theo giới hạn một cặp thử đã chốt trong TIP, không mở thêm slot để thử may rủi, không hạ guard và không cấp G1 từ kết quả một boot.

## Bảo toàn

Đã đối chiếu46 manifest và7.406 tham chiếu source/external/retained, không thấy sai SHA hoặc đường dẫn thiếu trong phạm vi đó. Candidate gốc, candidate trước và candidate mới đều được load lại bằng package nguồn của chính nó. Điều này không thay kiểm mọi file Git hoặc chứng minh sự hiện diện liên tục của đường dẫn lịch sử.

Các PID emulator, Guardian và power helper của m2201/m2202 đã kết thúc. Activity native, AP/SITL, lệnh ARM/AUTO chưa được mở. Không có authority restore, archive, automatic retry hoặc chữ ký APK mới. Không sửa ENDURE, source/app gốc, candidate cũ, hồ sơ lỗi hay bản bàn giao.

Không tải dependency, không tạo bản sao project hay builddir mới, không dùng Docker. Các thư mục socket mock trong checkout đã được thu hồi sau từng ca. Kiểm chứng do một agent thực hiện; không có tuyên bố QA độc lập. LLM baseline không áp dụng cho transport xác định này.

## Chứng cứ

- `planning/betaandroid03/TIP.md`, `ADR.md`: giả thuyết, quyết định và giới hạn.
- `evidence/betaandroid03/artifact23-authorization01.json`, `candidate01.json`, `source-gate02.json`: quyền nâng trần và candidate thực.
- `tests01.json`, `pipeline-experiment01.json`, `observer-experiment01.json`: mock/replay và đối chứng, không thay qualification Android.
- `sdk-m2201-run01-console.json`, `sdk-m2202-run01-console.json`: log root đầy đủ.
- `evidence/betarc01/m2201`, `m2202`: command/trace/private originals và closure.
- `ipc-timeout-diagnosis02.json`, `verification02.json`: chẩn đoán timeout gốc, bảo toàn và PID cuối.

**Disposition:** chưa đạt G1/beta; giữ candidate và bằng chứng, không mở flight. Bước điều tra tiếp phải xác định vì sao server accept được phục vụ muộn hơn100 ms, trước khi chọn thay đổi tiếp theo hoặc tiêu thêm lượt Android.
