# CyberHawk · Ma trận nghiệm thu HERA / AERIS

15/10/2026 · **PLANNING_COMPLETE / CUSTOMER_ACCEPTANCE_NOT_CHECKED**

Nguồn đầu vào là ghi chú cuộc họp do chủ việc cung cấp, chưa phải requirements email hay dữ liệu nghiệm thu. Các mô tả HERA là claim; cấu hình thực và phạm vi NDAA phải được chủ thể có thẩm quyền xác nhận. Không kết luận pháp lý hoặc chứng nhận từ tài liệu này.

Tất cả tiêu chí dưới đây là đề xuất chờ thống nhất. Mọi hàng có trạng thái nghiệm thu khách hàng **NOT_CHECKED**. Hash báo cáo cũ chỉ xác nhận nội dung đã đọc; không phải chạy lại test hay xác nhận phần cứng. Ngày họp, ngày demo và năm triển khai chưa biết; không suy ra từ “đầu năm tới”.

Cảnh báo toàn vẹn: kiểm đầu lượt phát hiện 125 đường dẫn bảo vệ thiếu, nguyên nhân UNKNOWN. Không tự khôi phục hoặc sửa lịch sử; gate toàn bộ hồ sơ đang FAIL_PREEXISTING_MISSING_PATHS. Báo cáo và log sự cố ở evidence/cyber64.

| ID | Tiêu chí | Ưu tiên | Gate cần đạt | Gap hiện tại |
|---|---|---|---|---|
| CH01 | Hồ sơ NDAA theo cấu hình | P0 | PROCUREMENT | No configuration-specific procurement approval in reviewed evidence. |
| CH02 | Tương thích camera khách đang sở hữu | P0 | BENCH | No bench evidence for CyberHawk-owned Phase One hardware. |
| CH03 | Điều khiển camera và phản hồi đúng thiết bị | P0 | BENCH | Generic synthetic controls do not implement or qualify the Phase One API. |
| CH04 | Ảnh thực và truy nguyên lần chụp | P0 | FIELD | Current mock/replay has zero real images; image quality and time/pose calibration unqualified. |
| CH05 | Gimbal và góc quan sát kiểm tra | P0 | BENCH | Synthetic attitude feedback only; no physical gimbal stabilization qualification. |
| CH06 | Video và đổi nguồn quan sát | P0 | BENCH | Stream metadata/3D rendering are not qualified real video decode. |
| CH07 | 45+ phút với Phase One và Starlink | P0 | FIELD | No reviewed configuration-specific 45+ minute flight evidence; simulations cannot establish endurance. |
| CH08 | Quyền pilot và payload tách rõ | P0 | HIL | Single-GCS routing/manager fixtures do not prove two real controllers or production identity. |
| CH09 | Bàn giao quyền có xác nhận | P0 | HIL | No qualified two-operator handover state machine on actual topology. |
| CH10 | Mất từng tay cầm và khôi phục | P0 | HIL | Fault routing fixtures exist; dual-controller flight/HIL policies and actual behavior unqualified. |
| CH11 | Danh tính và chống phát lại | P0 | HIL | Current unsigned protocol replay and local fences are not cryptographic remote authentication. |
| CH12 | Discovery và capability theo payload | P0 | BENCH | Discovery verified with synthetic peers through actual AP; installed topology unobserved. |
| CH13 | Không gửi nhầm camera/gimbal | P0 | HIL | Actual AP routing foundation exists; physical devices and production trust still missing. |
| CH14 | Thay payload có kiểm soát | P0 | BENCH | No physical swap/provisioning qualification; hot-swap is not assumed supported. |
| CH15 | Tổ hợp nhiều tải đồng thời | P0 | FIELD | Three synthetic cameras/two gimbals do not establish four physical payload capacity. |
| CH16 | Thermal workflow | P1 | FIELD | Synthetic thermal fixture only; no qualified sensor or temperature evidence. |
| CH17 | Corona workflow | P1 | FIELD | No reviewed physical corona integration or validation. |
| CH18 | LiDAR workflow | P1 | FIELD | KML/readiness foundations do not integrate or validate LiDAR. |
| CH19 | Cảm biến kiểm tra distribution | P0 | BENCH | No confirmed distribution sensor choice or interface. |
| CH20 | Preflight → upload/readback → AUTO → review | P0 | SITL_THEN_HIL_FIELD | AUTO63 PARTIAL; corrected v5 post-arm approval and positive actual AUTO not qualified. |
| CH21 | Cockpit kiểm tra công trình cho hai người | P0 | BENCH | Host UI foundations exist; two-operator hardware usability and comparative superiority unmeasured. |
| CH22 | Backpack và Jeep field deployment | P0 | FIELD | Foldability/backpack statement has no reviewed complete-kit field evidence. |
| CH23 | Môi trường gió/lạnh/mưa | P1 | FIELD | No reviewed raw records establish those marketing/meeting claims or rain rating. |
| CH24 | Tránh vật cản trong phạm vi công bố | P2 | HIL_THEN_FIELD | No reviewed integrated obstacle-avoidance or thin-wire detection proof. |
| CH25 | Starlink và mất đường truyền | P0 | HIL_THEN_FIELD | Mock multi-link broker does not qualify Starlink hardware or production failover. |
| CH26 | Offline, bảo mật và dữ liệu khách | P0 | BENCH | Mock persistence is not customer-approved cybersecurity/native offline acceptance. |
| CH27 | Review và gói bàn giao inspection | P0 | FIELD | Foundational review/evidence work exists; CyberHawk real-data schema and receiver acceptance unqualified. |
| CH28 | Đào tạo và nghiệm thu đội vận hành | P0 | FIELD | No customer crew/HeraHub/field acceptance; simulator fidelity and actual operation are separate. |
| CH29 | Batch 7–10 và lead time | P1 | COMMERCIAL | No capacity/inventory evidence; 1 month and 3–4 months remain meeting estimates. |
| CH30 | Cài và vận hành trên HeraHub | P0 | BENCH_THEN_HIL | Development APK and host/native seams are not installed HeraHub flight qualification. |

## Quy tắc kết luận

PASS chỉ khi đã chốt tiêu chí/cấu hình, thực hiện gate bắt buộc, đủ bằng chứng đối chiếu và có nghiệm thu đúng thẩm quyền. FAIL là vi phạm quan sát được với tiêu chí đã thống nhất. Thiếu dữ liệu, tiêu chí, thử nghiệm hoặc sign-off là NOT_CHECKED; không gán FAIL cho một phép thử chưa chạy. MOCK/SITL không thay bench/HIL/field. ACK không chứng minh chuyển động, exposure, ảnh thực hay hoàn thành nhiệm vụ.

