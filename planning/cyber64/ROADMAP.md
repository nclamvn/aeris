# AERIS · Ưu tiên CyberHawk từ 15/10/2026

**Bản overlay mới, giữ nguyên roadmap lịch sử và source/candidate/ENDURE.** Đổi thứ tự phát triển theo nhu cầu utility inspection, không đổi trạng thái nghiệm thu của milestone cũ. Mục tiêu khảo sát vẫn là nền dùng chung.

Điểm đổi lớn: Phase One đúng model khách và dual-operator lên P0; routing nhiều payload phải gắn cấu hình vật lý được kiểm. Không đoán ngày demo, số tuần triển khai hoặc khả năng giao hàng.

| ID | Nhóm | Ưu tiên | Hạng mục / trạng thái | Phụ thuộc |
|---|---|---|---|---|
| CY-RM01 | Now | P0 | Chốt requirements/configuration và hồ sơ procurement / PLANNED_INTAKE_PENDING | Intake |
| CY-RM02 | Now | P0 | Phase One contract và corpus điều khiển/capture / NOT_STARTED | CY-RM01 |
| CY-RM03 | Now | P0 | Dual-operator authority, handover và loss contract / NOT_STARTED | CY-RM01 |
| CY-RM04 | Now | P0 | Tổ hợp payload và routing dùng chung / FOUNDATION_SCOPED_HARDWARE_OPEN | CY-RM01 |
| CY-RM05 | Next | P0 | Native cockpit, input/video và installed journey / HOST_FOUNDATION_DEVICE_OPEN | CY-RM02, CY-RM03, CY-RM04 |
| CY-RM06 | Next | P0 | Đóng Home/AUTO gate và an toàn theo cấu hình / PARTIAL_AUTO63_NO_AUTO_ACCEPTANCE | CY-RM01 |
| CY-RM07 | Next | P0 | Bench → HIL → demo utility inspection và endurance / BLOCKED_PHYSICAL_INPUTS | CY-RM02, CY-RM03, CY-RM04, CY-RM05, CY-RM06 |
| CY-RM08 | Next | P0 | Fleet release, A/B và customer acceptance / NOT_STARTED | CY-RM07 |
| CY-RM09 | Later_OR_PROMOTE_IF_FORMAL_MUST | P1 | Thermal/corona/LiDAR và môi trường mở rộng / MODEL_AND_CRITERIA_UNKNOWN | CY-RM01, CY-RM04 |
| CY-RM10 | Later | P2 | Bonus obstacle avoidance, tower automation và AI nâng cao / NOT_QUALIFIED | CY-RM06, CY-RM07 |

## Trước → sau / đánh đổi

- Dual-operator promoted from RM-13 Later/P2 to customer P0.
- Named Phase One compatibility before broad generic camera features or new AI.
- Multi-payload safety/target identity/physical configuration budgets remain P0; thermal/corona/LiDAR models conditional on formal must list.
- Extra visual simulator polish, general-purpose infrastructure extensions and broad autonomous patterns move behind customer control/media reliability.
- Survey/KML/Home/readback and evidence integrity retained as shared foundation; unresolved AUTO63 safety is not deferred away.
- No ENDURE restart, interval stitching, signed Fly integration or signature is authorized here; current runtime/endurance status not reassessed. Existing release gates remain mandatory.

## Gate và chủ trì

### CY-RM01 · Chốt requirements/configuration và hồ sơ procurement

Trước: RM-03 intake; no CyberHawk acceptance slice.

Gate ra: Formal must/nice list, exact Phase One inventory, target kit/link topology and named approvers; unknowns remain open otherwise.

Chủ trì đề xuất: RtR product/payload/procurement + CyberHawk equipment lead; chưa giao nhân sự. Cần trước: Before protocol/hardware baseline and any proposal commitment.

Phủ các tiêu chí: CH01, CH02, CH07, CH19, CH22, CH29.

### CY-RM02 · Phase One contract và corpus điều khiển/capture

Trước: Generic payload routing before named-camera qualification.

Gate ra: Model/version capability contract, raw reference vectors, command/result/file distinctions and negative replay; then exact camera bench acceptance.

Chủ trì đề xuất: AERIS payload/media + RtR camera/gimbal integrator; chưa giao nhân sự. Cần trước: Before physical bench demo.

Phủ các tiêu chí: CH02, CH03, CH04, CH05, CH06.

### CY-RM03 · Dual-operator authority, handover và loss contract

Trước: RM-13 multi-operator/trainer P2 Later.

Gate ra: Approved roles/loss/emergency policy, authenticated endpoint contract, no dual exclusive owner/no stale restoration in replay; then two-station HIL.

