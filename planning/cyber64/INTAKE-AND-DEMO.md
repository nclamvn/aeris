# CyberHawk · Intake và demo theo gate

15/10/2026 · Kế hoạch đề xuất, chưa phải lịch cam kết hoặc ủy quyền bay. Không gửi email hay liên hệ khách trong lượt này.

## Thông tin cần nhận trước

| Ưu tiên | Cần xác nhận | Chủ thể cung cấp dự kiến | Chặn việc gì |
|---|---|---|---|
| 1 | Formal must/nice list, người nghiệm thu, ngày họp và ngày demo thực | Devin / CyberHawk; theo action item trong ghi chú | Chốt scope, lịch và sign-off; không suy năm từ “next year” |
| 1 | Exact Phase One model/firmware/lens, mount/interface hiện tại; biến thể trong 5–7 camera | CyberHawk equipment team | Compatibility matrix CH02–06; không cần công khai serial |
| 1 | SDK/API/license, reference commands/raw feedback, quyền tiếp cận giao diện camera, gimbal và cấu hình điện/cơ | RtR payload + camera vendor/customer theo quyền truy cập | Adapter Phase One và bench; không dùng source RAGAS |
| 1 | Hai người dùng hai tay cầm nào; pilot/camera/gimbal scopes; cách bàn giao, override, pilot-loss và payload-loss | RtR flight safety/radio + CyberHawk operators | CH08–11; không tự chọn hành vi in-flight |
| 1 | HERA/HeraHub as-built, firmware, OS/ABI, radio/network/video topology và authenticated endpoint policy | RtR engineering | Cài native, hai station, HIL và video |
| 1 | NDAA checklist/phạm vi cụ thể và người có quyền chấp thuận; yêu cầu khác của procurement nếu có | CyberHawk/PG&E procurement + RtR compliance | CH01; không coi tuyên bố bán hàng là chứng nhận |
| 1 | Tổ hợp payload bắt buộc ngày demo; mass/CG/power/link/thermal envelope và swap procedure | RtR systems + CyberHawk | CH12–15; phân biệt thay tải với nhiều tải đồng thời |
| 1 | “M4E/X10” chỉ chất lượng/chức năng tương đương hay một cụm sensor muốn tái sử dụng? | CyberHawk inspection/equipment | CH19; không giả định tháo camera từ drone khác |
| 1 | Benchmark 45+ phút: setup, nguồn benchmark, pin, Starlink, route, gió, reserve, start/end và số lượt nghiệm thu | CyberHawk + RtR flight test | CH07; chưa phải cam kết đã đạt |
| 1 | Các thao tác/ảnh inspection cần thiết, khả năng camera phải điều khiển, tiêu chí ảnh/video và mức độ tự động | CyberHawk inspector/pilot | CH03–06/17/20/21; không bịa tolerances |
| 2 | Starlink role (control/video/data), phần cứng/mount/power và loss/recovery policy | RtR link engineer + customer | CH25 và endurance |
| 2 | Thermal/corona/LiDAR model và output/calibration/datum/sync tiêu chuẩn của từng hợp đồng | Customer specialists + RtR | CH16–18; lên P0 nếu formal must |
| 2 | Bộ kit đầy đủ, backpack/Jeep, giới hạn khối lượng và setup; môi trường và phạm vi obstacle sensing thực | Customer field team + RtR | CH22–24; không suy wire protection hoặc rain rating |
| 2 | Data residency/offline/upload destinations, storage/retention và receiver formats | Customer IT/recipient | CH26–27; không tự truyền dữ liệu khách |
| 2 | Installer/update/signing/support/training; lead time có inventory/throughput và cấu hình | RtR release/commercial/manufacturing | CH28–30; estimate trong ghi chú chưa là binding promise |