## CH01 · Hồ sơ NDAA theo cấu hình

**P0 · PROCUREMENT · NOT_CHECKED · PROPOSED_PENDING_AGREEMENT**

**Căn cứ:** Reported client must; source USER.

**Cấu hình/dữ liệu:** BOM/as-built, suppliers, radio/payload/software inventory and procurement checklist for each delivery configuration.

**Cách kiểm:** Customer procurement defines scope; RtR supplies traceable documents and resolves exceptions before acceptance.

**Đối chiếu độc lập cần có:** Authorized customer/procurement reviewer checks source records independently of sales summary.

**PASS đề xuất:** Written acceptance of the exact configuration against the customer-approved checklist; no self-issued certification.

**FAIL đề xuất:** Observed excluded/undeclared component or rejected required documentation fails the agreed checklist.

**Gap:** No configuration-specific procurement approval in reviewed evidence.

**Unknown:** U01, U13. **Chủ trì đề xuất:** RtR compliance/procurement + CyberHawk/PG&E approver; chưa giao người cụ thể.

**Bằng chứng nền đã đọc:** [USER](../../planning/cyber64/source-user.txt). Chỉ dùng trong scope của nguồn.

## CH02 · Tương thích camera khách đang sở hữu

**P0 · BENCH · NOT_CHECKED · PROPOSED_PENDING_AGREEMENT**

**Căn cứ:** Reported client must; pending fit confirmation; source USER.

**Cấu hình/dữ liệu:** Each proposed customer camera model/firmware/lens/mount, gimbal, cabling and aircraft configuration IDs; serial list held privately.

**Cách kiểm:** Inspect fit, retention, balance, clearance, power and documented interfaces with aircraft disarmed; qualify each supported combination.

**Đối chiếu độc lập cần có:** Mechanical/electrical measurements and camera-native diagnostics checked against approved drawings/specifications.

**PASS đề xuất:** Every explicitly supported combination passes the approved envelope and camera health checks; exclusions listed.

**FAIL đề xuất:** Collision, insecure retention, electrical violation or a claimed-supported incompatible camera fails.

**Gap:** No bench evidence for CyberHawk-owned Phase One hardware.

**Unknown:** U03, U04, U05, U08. **Chủ trì đề xuất:** RtR payload/mechanical + customer equipment engineer; chưa giao người cụ thể.

**Bằng chứng nền đã đọc:** [USER](../../planning/cyber64/source-user.txt), [P21](../../delivery/COMPLETION-PAYLOAD21.md). Chỉ dùng trong scope của nguồn.

## CH03 · Điều khiển camera và phản hồi đúng thiết bị

**P0 · BENCH · NOT_CHECKED · PROPOSED_PENDING_AGREEMENT**

**Căn cứ:** Reported controller-settings capability; source USER.

**Cấu hình/dữ liệu:** Agreed model-specific control set: exposure/ISO/aperture/focus/shutter/capture as supported; capability table, API and raw logs.

**Cách kiểm:** Exercise supported controls, unsupported requests, busy/error/stale feedback and camera reboot; compare actual settings.

**Đối chiếu độc lập cần có:** Camera-native UI/API plus image EXIF/settings; separate request, ACK, setting observation, exposure and resulting file.

**PASS đề xuất:** Supported setting/capture results match target and agreed tolerance; unsupported controls disabled with reason; uncertainty remains explicit.

**FAIL đề xuất:** Wrong-camera action, false success from ACK, fabricated support or stale setting shown as current fails.

**Gap:** Generic synthetic controls do not implement or qualify the Phase One API.

**Unknown:** U03, U04, U18. **Chủ trì đề xuất:** AERIS payload maintainer + RtR camera integrator; chưa giao người cụ thể.

**Bằng chứng nền đã đọc:** [P21](../../delivery/COMPLETION-PAYLOAD21.md), [P22](../../delivery/COMPLETION-PROTOCOL22.md), [A28](../../delivery/COMPLETION-APROUTE28.md). Chỉ dùng trong scope của nguồn.

## CH04 · Ảnh thực và truy nguyên lần chụp

**P0 · FIELD · NOT_CHECKED · PROPOSED_PENDING_AGREEMENT**

**Căn cứ:** Derived inspection acceptance; source USER.

**Cấu hình/dữ liệu:** Actual original images, camera serial/config, mission/asset ID, exposure timestamps, pose/GNSS provenance and SHA manifest.

**Cách kiểm:** Capture stationary and moving targets; induce dropped trigger/file transfer and clock offset; reconcile requested/exposed/received counts.

**Đối chiếu độc lập cần có:** Independent camera originals and image checker compare hashes/EXIF, surveyed targets and capture timeline.

**PASS đề xuất:** Every delivered image has validated source lineage; missing/duplicate/uncertain captures declared; customer image quality criteria met.

**FAIL đề xuất:** Trigger/ACK presented as photo, wrong asset/pose, missing original concealed or agreed quality violation fails.

**Gap:** Current mock/replay has zero real images; image quality and time/pose calibration unqualified.

**Unknown:** U04, U17, U19. **Chủ trì đề xuất:** Payload/media engineer + CyberHawk inspection reviewer; chưa giao người cụ thể.

**Bằng chứng nền đã đọc:** [M51](../../delivery/COMPLETION-MAPPING51.md), [P22](../../delivery/COMPLETION-PROTOCOL22.md), [A63](../../delivery/COMPLETION-AUTO63.md). Chỉ dùng trong scope của nguồn.

## CH05 · Gimbal và góc quan sát kiểm tra

**P0 · BENCH · NOT_CHECKED · PROPOSED_PENDING_AGREEMENT**

**Căn cứ:** Reported custom Phase One gimbal; source USER.

**Cấu hình/dữ liệu:** Gimbal model/firmware, mounting transform, limits, mass balance, absolute/relative angle conventions and feedback.

**Cách kiểm:** Command agreed viewpoints and limits; inject stale/wrong-device feedback and loss; repeat across permitted camera positions.

**Đối chiếu độc lập cần có:** Independent angle measurement/video and gimbal-native telemetry, not command ACK alone.

**PASS đề xuất:** Measured angle, stability and limits meet agreed envelope; stale/unknown feedback blocks dependent action.

**FAIL đề xuất:** Unintended movement, frame/unit inversion, mechanical limit violation or fabricated stabilized state fails.

**Gap:** Synthetic attitude feedback only; no physical gimbal stabilization qualification.