Chủ trì đề xuất: AERIS authority/security/native + RtR flight safety/radio; chưa giao nhân sự. Cần trước: Before two-controller HIL or customer operational demo.

Phủ các tiêu chí: CH08, CH09, CH10, CH11, CH21.

### CY-RM04 · Tổ hợp payload và routing dùng chung

Trước: RM-04 generic routing preparation; APROUTE28 scoped SITL achieved.

Gate ra: Approved combinations, identity/profile budgets, wrong-target/loss/reboot corpus and actual per-bus/physical bench evidence.

Chủ trì đề xuất: AERIS routing/profile + RtR systems/payload; chưa giao nhân sự. Cần trước: Before advertised combination or swap demo.

Phủ các tiêu chí: CH12, CH13, CH14, CH15, CH19.

### CY-RM05 · Native cockpit, input/video và installed journey

Trước: RM-05/06 native/input/video already P0; prioritize inspection and two stations.

Gate ra: Actual supported HeraHub installation, input/video/authority workflow, measured latency/resource budgets and restart/evidence recovery.

Chủ trì đề xuất: AERIS native/video/UX + RtR HeraHub/radio; chưa giao nhân sự. Cần trước: Before hardware customer demo.

Phủ các tiêu chí: CH06, CH21, CH25, CH26, CH30.

### CY-RM06 · Đóng Home/AUTO gate và an toàn theo cấu hình

Trước: AUTO63 mock complete; actual preflight/readback only.

Gate ra: Corrected v5 mock/UI then fresh bounded SITL/raw acceptance; firmware/profile/dual-link HIL before actual automatic flight.

Chủ trì đề xuất: AERIS flight adapter + autopilot/flight safety; chưa giao nhân sự. Cần trước: Before any automatic mission demonstration.

Phủ các tiêu chí: CH10, CH20, CH25.

### CY-RM07 · Bench → HIL → demo utility inspection và endurance

Trước: RM-07/08/09 general survey qualification; focus first named customer configuration.

Gate ra: Signed configuration-specific raw results, original images/inspection outputs and recipient verification; unresolved must items prevent operational acceptance.

Chủ trì đề xuất: RtR flight/payload/safety + CyberHawk evaluator; chưa giao nhân sự. Cần trước: At separately agreed California demo; no date inferred.

Phủ các tiêu chí: CH01, CH04, CH07, CH08, CH09, CH10, CH13, CH15, CH22, CH23, CH25, CH27, CH28, CH30.

### CY-RM08 · Fleet release, A/B và customer acceptance

Trước: RM-10/11 A/B and production release gates retained.

Gate ra: Official signing/install/update/support/procurement acceptance and same-configuration workflow rubric; no DJI/RAGAS superiority claim without measurement.

Chủ trì đề xuất: RtR release/commercial/support + customer approver; chưa giao nhân sự. Cần trước: Before commercial shipment/replacement claim.

Phủ các tiêu chí: CH01, CH21, CH26, CH27, CH28, CH29, CH30.

### CY-RM09 · Thermal/corona/LiDAR và môi trường mở rộng

Trước: RM-12 specialized payloads; remain conditional.

Gate ra: Model-specific calibration/processing/field data and customer output acceptance; promote to P0 immediately if formal must.

Chủ trì đề xuất: RtR sensor specialists + AERIS payload/media; chưa giao nhân sự. Cần trước: Before any contract requiring that sensor/environment.

Phủ các tiêu chí: CH16, CH17, CH18, CH23.

### CY-RM10 · Bonus obstacle avoidance, tower automation và AI nâng cao

Trước: RM-12/13 specialist patterns/AI; do not displace basic control reliability.

Gate ra: Approved sensing/standoff model, HIL/field limits and independent safety evidence; AI never receives implicit authority.

Chủ trì đề xuất: RtR sensing/flight safety + AERIS autonomy; chưa giao nhân sự. Cần trước: Only after separate scope and safe qualification.

Phủ các tiêu chí: CH24.

## Đường găng

CY-RM01 → CY-RM02/03/04 → CY-RM05, with CY-RM06 safety closure → CY-RM07 → CY-RM08. Work streams are sequencing options, not authorization for agents or hardware flight.

No staffing, effort, commercial date or sprint capacity supplied; use ordered gates/roles, not invented RICE estimates or delivery promises.

Dữ liệu và scope hiện có: [ma trận chi tiết](ACCEPTANCE-MATRIX.md). Tài liệu này không cấp quyền build/ký/chọn candidate, chạy soak/SITL/emulator, tích hợp Fly, bay thật hay liên hệ khách hàng. Phần chuẩn bị contract/corpus tiếp theo cần yêu cầu triển khai tương ứng; có thể làm bằng mock/replay trong module riêng.