Người cụ thể của RtR và ngày cung cấp chưa được giao. Lưu câu trả lời có người xác nhận/ngày/source/configuration ID; thay đổi requirements tạo revision mới, không sửa bằng chứng cuộc họp hoặc PASS lịch sử. Chưa có câu trả lời không chặn việc thiết kế schema/mock; chặn kết luận tương thích và code tích hợp phụ thuộc API thật.

## Kịch bản trình diễn đề xuất

| Gate | Nội dung | Bằng chứng và điều kiện chuyển gate |
|---|---|---|
| G0 · Chốt cấu hình | Giới thiệu một cấu hình HERA + Phase One + hai operator, danh sách must/bonus và phạm vi demo | Signed configuration/criteria sheet; procurement status/unknowns công khai. Chưa đạt không được nói “đủ thay DJI” |
| G1 · Engineering replay | Chọn payload, camera/gimbal command/result, tranh quyền, sai mục tiêu, loss/reboot, review | Nhãn mock/replay/SITL rõ; hashed raw corpus. Có thể chuẩn bị trước SDK; không thay nghiệm thu physical |
| G2 · Disarmed bench | Đúng camera khách trên đúng gimbal; hai tay cầm, actual input/video, exposure/file, nhận diện nhiều payload | Independent physical observations + originals + receiver trace; model/firmware/mix được pin; chưa đạt thì CH tương ứng NOT_CHECKED/FAIL theo dữ liệu |
| G3 · HIL faults | Tranh quyền/late ACK/wrong target, mất từng station/link, reboot, stale feedback và workspace restart | Approved role/loss policy; receiver-side audit, no unintended command/no restored authority; independent reviewer ký gate |
| G4 · Controlled inspection | Pilot bay manual/assisted được phê duyệt; operator framing/capture; actual inspection asset và media review | Chỉ sau bench/HIL và safety/flight authorization riêng. Original images/actual pose/time và observer log. AUTO chỉ thêm sau CH20 đóng, không bypass Home guard |
| G5 · Configuration envelope | Nếu thuộc must: tổ hợp tải, Starlink và 45+ min, kit deployment/environment | Test protocol và approved reserve/weather; mọi lượt giữ nguyên. Không dùng flight không tải thay payload benchmark |
| G6 · Receiver/customer acceptance | Gói inspection được nhập/kiểm ở bên nhận; crew thao tác; sign-off/exceptions và hỗ trợ | Customer approver quyết theo ma trận. Must chưa kiểm/chưa đạt → chưa operational acceptance; bonus có thể deferred theo thỏa thuận |

Nếu deadline đến trước gate vật lý, trình bày G1 là engineering demo và ghi rõ giới hạn; không đổi nhãn thành nghiệm thu HERA. Không dùng đồ họa 3D/âm thanh hay ACK để chứng minh ảnh thật, camera compatibility hoặc năng lực bay. Demos manual, assisted và AUTO có kết quả riêng; tower automation chỉ là khả năng tiềm năng trong ghi chú.

## Lược đồ hồ sơ mỗi phép kiểm

`testId, criterionId, criteriaRevision, agreedBy, configurationSha256, aircraft/firmware/controller/payload IDs, operatorRoles, clockSource, setup, rawArtifacts+SHA, expected, observed, independentComparison, result, exceptions, reviewer, signoff`.

Không đưa serial/key/tọa độ nhạy cảm vào bản trình bày công khai. Giữ record internal theo quyền truy cập; không có upload/contact/external publication nào được thực hiện trong nhiệm vụ CYBER64.

## Bước phát triển đề xuất kế tiếp

Một increment cô lập **contract Phase One + authority hai operator + corpus nhiều payload**: schema model/capability/version, command intent/ACK/observation/exposure/file, per-scope ownership/consent/expiry, fault replay và snapshot review. Dùng profile Phase One chưa biết có field null/unsupported, không bịa API. Reuse P22/T25/A28 theo scope; không mở operational transport hoặc ghép vào Fly đóng băng. Sau khi có exact API/configuration mới triển khai adapter vật lý và native theo gate.