**Unknown:** U04, U05, U18. **Chủ trì đề xuất:** RtR gimbal engineer + AERIS controls maintainer; chưa giao người cụ thể.

**Bằng chứng nền đã đọc:** [P22](../../delivery/COMPLETION-PROTOCOL22.md), [A28](../../delivery/COMPLETION-APROUTE28.md). Chỉ dùng trong scope của nguồn.

## CH06 · Video và đổi nguồn quan sát

**P0 · BENCH · NOT_CHECKED · PROPOSED_PENDING_AGREEMENT**

**Căn cứ:** Derived operator workflow; source USER.

**Cấu hình/dữ liệu:** Actual supported stream/codec/endpoints, target identities and clock synchronization; latency measurement setup.

**Cách kiểm:** View/switch feeds under load, frozen frames, camera/link loss and reconnect; record UI selection and command target separately.

**Đối chiếu độc lập cần có:** External synchronized scene/clock recording compared with decode/presentation timestamps.

**PASS đề xuất:** Feed identity/age visible; latency and recovery meet agreed budget; selecting video never silently changes command authority.

**FAIL đề xuất:** Wrong feed label, frozen image shown live or unintended command-target switch fails.

**Gap:** Stream metadata/3D rendering are not qualified real video decode.

**Unknown:** U04, U06, U18. **Chủ trì đề xuất:** AERIS native/video maintainer + payload integrator; chưa giao người cụ thể.

**Bằng chứng nền đã đọc:** [P21](../../delivery/COMPLETION-PAYLOAD21.md), [P22](../../delivery/COMPLETION-PROTOCOL22.md), [N44](../../delivery/COMPLETION-NATIVE44.md). Chỉ dùng trong scope của nguồn.

## CH07 · 45+ phút với Phase One và Starlink

**P0 · FIELD · NOT_CHECKED · PROPOSED_PENDING_AGREEMENT**

**Căn cứ:** Reported benchmark; mandatory status pending; source USER.

**Cấu hình/dữ liệu:** Signed configuration sheet: aircraft/battery health, payload/lens/gimbal/Starlink mass, power, wind, route and reserve policy.

**Cách kiểm:** Measure repeat flights under the agreed protocol; retain every attempt and start/end/reserve readings.

**Đối chiếu độc lập cần có:** Independent observer clock and autopilot/battery/Starlink logs; reconcile flight time definition.

**PASS đề xuất:** Provisional >=45 min with exact agreed setup, reserve and environmental bounds; repetitions/statistics require customer agreement.

**FAIL đề xuất:** Measured run violates the signed time/reserve/safety criterion; empty/light payload run substituted fails equivalence.

**Gap:** No reviewed configuration-specific 45+ minute flight evidence; simulations cannot establish endurance.

**Unknown:** U08, U11, U12, U15. **Chủ trì đề xuất:** RtR flight test + customer evaluator; chưa giao người cụ thể.

**Bằng chứng nền đã đọc:** [USER](../../planning/cyber64/source-user.txt). Chỉ dùng trong scope của nguồn.

## CH08 · Quyền pilot và payload tách rõ

**P0 · HIL · NOT_CHECKED · PROPOSED_PENDING_AGREEMENT**

**Căn cứ:** Reported client must; source USER.

**Cấu hình/dữ liệu:** Two authenticated endpoints, operator roles, aircraft/camera/gimbal authority scopes and session/boot tokens.

**Cách kiểm:** Simultaneous conflicting pilot/payload requests, wrong-role requests and third endpoint injection; inspect both displays.

**Đối chiếu độc lập cần có:** Independent raw command audit at receiver plus aircraft and physical payload observations.

**PASS đề xuất:** Only current authorized role controls its scope; no cross-role flight/payload command; owners visible on both stations.

**FAIL đề xuất:** Any unauthorized command executed, ambiguous owner shown as granted or feed selection grants control fails.

**Gap:** Single-GCS routing/manager fixtures do not prove two real controllers or production identity.

**Unknown:** U06, U07. **Chủ trì đề xuất:** AERIS authority/security + RtR radio/native integrator; chưa giao người cụ thể.

**Bằng chứng nền đã đọc:** [T25](../../delivery/COMPLETION-TRANSPORT25.md), [P22](../../delivery/COMPLETION-PROTOCOL22.md), [A28](../../delivery/COMPLETION-APROUTE28.md). Chỉ dùng trong scope của nguồn.

## CH09 · Bàn giao quyền có xác nhận

**P0 · HIL · NOT_CHECKED · PROPOSED_PENDING_AGREEMENT**

**Căn cứ:** Derived dual-operator safety; source USER.

**Cấu hình/dữ liệu:** Agreed transfer/release/revocation/emergency policy and two station logs with synchronized receiver trace.

**Cách kiểm:** Request/accept/decline/expire handover; duplicate and late requests; crash during transfer; test emergency path separately.

**Đối chiếu độc lập cần có:** Receiver-side audit and physical motion determine actual authority; client labels and ACKs insufficient.

**PASS đề xuất:** Exactly one authorized owner per exclusive control scope; consent/revocation follows signed policy; ambiguous handover grants nothing.

**FAIL đề xuất:** Simultaneous exclusive owners, replayed expired grant or silent takeover violates policy and fails.

**Gap:** No qualified two-operator handover state machine on actual topology.

**Unknown:** U06, U07, U18. **Chủ trì đề xuất:** AERIS authority maintainer + flight safety lead; chưa giao người cụ thể.

**Bằng chứng nền đã đọc:** [T25](../../delivery/COMPLETION-TRANSPORT25.md), [P22](../../delivery/COMPLETION-PROTOCOL22.md). Chỉ dùng trong scope của nguồn.

## CH10 · Mất từng tay cầm và khôi phục

**P0 · HIL · NOT_CHECKED · PROPOSED_PENDING_AGREEMENT**

**Căn cứ:** Derived dual-operator safety; source USER.

**Cấu hình/dữ liệu:** Approved pilot-loss versus payload-loss policy, RF/Starlink topology, configured autopilot failsafes and raw clocks.

**Cách kiểm:** Lose pilot only, payload only, both, delayed packets, reboot and reconnect; repeat at relevant mission phases.

**Đối chiếu độc lập cần có:** Independent receiver/vehicle logs compare resulting behavior with approved firmware-specific policy.

**PASS đề xuất:** Each loss produces the agreed safe behavior and honest indication; reconnect never restores stale authority or commands automatically.

**FAIL đề xuất:** Undeclared automatic failover/re-arm, stale command execution, unsafe policy deviation or hidden uncertainty fails.

**Gap:** Fault routing fixtures exist; dual-controller flight/HIL policies and actual behavior unqualified.

**Unknown:** U06, U07, U12, U22. **Chủ trì đề xuất:** Flight safety lead + radio/native/authority maintainers; chưa giao người cụ thể.

**Bằng chứng nền đã đọc:** [T25](../../delivery/COMPLETION-TRANSPORT25.md), [A28](../../delivery/COMPLETION-APROUTE28.md), [A63](../../delivery/COMPLETION-AUTO63.md). Chỉ dùng trong scope của nguồn.

## CH11 · Danh tính và chống phát lại

**P0 · HIL · NOT_CHECKED · PROPOSED_PENDING_AGREEMENT**

**Căn cứ:** Derived security prerequisite; source USER.

**Cấu hình/dữ liệu:** Approved pairing/credential/signing/provisioning policy and actual trusted transport endpoints.

**Cách kiểm:** Try unauthorized station, expired/replayed grants, old boot frames, tampered messages and credential revocation.

**Đối chiếu độc lập cần có:** Independent security review and receiver validation records across both endpoints.

**PASS đề xuất:** Only authenticated authorized current-session commands admitted under approved policy; revocation enforced.

**FAIL đề xuất:** CRC/local epoch treated as authentication, unauthorized acceptance or security bypass fails.

**Gap:** Current unsigned protocol replay and local fences are not cryptographic remote authentication.

**Unknown:** U06, U07, U19, U20. **Chủ trì đề xuất:** AERIS security + RtR link engineer; independent reviewer needed; chưa giao người cụ thể.

**Bằng chứng nền đã đọc:** [P22](../../delivery/COMPLETION-PROTOCOL22.md), [T25](../../delivery/COMPLETION-TRANSPORT25.md). Chỉ dùng trong scope của nguồn.

## CH12 · Discovery và capability theo payload

**P0 · BENCH · NOT_CHECKED · PROPOSED_PENDING_AGREEMENT**

**Căn cứ:** Reported interchangeable payload need; source USER.

**Cấu hình/dữ liệu:** Supported serial/model/firmware/component/proxy/manager/device topology and typed capability/version manifests.

**Cách kiểm:** Enumerate all installed payloads; unknown firmware, missing capability, duplicate IDs and reboot/disconnect cases.

**Đối chiếu độc lập cần có:** Physical inventory and vendor diagnostics compared with raw discovery and UI catalog.

**PASS đề xuất:** Every installed supported device identified correctly; unknown/conflicting configuration blocks dependent controls.

**FAIL đề xuất:** Invented capability, inferred identity from display order or stale catalog surviving reboot as current fails.

**Gap:** Discovery verified with synthetic peers through actual AP; installed topology unobserved.

**Unknown:** U06, U08, U09. **Chủ trì đề xuất:** AERIS transport + RtR payload integrator; chưa giao người cụ thể.

**Bằng chứng nền đã đọc:** [P22](../../delivery/COMPLETION-PROTOCOL22.md), [T25](../../delivery/COMPLETION-TRANSPORT25.md), [A28](../../delivery/COMPLETION-APROUTE28.md). Chỉ dùng trong scope của nguồn.

## CH13 · Không gửi nhầm camera/gimbal

**P0 · HIL · NOT_CHECKED · PROPOSED_PENDING_AGREEMENT**

**Căn cứ:** Derived multipayload safety; source USER.

**Cấu hình/dữ liệu:** Actual multiple payloads/serial buses, target graph, command ownership and simultaneous command corpus.

**Cách kiểm:** Interleave controls across devices; wrong responder/device/proxy ACK, duplicate, delay and reconnect cases.

**Đối chiếu độc lập cần có:** Independent bus capture at each payload and physical effects/file identity, not only GCS TX.

**PASS đề xuất:** Zero wrong-target executed commands in the agreed corpus; ambiguous replies remain uncertain; no unsafe automatic resend.

**FAIL đề xuất:** Any action on nonselected target or ambiguous ACK promoted to execution fails.

**Gap:** Actual AP routing foundation exists; physical devices and production trust still missing.

**Unknown:** U04, U06, U08, U09. **Chủ trì đề xuất:** AERIS routing maintainer + payload/HIL engineer; chưa giao người cụ thể.

**Bằng chứng nền đã đọc:** [P22](../../delivery/COMPLETION-PROTOCOL22.md), [T25](../../delivery/COMPLETION-TRANSPORT25.md), [A28](../../delivery/COMPLETION-APROUTE28.md). Chỉ dùng trong scope của nguồn.

## CH14 · Thay payload có kiểm soát

**P0 · BENCH · NOT_CHECKED · PROPOSED_PENDING_AGREEMENT**

**Căn cứ:** Reported interchangeable payload must; source USER.

**Cấu hình/dữ liệu:** Vendor-approved power-off/swap procedure, calibration and profile fingerprints for each supported payload.

**Cách kiểm:** Perform approved swap; mismatch/partial mount/cable, stale profile and interrupted configuration commit tests.

**Đối chiếu độc lập cần có:** Independent installed device inventory, mechanical checklist and persisted profile/readback.

**PASS đề xuất:** New configuration explicitly inspected and approved before use; previous calibration/authority not silently reused.

**FAIL đề xuất:** Unsupported live hot-swap, stale settings/identity or operation on incomplete configuration fails.

**Gap:** No physical swap/provisioning qualification; hot-swap is not assumed supported.

**Unknown:** U05, U06, U08. **Chủ trì đề xuất:** RtR payload/aircraft engineer + AERIS profile maintainer; chưa giao người cụ thể.

**Bằng chứng nền đã đọc:** [P21](../../delivery/COMPLETION-PAYLOAD21.md), [T25](../../delivery/COMPLETION-TRANSPORT25.md), [N44](../../delivery/COMPLETION-NATIVE44.md). Chỉ dùng trong scope của nguồn.

## CH15 · Tổ hợp nhiều tải đồng thời

**P0 · FIELD · NOT_CHECKED · PROPOSED_PENDING_AGREEMENT**

**Căn cứ:** Reported HERA four-payload claim; acceptance scope pending; source USER.

**Cấu hình/dữ liệu:** Approved combinations with total mass/CG, ports, compute/power/link/thermal budgets, interference and endurance measurements.

**Cách kiểm:** Bench each mix then controlled flight under approved envelope; overload/fault test without creating unsafe conditions.

**Đối chiếu độc lập cần có:** Independent calibrated mass/power/temperature measurements and synchronized per-payload data/flight logs.

**PASS đề xuất:** Only explicitly tested combinations are supported; each meets signed budgets and flight/media criteria.

**FAIL đề xuất:** Marketing count or endpoint count used as capacity, budget breach or cross-payload fault concealed fails.

**Gap:** Three synthetic cameras/two gimbals do not establish four physical payload capacity.

**Unknown:** U08, U09, U11, U15. **Chủ trì đề xuất:** RtR systems/flight test + AERIS performance maintainer; chưa giao người cụ thể.

**Bằng chứng nền đã đọc:** [USER](../../planning/cyber64/source-user.txt), [P21](../../delivery/COMPLETION-PAYLOAD21.md), [A28](../../delivery/COMPLETION-APROUTE28.md). Chỉ dùng trong scope của nguồn.

## CH16 · Thermal workflow

**P1 · FIELD · NOT_CHECKED · PROPOSED_PENDING_AGREEMENT**

**Căn cứ:** Reported other-contract payload; promote if formal must; source USER.

**Cấu hình/dữ liệu:** Thermal sensor model, radiometric/nonradiometric capability, calibration, original files and customer defect criteria.

**Cách kiểm:** Inspect agreed known-temperature/utility targets; switch EO/thermal and preserve acquisition settings/provenance.

**Đối chiếu độc lập cần có:** Independent reference measurements/vendor analysis and customer review.

**PASS đề xuất:** Model-specific outputs meet agreed inspection criteria; radiometric claims only for validated radiometric data.

**FAIL đề xuất:** Colored EO/rendered palette claimed as measured temperature or missing calibration concealed fails.

**Gap:** Synthetic thermal fixture only; no qualified sensor or temperature evidence.

**Unknown:** U09, U17. **Chủ trì đề xuất:** Thermal specialist + AERIS payload/media maintainer; chưa giao người cụ thể.

**Bằng chứng nền đã đọc:** [P21](../../delivery/COMPLETION-PAYLOAD21.md). Chỉ dùng trong scope của nguồn.

## CH17 · Corona workflow

**P1 · FIELD · NOT_CHECKED · PROPOSED_PENDING_AGREEMENT**

**Căn cứ:** Reported other-contract payload; promote if formal must; source USER.

**Cấu hình/dữ liệu:** Sensor model, API, sensitivity/environment/calibration and known-target acceptance protocol.

**Cách kiểm:** Capture agreed targets and negatives with settings/context and false/missed detection accounting.

**Đối chiếu độc lập cần có:** Independent reference instrumentation and customer inspection specialist.

**PASS đề xuất:** Agreed detection/inspection criteria met with originals and environmental context retained.

**FAIL đề xuất:** Unvalidated AI/rendering substituted for sensor output or agreed missed/false detection budget exceeded fails.

**Gap:** No reviewed physical corona integration or validation.

**Unknown:** U09, U15, U17. **Chủ trì đề xuất:** Corona specialist + payload integrator; chưa giao người cụ thể.

**Bằng chứng nền đã đọc:** [USER](../../planning/cyber64/source-user.txt). Chỉ dùng trong scope của nguồn.

## CH18 · LiDAR workflow

**P1 · FIELD · NOT_CHECKED · PROPOSED_PENDING_AGREEMENT**

**Căn cứ:** Reported other-contract payload; promote if formal must; source USER.

**Cấu hình/dữ liệu:** Sensor/IMU/GNSS models, calibration, synchronization, coordinate/height datum, raw files and reference survey.

**Cách kiểm:** Acquire agreed route; process with declared tooling; test gaps/clock offset and recoverable partial acquisition.

**Đối chiếu độc lập cần có:** Independent surveyed checkpoints and point-cloud quality analysis.

**PASS đề xuất:** Agreed accuracy/completeness criteria met in named datum; raw/processed lineage preserved.

**FAIL đề xuất:** Wrong datum/time alignment or simulated points presented as real LiDAR fails.

**Gap:** KML/readiness foundations do not integrate or validate LiDAR.

**Unknown:** U09, U17, U19. **Chủ trì đề xuất:** LiDAR/geodesy specialist + AERIS data maintainer; chưa giao người cụ thể.

**Bằng chứng nền đã đọc:** [M51](../../delivery/COMPLETION-MAPPING51.md). Chỉ dùng trong scope của nguồn.

## CH19 · Cảm biến kiểm tra distribution

**P0 · BENCH · NOT_CHECKED · PROPOSED_PENDING_AGREEMENT**

**Căn cứ:** Reported client must; M4E/X10 examples ambiguous; source USER.

**Cấu hình/dữ liệu:** Clarified imaging functions and size/mass; actual selected sensor model/interface, not inferred drone camera transplantation.

**Cách kiểm:** Map formal distribution tasks to supported sensor/control/media capabilities and bench exact selected assembly.

**Đối chiếu độc lập cần có:** Customer requirement-to-output review and actual sensor diagnostics/original images.

**PASS đề xuất:** Chosen assembly delivers signed distribution task capabilities with declared exclusions.

**FAIL đề xuất:** Assuming M4E/X10 modules are reusable without proof or missing mandatory imaging function fails.

**Gap:** No confirmed distribution sensor choice or interface.

**Unknown:** U01, U09, U10, U17. **Chủ trì đề xuất:** CyberHawk inspection lead + RtR payload architect; chưa giao người cụ thể.

**Bằng chứng nền đã đọc:** [USER](../../planning/cyber64/source-user.txt), [P21](../../delivery/COMPLETION-PAYLOAD21.md). Chỉ dùng trong scope của nguồn.

## CH20 · Preflight → upload/readback → AUTO → review

**P0 · SITL_THEN_HIL_FIELD · NOT_CHECKED · PROPOSED_PENDING_AGREEMENT**

**Căn cứ:** Derived mission safety; tower AUTO is potential capability; source USER.

**Cấu hình/dữ liệu:** Pinned firmware/as-built profiles, Home/datum, fence/failsafe, mission camera targets, post-arm Home approval and raw capture.

**Cách kiểm:** Qualify corrected mock first, fresh SITL next; read back after Home/boot changes; then physical gates before customer operational claim.

**Đối chiếu độc lập cần có:** Independent full raw decoder/semantic oracle and vehicle execution logs with navigation, terminal RTL and landing/disarm evidence.

**PASS đề xuất:** Fresh approved profile/Home/mission confirmed; full execution criteria met; uncertain/failure runs never accepted from ACK/landing alone.

**FAIL đề xuất:** Home change silently ignored, stale preflight reused, partial readback or absent AUTO evidence promoted to success fails.

**Gap:** AUTO63 PARTIAL; corrected v5 post-arm approval and positive actual AUTO not qualified.

**Unknown:** U06, U07, U22. **Chủ trì đề xuất:** AERIS flight adapter + autopilot/flight test lead; chưa giao người cụ thể.

**Bằng chứng nền đã đọc:** [A63](../../delivery/COMPLETION-AUTO63.md), [M51](../../delivery/COMPLETION-MAPPING51.md). Chỉ dùng trong scope của nguồn.

## CH21 · Cockpit kiểm tra công trình cho hai người

**P0 · BENCH · NOT_CHECKED · PROPOSED_PENDING_AGREEMENT**

**Căn cứ:** Derived high-frequency inspection workflow; source USER.

**Cấu hình/dữ liệu:** Representative tasks, two stations, large display, sunlight/gloves conditions as agreed, telemetry/video/authority states.

**Cách kiểm:** Pilot and payload operator complete named tasks and faults; record actions/time/errors and workload with counterbalanced trials.

**Đối chiếu độc lập cần có:** Observer-coded task completion and raw event/video traces; optional common-configuration RAGAS/DJI workflow comparison.

**PASS đề xuất:** Critical identity/owner/age/safety visible; no critical wrong-target errors; agreed usability thresholds met.

**FAIL đề xuất:** Hidden loss/authority state, misleading button enabled state or critical target/flight error fails.

**Gap:** Host UI foundations exist; two-operator hardware usability and comparative superiority unmeasured.

**Unknown:** U06, U07, U18. **Chủ trì đề xuất:** AERIS UX/native + customer pilot and payload operator; chưa giao người cụ thể.

**Bằng chứng nền đã đọc:** [P21](../../delivery/COMPLETION-PAYLOAD21.md), [N44](../../delivery/COMPLETION-NATIVE44.md), [A63](../../delivery/COMPLETION-AUTO63.md). Chỉ dùng trong scope của nguồn.

## CH22 · Backpack và Jeep field deployment

**P0 · FIELD · NOT_CHECKED · PROPOSED_PENDING_AGREEMENT**

**Căn cứ:** Reported client must; source USER.

**Cấu hình/dữ liệu:** Complete mission kit incl cameras/gimbal, batteries, Starlink, controllers, backpack and Jeep storage dimensions.

**Cách kiểm:** Pack, load, carry, unfold, inspect and ready the kit on representative site; repeat and record setup/teardown.

**Đối chiếu độc lập cần có:** Independent scales/dimensions/stopwatch and customer equipment team observation.

**PASS đề xuất:** Full agreed daily kit fits chosen transport and meets agreed handling/setup limits without damage or omitted essentials.

**FAIL đề xuất:** Aircraft-only fit substituted for full-kit criterion or unsafe packing/handling fails.

**Gap:** Foldability/backpack statement has no reviewed complete-kit field evidence.

**Unknown:** U08, U12, U16. **Chủ trì đề xuất:** RtR field engineer + CyberHawk equipment team; chưa giao người cụ thể.

**Bằng chứng nền đã đọc:** [USER](../../planning/cyber64/source-user.txt). Chỉ dùng trong scope của nguồn.

## CH23 · Môi trường gió/lạnh/mưa

**P1 · FIELD · NOT_CHECKED · PROPOSED_PENDING_AGREEMENT**

**Căn cứ:** Reported HERA test claims; customer envelope pending; source USER.

**Cấu hình/dữ liệu:** Approved environmental envelope, weather instruments, exact payload and original test records; -30°F is supplied claim only.

**Cách kiểm:** Review historical raw tests then perform authorized bounded qualification for the required envelope; no inferred rain/wind limit.

**Đối chiếu độc lập cần có:** Independent weather measurements, full flight logs and inspection outputs.

**PASS đề xuất:** Agreed environmental and safety/quality criteria met on the exact configuration.

**FAIL đề xuất:** Undocumented extreme-weather limit or comparison against other aircraft asserted as measured acceptance fails.

**Gap:** No reviewed raw records establish those marketing/meeting claims or rain rating.

**Unknown:** U11, U15, U17. **Chủ trì đề xuất:** RtR environmental/flight test + customer safety reviewer; chưa giao người cụ thể.

**Bằng chứng nền đã đọc:** [USER](../../planning/cyber64/source-user.txt). Chỉ dùng trong scope của nguồn.

## CH24 · Tránh vật cản trong phạm vi công bố

**P2 · HIL_THEN_FIELD · NOT_CHECKED · PROPOSED_PENDING_AGREEMENT**

**Căn cứ:** Reported customer bonus; cannot remove mandatory flight safety; source USER.

**Cấu hình/dữ liệu:** Sensor coverage, degraded states, supported objects, wire capability evidence, standoff and approved test targets.

**Cách kiểm:** Test only approved safe envelope with independent safety measures; faults/occlusion/degraded state tests before field.

**Đối chiếu độc lập cần có:** Independent ground-truth distances and synchronized sensor/vehicle logs.

**PASS đề xuất:** Agreed bonus criterion met with limitations visible; no claim of wire protection without dedicated evidence.

**FAIL đề xuất:** Unavailable sensing shown available, unsafe avoidance action or unsupported thin-wire capability claimed fails.

**Gap:** No reviewed integrated obstacle-avoidance or thin-wire detection proof.

**Unknown:** U14, U22. **Chủ trì đề xuất:** RtR sensing/flight safety + AERIS status UI maintainer; chưa giao người cụ thể.

**Bằng chứng nền đã đọc:** [USER](../../planning/cyber64/source-user.txt). Chỉ dùng trong scope của nguồn.

## CH25 · Starlink và mất đường truyền

**P0 · HIL_THEN_FIELD · NOT_CHECKED · PROPOSED_PENDING_AGREEMENT**

**Căn cứ:** Reported plug-and-play; benchmark component; source USER.

**Cấu hình/dữ liệu:** Exact Starlink equipment, mount/power, RF/network diagram and approved control/video/data roles.

**Cách kiểm:** Provision, inspect identity, measure bandwidth/power; impair Starlink versus local radio separately and test approved loss policy.

**Đối chiếu độc lập cần có:** Independent packet/power measurements and autopilot/native logs; real interruption, not only a UI toggle.

**PASS đề xuất:** Declared roles and budgets met; degraded links shown separately; no unauthorized automatic control-path migration.

**FAIL đề xuất:** Unknown command path, unsafe loss behavior, hidden stale video or power/interference budget violation fails.

**Gap:** Mock multi-link broker does not qualify Starlink hardware or production failover.

**Unknown:** U06, U07, U11, U12. **Chủ trì đề xuất:** RtR radio/network + AERIS transport/video maintainers; chưa giao người cụ thể.

**Bằng chứng nền đã đọc:** [USER](../../planning/cyber64/source-user.txt), [T25](../../delivery/COMPLETION-TRANSPORT25.md). Chỉ dùng trong scope của nguồn.

## CH26 · Offline, bảo mật và dữ liệu khách

**P0 · BENCH · NOT_CHECKED · PROPOSED_PENDING_AGREEMENT**

**Căn cứ:** Derived enterprise acceptance; final customer scope pending; source USER.

**Cấu hình/dữ liệu:** Agreed offline maps/workflow, storage quota, network allowlist, destination permissions and retention policy.

**Cách kiểm:** Disconnect internet; exercise allowed workflow and evidence export; inspect network flows and access control; no real client upload without authorization.

**Đối chiếu độc lập cần có:** Independent network capture and filesystem/hash/security review against signed data policy.

**PASS đề xuất:** Required offline tasks and approved data handling work; no undeclared external transfer or evidence deletion.

**FAIL đề xuất:** Unexpected upload, inaccessible mandatory offline function or silent evidence cleanup fails.

**Gap:** Mock persistence is not customer-approved cybersecurity/native offline acceptance.

**Unknown:** U06, U19, U20. **Chủ trì đề xuất:** AERIS security/storage + customer IT reviewer; chưa giao người cụ thể.

**Bằng chứng nền đã đọc:** [N44](../../delivery/COMPLETION-NATIVE44.md), [M51](../../delivery/COMPLETION-MAPPING51.md). Chỉ dùng trong scope của nguồn.

## CH27 · Review và gói bàn giao inspection

**P0 · FIELD · NOT_CHECKED · PROPOSED_PENDING_AGREEMENT**

**Căn cứ:** Derived proof of useful inspection output; source USER.

**Cấu hình/dữ liệu:** Real inspection asset list, original images/data, mission/payload/operator/calibration manifests and recipient verification tool.

**Cách kiểm:** Export, interrupt/resume as supported, verify on independent receiver; inject missing/corrupt/wrong-asset data.

**Đối chiếu độc lập cần có:** Receiver hashes and semantic asset/time/coordinate checks plus customer inspection of originals.

**PASS đề xuất:** Complete agreed package accepted on receiver; partial/corrupt packages remain unpublished and exceptions explicit.

**FAIL đề xuất:** Corrupt/missing evidence declared complete or simulated captures counted as real files fails.

**Gap:** Foundational review/evidence work exists; CyberHawk real-data schema and receiver acceptance unqualified.

**Unknown:** U04, U09, U17, U19. **Chủ trì đề xuất:** AERIS evidence/media maintainer + customer recipient; chưa giao người cụ thể.

**Bằng chứng nền đã đọc:** [M51](../../delivery/COMPLETION-MAPPING51.md), [A63](../../delivery/COMPLETION-AUTO63.md). Chỉ dùng trong scope của nguồn.

## CH28 · Đào tạo và nghiệm thu đội vận hành

**P0 · FIELD · NOT_CHECKED · PROPOSED_PENDING_AGREEMENT**

**Căn cứ:** Derived fleet migration prerequisite; source USER.

**Cấu hình/dữ liệu:** Supported configuration/manual, simulator evidence labels, training tasks, support/escalation and acceptance signatories.

**Cách kiểm:** Representative crew performs setup, manual inspection, payload actions, agreed faults and evidence handoff without developer intervention.

**Đối chiếu độc lập cần có:** Customer evaluator scores predefined tasks/errors and records explicit sign-off or exceptions.

**PASS đề xuất:** Agreed critical tasks passed on supported hardware; limitations, recovery procedures and training records delivered.

**FAIL đề xuất:** Mock/replay relabeled as actual operation or unresolved critical defect omitted from handoff fails.

**Gap:** No customer crew/HeraHub/field acceptance; simulator fidelity and actual operation are separate.

**Unknown:** U01, U02, U18, U20. **Chủ trì đề xuất:** RtR training/support + CyberHawk operations lead; chưa giao người cụ thể.

**Bằng chứng nền đã đọc:** [N44](../../delivery/COMPLETION-NATIVE44.md), [A63](../../delivery/COMPLETION-AUTO63.md). Chỉ dùng trong scope của nguồn.

## CH29 · Batch 7–10 và lead time

**P1 · COMMERCIAL · NOT_CHECKED · PROPOSED_PENDING_AGREEMENT**

**Căn cứ:** Reported tentative commercial estimate; source USER.

**Cấu hình/dữ liệu:** Configuration-specific stock, supplier commitments, assembly/test capacity, spares/warranty and dated proposal.

**Cách kiểm:** Commercial/manufacturing owner validates delivery plan including qualification and procurement dependencies.

**Đối chiếu độc lập cần có:** Independent inventory/PO/test throughput records checked against dated proposal.

**PASS đề xuất:** Authorized written delivery commitment on agreed configuration; dates explicitly tied to order/acceptance conditions.

**FAIL đề xuất:** Unsubstantiated one-month estimate presented as committed delivery or required qualification omitted fails review.

**Gap:** No capacity/inventory evidence; 1 month and 3–4 months remain meeting estimates.

**Unknown:** U02, U20, U21. **Chủ trì đề xuất:** RtR commercial/manufacturing; named owner unassigned; chưa giao người cụ thể.

**Bằng chứng nền đã đọc:** [USER](../../planning/cyber64/source-user.txt). Chỉ dùng trong scope của nguồn.

## CH30 · Cài và vận hành trên HeraHub

**P0 · BENCH_THEN_HIL · NOT_CHECKED · PROPOSED_PENDING_AGREEMENT**

**Căn cứ:** Derived required control-station readiness; source USER.

**Cấu hình/dữ liệu:** As-built OS/ABI, approved native package, input/video/MCU/radio adapters, storage/power budgets and install/update policy.

**Cách kiểm:** Install approved test artifact when separately authorized; complete native journey, focus/loss/reboot/restart/update and two-station tests.

**Đối chiếu độc lập cần có:** On-device native logs, external input/video measurements and persistent evidence hashes after restart.

**PASS đề xuất:** Supported hardware journey works within agreed budgets; restart restores records but no stale authority or flight commands.

**FAIL đề xuất:** Development host/WebView/mock presented as HeraHub-qualified, evidence loss or authority restored automatically fails.

**Gap:** Development APK and host/native seams are not installed HeraHub flight qualification.

**Unknown:** U06, U18, U19, U20. **Chủ trì đề xuất:** AERIS native maintainer + RtR HeraHub/radio engineer; chưa giao người cụ thể.

**Bằng chứng nền đã đọc:** [N31](../../delivery/COMPLETION-NATIVE31.md), [N44](../../delivery/COMPLETION-NATIVE44.md), [A63](../../delivery/COMPLETION-AUTO63.md). Chỉ dùng trong scope của nguồn.

## Danh sách chưa biết

- **U01:** Formal CyberHawk hard requirements/nice-to-haves and PG&E decision authority not received.
- **U02:** Meeting date/year, demo site/date, rollout year and agreed acceptance configuration unknown; relative dates stay unanchored.
- **U03:** Exact customer Phase One models, serial inventory, firmware, lenses and existing DJI mount/interface ownership unknown.
- **U04:** Phase One SDK/API/licence, connector pinout, power, feedback, timestamp and trigger/transfer semantics unknown.
- **U05:** HERA custom gimbal versions, payload balance/envelope, control limits and mechanical compatibility unknown.
- **U06:** As-built HERA/HeraHub firmware, radio, OS/ABI, two-controller topology and production transport/security interfaces unknown.
- **U07:** Pilot/payload authority, handover consent, emergency override and each-link-loss/reconnect policies need joint approval.
- **U08:** Permitted simultaneous payload mixes, total mass/CG/power/thermal/link budgets and swap procedure unknown.
- **U09:** Thermal/corona/LiDAR models, APIs, calibration, time/georeferencing and required deliverables unknown.
- **U10:** M4E/X10 wording: equivalent distribution imaging capability versus transplantable sensor assembly unresolved.
- **U11:** 45+ minute benchmark source, precise payload/Starlink/battery, start/end definition, reserve and environmental envelope unknown.
- **U12:** Starlink hardware, mounting, bandwidth, control/video/data role and link-loss policy unknown.
- **U13:** Procurement interpretation/documentation for NDAA, scope across hardware/software/payloads, supply-chain evidence and approver unknown.
- **U14:** Obstacle sensing coverage/limitations, thin-wire detection capability and approved demo envelope unknown.
- **U15:** Measured cold/wind/rain operating envelope and raw test records unknown; notes are claims, not qualified limits.
- **U16:** Backpack/Jeep dimensions, full-kit mass, crew handling and setup-time acceptance threshold unknown.
- **U17:** Image/inspection quality, GSD/blur/accuracy/temperature/corona sensitivity and LiDAR criteria require customer agreement.
- **U18:** Video latency, frame-age, recovery, UI task-time and command-response thresholds require agreement and measurement.
- **U19:** Offline/data residency, customer upload destination, retention and cybersecurity requirements unknown.
- **U20:** Production installer/signing/key custody, fleet update/support/training ownership and shipment configuration unknown.
- **U21:** Validated inventory, assembly/test throughput, batch lead time and binding commercial dates unknown.
- **U22:** Tower/corridor flight patterns, standoff, obstacle model, flight authority, permissions and customer safety acceptance unknown.

## Nguồn và phạm vi bằng chứng

- **USER:** [planning/cyber64/source-user.txt](../../planning/cyber64/source-user.txt) — USER_SUPPLIED_MEETING_SUMMARY_UNVERIFIED; typography normalized; no meeting date or formal requirements email. SHA-256: `28248d2f5f0142dac794d2f506e496d44a1f742924c7690704e480377443986e`.
- **RM23:** [docs/ROADMAP-PRIORITIES-20261013.md](../../docs/ROADMAP-PRIORITIES-20261013.md) — Historical priority decision; runtime status statements are historical, not current observations. SHA-256: `ca8c946b2705c0a57f54c24a0973744b18018844a8e26818ce0c5ad1e9b36931`.
- **P21:** [delivery/COMPLETION-PAYLOAD21.md](../../delivery/COMPLETION-PAYLOAD21.md) — Reported isolated synthetic multi-payload console checks; no physical payload evidence. SHA-256: `7ff16d26b460929c96925beba7e15adb45c601586a4940fff1244202c9d8a830`.
- **P22:** [delivery/COMPLETION-PROTOCOL22.md](../../delivery/COMPLETION-PROTOCOL22.md) — Reported bounded wire/corpus checks; offline inspector, no physical camera/video/dual operator. SHA-256: `3a3a52820780537c47eb1daf343b6eb6c7eee3f486ac2a6f5c6b55ca31268c71`.
- **T25:** [delivery/COMPLETION-TRANSPORT25.md](../../delivery/COMPLETION-TRANSPORT25.md) — Reported mock routing/authority checks; no authenticated production multi-controller arbitration. SHA-256: `0d3d55782531200d4b0358eff6635aaba1abfb02b19d4d72264d85a5b70b0dcd`.
- **A28:** [delivery/COMPLETION-APROUTE28.md](../../delivery/COMPLETION-APROUTE28.md) — Reported actual disarmed ArduPilot router with synthetic camera/gimbal peers; no physical motion or image. SHA-256: `c656a0da6e733d46d6eb9562b097009a6cd2410d39e126840e14dbcb02f3daad`.
- **N31:** [delivery/COMPLETION-NATIVE31.md](../../delivery/COMPLETION-NATIVE31.md) — Development APK/host checks; corrected ART persistence and installed device journey not qualified. SHA-256: `7a5c8566fed8561766848699b4af4130b8bb7b04b88c97b324e14f9f726738e6`.
- **N44:** [delivery/COMPLETION-NATIVE44.md](../../delivery/COMPLETION-NATIVE44.md) — Reported host/browser/mock journey; Android/HeraHub Activity, input/video and physical flight not checked. SHA-256: `a2c09694ca8102b1702e21bc8e9fc169328042e7a904036829e29ac529fca592`.
- **M51:** [delivery/COMPLETION-MAPPING51.md](../../delivery/COMPLETION-MAPPING51.md) — Reported bounded synthetic-flat KML/readiness/review; no field mapping quality. SHA-256: `63e898dcd2abd3eaedea680a45d8e9759c0f8b43b5a10ec3c5cae953e0534a68`.
- **A63:** [delivery/COMPLETION-AUTO63.md](../../delivery/COMPLETION-AUTO63.md) — PARTIAL actual preflight and 16-item upload/readback; Home changed after ARM; no accepted AUTO flight. SHA-256: `3ed4058f7c00eaac744d4ceaa349c8b815e562742ce5ce6e6ebe661a87e1adfd`.
