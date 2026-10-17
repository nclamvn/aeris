"""Generate a planning matrix only; never execute acceptance or contact hardware."""
import hashlib, json
from pathlib import Path

R = Path(__file__).resolve().parents[2]
P = R / 'planning/cyber64'
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()

sources = {
 'USER': {'path':'planning/cyber64/source-user.txt','scope':'USER_SUPPLIED_MEETING_SUMMARY_UNVERIFIED; typography normalized; no meeting date or formal requirements email'},
 'RM23': {'path':'docs/ROADMAP-PRIORITIES-20261013.md','scope':'Historical priority decision; runtime status statements are historical, not current observations'},
 'P21': {'path':'delivery/COMPLETION-PAYLOAD21.md','scope':'Reported isolated synthetic multi-payload console checks; no physical payload evidence'},
 'P22': {'path':'delivery/COMPLETION-PROTOCOL22.md','scope':'Reported bounded wire/corpus checks; offline inspector, no physical camera/video/dual operator'},
 'T25': {'path':'delivery/COMPLETION-TRANSPORT25.md','scope':'Reported mock routing/authority checks; no authenticated production multi-controller arbitration'},
 'A28': {'path':'delivery/COMPLETION-APROUTE28.md','scope':'Reported actual disarmed ArduPilot router with synthetic camera/gimbal peers; no physical motion or image'},
 'N31': {'path':'delivery/COMPLETION-NATIVE31.md','scope':'Development APK/host checks; corrected ART persistence and installed device journey not qualified'},
 'N44': {'path':'delivery/COMPLETION-NATIVE44.md','scope':'Reported host/browser/mock journey; Android/HeraHub Activity, input/video and physical flight not checked'},
 'M51': {'path':'delivery/COMPLETION-MAPPING51.md','scope':'Reported bounded synthetic-flat KML/readiness/review; no field mapping quality'},
 'A63': {'path':'delivery/COMPLETION-AUTO63.md','scope':'PARTIAL actual preflight and 16-item upload/readback; Home changed after ARM; no accepted AUTO flight'},
}
for item in sources.values(): item['sha256'] = sha(R/item['path'])

unknowns = {
 'U01': 'Formal CyberHawk hard requirements/nice-to-haves and PG&E decision authority not received.',
 'U02': 'Meeting date/year, demo site/date, rollout year and agreed acceptance configuration unknown; relative dates stay unanchored.',
 'U03': 'Exact customer Phase One models, serial inventory, firmware, lenses and existing DJI mount/interface ownership unknown.',
 'U04': 'Phase One SDK/API/licence, connector pinout, power, feedback, timestamp and trigger/transfer semantics unknown.',
 'U05': 'HERA custom gimbal versions, payload balance/envelope, control limits and mechanical compatibility unknown.',
 'U06': 'As-built HERA/HeraHub firmware, radio, OS/ABI, two-controller topology and production transport/security interfaces unknown.',
 'U07': 'Pilot/payload authority, handover consent, emergency override and each-link-loss/reconnect policies need joint approval.',
 'U08': 'Permitted simultaneous payload mixes, total mass/CG/power/thermal/link budgets and swap procedure unknown.',
 'U09': 'Thermal/corona/LiDAR models, APIs, calibration, time/georeferencing and required deliverables unknown.',
 'U10': 'M4E/X10 wording: equivalent distribution imaging capability versus transplantable sensor assembly unresolved.',
 'U11': '45+ minute benchmark source, precise payload/Starlink/battery, start/end definition, reserve and environmental envelope unknown.',
 'U12': 'Starlink hardware, mounting, bandwidth, control/video/data role and link-loss policy unknown.',
 'U13': 'Procurement interpretation/documentation for NDAA, scope across hardware/software/payloads, supply-chain evidence and approver unknown.',
 'U14': 'Obstacle sensing coverage/limitations, thin-wire detection capability and approved demo envelope unknown.',
 'U15': 'Measured cold/wind/rain operating envelope and raw test records unknown; notes are claims, not qualified limits.',
 'U16': 'Backpack/Jeep dimensions, full-kit mass, crew handling and setup-time acceptance threshold unknown.',
 'U17': 'Image/inspection quality, GSD/blur/accuracy/temperature/corona sensitivity and LiDAR criteria require customer agreement.',
 'U18': 'Video latency, frame-age, recovery, UI task-time and command-response thresholds require agreement and measurement.',
 'U19': 'Offline/data residency, customer upload destination, retention and cybersecurity requirements unknown.',
 'U20': 'Production installer/signing/key custody, fleet update/support/training ownership and shipment configuration unknown.',
 'U21': 'Validated inventory, assembly/test throughput, batch lead time and binding commercial dates unknown.',
 'U22': 'Tower/corridor flight patterns, standoff, obstacle model, flight authority, permissions and customer safety acceptance unknown.',
}

rows=[]
def row(id, group, title, priority, demand, gate, data, procedure, compare, passed, failed, refs, gap, unknown, owner):
 rows.append({'id':id,'group':group,'title':title,'priority':priority,'reportedDemand':demand,'source':'USER',
  'customerAcceptance':'NOT_CHECKED','criteriaState':'PROPOSED_PENDING_AGREEMENT','requiredGate':gate,
  'configurationAndData':data,'procedure':procedure,'independentComparison':compare,'passCriteria':passed,
  'failCriteria':failed,'notCheckedRule':'Missing agreed criteria/configuration, required raw evidence or physical test stays NOT_CHECKED; simulation/report hashes never grant customer PASS.',
  'existingEvidenceRefs':refs,'gap':gap,'unknownIds':unknown,'proposedOwnerRole':owner,'namedOwnerAssigned':None})

row('CH01','Procurement','Hồ sơ NDAA theo cấu hình','P0','Reported client must','PROCUREMENT',
 'BOM/as-built, suppliers, radio/payload/software inventory and procurement checklist for each delivery configuration.',
 'Customer procurement defines scope; RtR supplies traceable documents and resolves exceptions before acceptance.',
 'Authorized customer/procurement reviewer checks source records independently of sales summary.',
 'Written acceptance of the exact configuration against the customer-approved checklist; no self-issued certification.',
 'Observed excluded/undeclared component or rejected required documentation fails the agreed checklist.',
 ['USER'],'No configuration-specific procurement approval in reviewed evidence.',['U01','U13'],'RtR compliance/procurement + CyberHawk/PG&E approver')
row('CH02','Phase One','Tương thích camera khách đang sở hữu','P0','Reported client must; pending fit confirmation','BENCH',
 'Each proposed customer camera model/firmware/lens/mount, gimbal, cabling and aircraft configuration IDs; serial list held privately.',
 'Inspect fit, retention, balance, clearance, power and documented interfaces with aircraft disarmed; qualify each supported combination.',
 'Mechanical/electrical measurements and camera-native diagnostics checked against approved drawings/specifications.',
 'Every explicitly supported combination passes the approved envelope and camera health checks; exclusions listed.',
 'Collision, insecure retention, electrical violation or a claimed-supported incompatible camera fails.',
 ['USER','P21'],'No bench evidence for CyberHawk-owned Phase One hardware.',['U03','U04','U05','U08'],'RtR payload/mechanical + customer equipment engineer')
row('CH03','Phase One','Điều khiển camera và phản hồi đúng thiết bị','P0','Reported controller-settings capability','BENCH',
 'Agreed model-specific control set: exposure/ISO/aperture/focus/shutter/capture as supported; capability table, API and raw logs.',
 'Exercise supported controls, unsupported requests, busy/error/stale feedback and camera reboot; compare actual settings.',
 'Camera-native UI/API plus image EXIF/settings; separate request, ACK, setting observation, exposure and resulting file.',
 'Supported setting/capture results match target and agreed tolerance; unsupported controls disabled with reason; uncertainty remains explicit.',
 'Wrong-camera action, false success from ACK, fabricated support or stale setting shown as current fails.',
 ['P21','P22','A28'],'Generic synthetic controls do not implement or qualify the Phase One API.',['U03','U04','U18'],'AERIS payload maintainer + RtR camera integrator')
row('CH04','Phase One','Ảnh thực và truy nguyên lần chụp','P0','Derived inspection acceptance','FIELD',
 'Actual original images, camera serial/config, mission/asset ID, exposure timestamps, pose/GNSS provenance and SHA manifest.',
 'Capture stationary and moving targets; induce dropped trigger/file transfer and clock offset; reconcile requested/exposed/received counts.',
 'Independent camera originals and image checker compare hashes/EXIF, surveyed targets and capture timeline.',
 'Every delivered image has validated source lineage; missing/duplicate/uncertain captures declared; customer image quality criteria met.',
 'Trigger/ACK presented as photo, wrong asset/pose, missing original concealed or agreed quality violation fails.',
 ['M51','P22','A63'],'Current mock/replay has zero real images; image quality and time/pose calibration unqualified.',['U04','U17','U19'],'Payload/media engineer + CyberHawk inspection reviewer')
row('CH05','Phase One','Gimbal và góc quan sát kiểm tra','P0','Reported custom Phase One gimbal','BENCH',
 'Gimbal model/firmware, mounting transform, limits, mass balance, absolute/relative angle conventions and feedback.',
 'Command agreed viewpoints and limits; inject stale/wrong-device feedback and loss; repeat across permitted camera positions.',
 'Independent angle measurement/video and gimbal-native telemetry, not command ACK alone.',
 'Measured angle, stability and limits meet agreed envelope; stale/unknown feedback blocks dependent action.',
 'Unintended movement, frame/unit inversion, mechanical limit violation or fabricated stabilized state fails.',
 ['P22','A28'],'Synthetic attitude feedback only; no physical gimbal stabilization qualification.',['U04','U05','U18'],'RtR gimbal engineer + AERIS controls maintainer')
row('CH06','Phase One','Video và đổi nguồn quan sát','P0','Derived operator workflow','BENCH',
 'Actual supported stream/codec/endpoints, target identities and clock synchronization; latency measurement setup.',
 'View/switch feeds under load, frozen frames, camera/link loss and reconnect; record UI selection and command target separately.',
 'External synchronized scene/clock recording compared with decode/presentation timestamps.',
 'Feed identity/age visible; latency and recovery meet agreed budget; selecting video never silently changes command authority.',
 'Wrong feed label, frozen image shown live or unintended command-target switch fails.',
 ['P21','P22','N44'],'Stream metadata/3D rendering are not qualified real video decode.',['U04','U06','U18'],'AERIS native/video maintainer + payload integrator')
row('CH07','Aircraft','45+ phút với Phase One và Starlink','P0','Reported benchmark; mandatory status pending','FIELD',
 'Signed configuration sheet: aircraft/battery health, payload/lens/gimbal/Starlink mass, power, wind, route and reserve policy.',
 'Measure repeat flights under the agreed protocol; retain every attempt and start/end/reserve readings.',
 'Independent observer clock and autopilot/battery/Starlink logs; reconcile flight time definition.',
 'Provisional >=45 min with exact agreed setup, reserve and environmental bounds; repetitions/statistics require customer agreement.',
 'Measured run violates the signed time/reserve/safety criterion; empty/light payload run substituted fails equivalence.',
 ['USER'],'No reviewed configuration-specific 45+ minute flight evidence; simulations cannot establish endurance.',['U08','U11','U12','U15'],'RtR flight test + customer evaluator')
row('CH08','Dual operator','Quyền pilot và payload tách rõ','P0','Reported client must','HIL',
 'Two authenticated endpoints, operator roles, aircraft/camera/gimbal authority scopes and session/boot tokens.',
 'Simultaneous conflicting pilot/payload requests, wrong-role requests and third endpoint injection; inspect both displays.',
 'Independent raw command audit at receiver plus aircraft and physical payload observations.',
 'Only current authorized role controls its scope; no cross-role flight/payload command; owners visible on both stations.',
 'Any unauthorized command executed, ambiguous owner shown as granted or feed selection grants control fails.',
 ['T25','P22','A28'],'Single-GCS routing/manager fixtures do not prove two real controllers or production identity.',['U06','U07'],'AERIS authority/security + RtR radio/native integrator')
row('CH09','Dual operator','Bàn giao quyền có xác nhận','P0','Derived dual-operator safety','HIL',
 'Agreed transfer/release/revocation/emergency policy and two station logs with synchronized receiver trace.',
 'Request/accept/decline/expire handover; duplicate and late requests; crash during transfer; test emergency path separately.',
 'Receiver-side audit and physical motion determine actual authority; client labels and ACKs insufficient.',
 'Exactly one authorized owner per exclusive control scope; consent/revocation follows signed policy; ambiguous handover grants nothing.',
 'Simultaneous exclusive owners, replayed expired grant or silent takeover violates policy and fails.',
 ['T25','P22'],'No qualified two-operator handover state machine on actual topology.',['U06','U07','U18'],'AERIS authority maintainer + flight safety lead')
row('CH10','Dual operator','Mất từng tay cầm và khôi phục','P0','Derived dual-operator safety','HIL',
 'Approved pilot-loss versus payload-loss policy, RF/Starlink topology, configured autopilot failsafes and raw clocks.',
 'Lose pilot only, payload only, both, delayed packets, reboot and reconnect; repeat at relevant mission phases.',
 'Independent receiver/vehicle logs compare resulting behavior with approved firmware-specific policy.',
 'Each loss produces the agreed safe behavior and honest indication; reconnect never restores stale authority or commands automatically.',
 'Undeclared automatic failover/re-arm, stale command execution, unsafe policy deviation or hidden uncertainty fails.',
 ['T25','A28','A63'],'Fault routing fixtures exist; dual-controller flight/HIL policies and actual behavior unqualified.',['U06','U07','U12','U22'],'Flight safety lead + radio/native/authority maintainers')
row('CH11','Dual operator','Danh tính và chống phát lại','P0','Derived security prerequisite','HIL',
 'Approved pairing/credential/signing/provisioning policy and actual trusted transport endpoints.',
 'Try unauthorized station, expired/replayed grants, old boot frames, tampered messages and credential revocation.',
 'Independent security review and receiver validation records across both endpoints.',
 'Only authenticated authorized current-session commands admitted under approved policy; revocation enforced.',
 'CRC/local epoch treated as authentication, unauthorized acceptance or security bypass fails.',
 ['P22','T25'],'Current unsigned protocol replay and local fences are not cryptographic remote authentication.',['U06','U07','U19','U20'],'AERIS security + RtR link engineer; independent reviewer needed')
row('CH12','Multipayload','Discovery và capability theo payload','P0','Reported interchangeable payload need','BENCH',
 'Supported serial/model/firmware/component/proxy/manager/device topology and typed capability/version manifests.',
 'Enumerate all installed payloads; unknown firmware, missing capability, duplicate IDs and reboot/disconnect cases.',
 'Physical inventory and vendor diagnostics compared with raw discovery and UI catalog.',
 'Every installed supported device identified correctly; unknown/conflicting configuration blocks dependent controls.',
 'Invented capability, inferred identity from display order or stale catalog surviving reboot as current fails.',
 ['P22','T25','A28'],'Discovery verified with synthetic peers through actual AP; installed topology unobserved.',['U06','U08','U09'],'AERIS transport + RtR payload integrator')
row('CH13','Multipayload','Không gửi nhầm camera/gimbal','P0','Derived multipayload safety','HIL',
 'Actual multiple payloads/serial buses, target graph, command ownership and simultaneous command corpus.',
 'Interleave controls across devices; wrong responder/device/proxy ACK, duplicate, delay and reconnect cases.',
 'Independent bus capture at each payload and physical effects/file identity, not only GCS TX.',
 'Zero wrong-target executed commands in the agreed corpus; ambiguous replies remain uncertain; no unsafe automatic resend.',
 'Any action on nonselected target or ambiguous ACK promoted to execution fails.',
 ['P22','T25','A28'],'Actual AP routing foundation exists; physical devices and production trust still missing.',['U04','U06','U08','U09'],'AERIS routing maintainer + payload/HIL engineer')
row('CH14','Multipayload','Thay payload có kiểm soát','P0','Reported interchangeable payload must','BENCH',
 'Vendor-approved power-off/swap procedure, calibration and profile fingerprints for each supported payload.',
 'Perform approved swap; mismatch/partial mount/cable, stale profile and interrupted configuration commit tests.',
 'Independent installed device inventory, mechanical checklist and persisted profile/readback.',
 'New configuration explicitly inspected and approved before use; previous calibration/authority not silently reused.',
 'Unsupported live hot-swap, stale settings/identity or operation on incomplete configuration fails.',
 ['P21','T25','N44'],'No physical swap/provisioning qualification; hot-swap is not assumed supported.',['U05','U06','U08'],'RtR payload/aircraft engineer + AERIS profile maintainer')
row('CH15','Multipayload','Tổ hợp nhiều tải đồng thời','P0','Reported HERA four-payload claim; acceptance scope pending','FIELD',
 'Approved combinations with total mass/CG, ports, compute/power/link/thermal budgets, interference and endurance measurements.',
 'Bench each mix then controlled flight under approved envelope; overload/fault test without creating unsafe conditions.',
 'Independent calibrated mass/power/temperature measurements and synchronized per-payload data/flight logs.',
 'Only explicitly tested combinations are supported; each meets signed budgets and flight/media criteria.',
 'Marketing count or endpoint count used as capacity, budget breach or cross-payload fault concealed fails.',
 ['USER','P21','A28'],'Three synthetic cameras/two gimbals do not establish four physical payload capacity.',['U08','U09','U11','U15'],'RtR systems/flight test + AERIS performance maintainer')
row('CH16','Multipayload','Thermal workflow','P1','Reported other-contract payload; promote if formal must','FIELD',
 'Thermal sensor model, radiometric/nonradiometric capability, calibration, original files and customer defect criteria.',
 'Inspect agreed known-temperature/utility targets; switch EO/thermal and preserve acquisition settings/provenance.',
 'Independent reference measurements/vendor analysis and customer review.',
 'Model-specific outputs meet agreed inspection criteria; radiometric claims only for validated radiometric data.',
 'Colored EO/rendered palette claimed as measured temperature or missing calibration concealed fails.',
 ['P21'],'Synthetic thermal fixture only; no qualified sensor or temperature evidence.',['U09','U17'],'Thermal specialist + AERIS payload/media maintainer')
row('CH17','Multipayload','Corona workflow','P1','Reported other-contract payload; promote if formal must','FIELD',
 'Sensor model, API, sensitivity/environment/calibration and known-target acceptance protocol.',
 'Capture agreed targets and negatives with settings/context and false/missed detection accounting.',
 'Independent reference instrumentation and customer inspection specialist.',
 'Agreed detection/inspection criteria met with originals and environmental context retained.',
 'Unvalidated AI/rendering substituted for sensor output or agreed missed/false detection budget exceeded fails.',
 ['USER'],'No reviewed physical corona integration or validation.',['U09','U15','U17'],'Corona specialist + payload integrator')
row('CH18','Multipayload','LiDAR workflow','P1','Reported other-contract payload; promote if formal must','FIELD',
 'Sensor/IMU/GNSS models, calibration, synchronization, coordinate/height datum, raw files and reference survey.',
 'Acquire agreed route; process with declared tooling; test gaps/clock offset and recoverable partial acquisition.',
 'Independent surveyed checkpoints and point-cloud quality analysis.',
 'Agreed accuracy/completeness criteria met in named datum; raw/processed lineage preserved.',
 'Wrong datum/time alignment or simulated points presented as real LiDAR fails.',
 ['M51'],'KML/readiness foundations do not integrate or validate LiDAR.',['U09','U17','U19'],'LiDAR/geodesy specialist + AERIS data maintainer')
row('CH19','Multipayload','Cảm biến kiểm tra distribution','P0','Reported client must; M4E/X10 examples ambiguous','BENCH',
 'Clarified imaging functions and size/mass; actual selected sensor model/interface, not inferred drone camera transplantation.',
 'Map formal distribution tasks to supported sensor/control/media capabilities and bench exact selected assembly.',
 'Customer requirement-to-output review and actual sensor diagnostics/original images.',
 'Chosen assembly delivers signed distribution task capabilities with declared exclusions.',
 'Assuming M4E/X10 modules are reusable without proof or missing mandatory imaging function fails.',
 ['USER','P21'],'No confirmed distribution sensor choice or interface.',['U01','U09','U10','U17'],'CyberHawk inspection lead + RtR payload architect')
row('CH20','Flight operations','Preflight → upload/readback → AUTO → review','P0','Derived mission safety; tower AUTO is potential capability','SITL_THEN_HIL_FIELD',
 'Pinned firmware/as-built profiles, Home/datum, fence/failsafe, mission camera targets, post-arm Home approval and raw capture.',
 'Qualify corrected mock first, fresh SITL next; read back after Home/boot changes; then physical gates before customer operational claim.',
 'Independent full raw decoder/semantic oracle and vehicle execution logs with navigation, terminal RTL and landing/disarm evidence.',
 'Fresh approved profile/Home/mission confirmed; full execution criteria met; uncertain/failure runs never accepted from ACK/landing alone.',
 'Home change silently ignored, stale preflight reused, partial readback or absent AUTO evidence promoted to success fails.',
 ['A63','M51'],'AUTO63 PARTIAL; corrected v5 post-arm approval and positive actual AUTO not qualified.',['U06','U07','U22'],'AERIS flight adapter + autopilot/flight test lead')
row('CH21','Operator UX','Cockpit kiểm tra công trình cho hai người','P0','Derived high-frequency inspection workflow','BENCH',
 'Representative tasks, two stations, large display, sunlight/gloves conditions as agreed, telemetry/video/authority states.',
 'Pilot and payload operator complete named tasks and faults; record actions/time/errors and workload with counterbalanced trials.',
 'Observer-coded task completion and raw event/video traces; optional common-configuration RAGAS/DJI workflow comparison.',
 'Critical identity/owner/age/safety visible; no critical wrong-target errors; agreed usability thresholds met.',
 'Hidden loss/authority state, misleading button enabled state or critical target/flight error fails.',
 ['P21','N44','A63'],'Host UI foundations exist; two-operator hardware usability and comparative superiority unmeasured.',['U06','U07','U18'],'AERIS UX/native + customer pilot and payload operator')
row('CH22','Aircraft','Backpack và Jeep field deployment','P0','Reported client must','FIELD',
 'Complete mission kit incl cameras/gimbal, batteries, Starlink, controllers, backpack and Jeep storage dimensions.',
 'Pack, load, carry, unfold, inspect and ready the kit on representative site; repeat and record setup/teardown.',
 'Independent scales/dimensions/stopwatch and customer equipment team observation.',
 'Full agreed daily kit fits chosen transport and meets agreed handling/setup limits without damage or omitted essentials.',
 'Aircraft-only fit substituted for full-kit criterion or unsafe packing/handling fails.',
 ['USER'],'Foldability/backpack statement has no reviewed complete-kit field evidence.',['U08','U12','U16'],'RtR field engineer + CyberHawk equipment team')
row('CH23','Aircraft','Môi trường gió/lạnh/mưa','P1','Reported HERA test claims; customer envelope pending','FIELD',
 'Approved environmental envelope, weather instruments, exact payload and original test records; -30°F is supplied claim only.',
 'Review historical raw tests then perform authorized bounded qualification for the required envelope; no inferred rain/wind limit.',
 'Independent weather measurements, full flight logs and inspection outputs.',
 'Agreed environmental and safety/quality criteria met on the exact configuration.',
 'Undocumented extreme-weather limit or comparison against other aircraft asserted as measured acceptance fails.',
 ['USER'],'No reviewed raw records establish those marketing/meeting claims or rain rating.',['U11','U15','U17'],'RtR environmental/flight test + customer safety reviewer')
row('CH24','Aircraft','Tránh vật cản trong phạm vi công bố','P2','Reported customer bonus; cannot remove mandatory flight safety','HIL_THEN_FIELD',
 'Sensor coverage, degraded states, supported objects, wire capability evidence, standoff and approved test targets.',
 'Test only approved safe envelope with independent safety measures; faults/occlusion/degraded state tests before field.',
 'Independent ground-truth distances and synchronized sensor/vehicle logs.',
 'Agreed bonus criterion met with limitations visible; no claim of wire protection without dedicated evidence.',
 'Unavailable sensing shown available, unsafe avoidance action or unsupported thin-wire capability claimed fails.',
 ['USER'],'No reviewed integrated obstacle-avoidance or thin-wire detection proof.',['U14','U22'],'RtR sensing/flight safety + AERIS status UI maintainer')
row('CH25','Connectivity','Starlink và mất đường truyền','P0','Reported plug-and-play; benchmark component','HIL_THEN_FIELD',
 'Exact Starlink equipment, mount/power, RF/network diagram and approved control/video/data roles.',
 'Provision, inspect identity, measure bandwidth/power; impair Starlink versus local radio separately and test approved loss policy.',
 'Independent packet/power measurements and autopilot/native logs; real interruption, not only a UI toggle.',
 'Declared roles and budgets met; degraded links shown separately; no unauthorized automatic control-path migration.',
 'Unknown command path, unsafe loss behavior, hidden stale video or power/interference budget violation fails.',
 ['USER','T25'],'Mock multi-link broker does not qualify Starlink hardware or production failover.',['U06','U07','U11','U12'],'RtR radio/network + AERIS transport/video maintainers')
row('CH26','Delivery','Offline, bảo mật và dữ liệu khách','P0','Derived enterprise acceptance; final customer scope pending','BENCH',
 'Agreed offline maps/workflow, storage quota, network allowlist, destination permissions and retention policy.',
 'Disconnect internet; exercise allowed workflow and evidence export; inspect network flows and access control; no real client upload without authorization.',
 'Independent network capture and filesystem/hash/security review against signed data policy.',
 'Required offline tasks and approved data handling work; no undeclared external transfer or evidence deletion.',
 'Unexpected upload, inaccessible mandatory offline function or silent evidence cleanup fails.',
 ['N44','M51'],'Mock persistence is not customer-approved cybersecurity/native offline acceptance.',['U06','U19','U20'],'AERIS security/storage + customer IT reviewer')
row('CH27','Delivery','Review và gói bàn giao inspection','P0','Derived proof of useful inspection output','FIELD',
 'Real inspection asset list, original images/data, mission/payload/operator/calibration manifests and recipient verification tool.',
 'Export, interrupt/resume as supported, verify on independent receiver; inject missing/corrupt/wrong-asset data.',
 'Receiver hashes and semantic asset/time/coordinate checks plus customer inspection of originals.',
 'Complete agreed package accepted on receiver; partial/corrupt packages remain unpublished and exceptions explicit.',
 'Corrupt/missing evidence declared complete or simulated captures counted as real files fails.',
 ['M51','A63'],'Foundational review/evidence work exists; CyberHawk real-data schema and receiver acceptance unqualified.',['U04','U09','U17','U19'],'AERIS evidence/media maintainer + customer recipient')
row('CH28','Delivery','Đào tạo và nghiệm thu đội vận hành','P0','Derived fleet migration prerequisite','FIELD',
 'Supported configuration/manual, simulator evidence labels, training tasks, support/escalation and acceptance signatories.',
 'Representative crew performs setup, manual inspection, payload actions, agreed faults and evidence handoff without developer intervention.',
 'Customer evaluator scores predefined tasks/errors and records explicit sign-off or exceptions.',
 'Agreed critical tasks passed on supported hardware; limitations, recovery procedures and training records delivered.',
 'Mock/replay relabeled as actual operation or unresolved critical defect omitted from handoff fails.',
 ['N44','A63'],'No customer crew/HeraHub/field acceptance; simulator fidelity and actual operation are separate.',['U01','U02','U18','U20'],'RtR training/support + CyberHawk operations lead')
row('CH29','Procurement','Batch 7–10 và lead time','P1','Reported tentative commercial estimate','COMMERCIAL',
 'Configuration-specific stock, supplier commitments, assembly/test capacity, spares/warranty and dated proposal.',
 'Commercial/manufacturing owner validates delivery plan including qualification and procurement dependencies.',
 'Independent inventory/PO/test throughput records checked against dated proposal.',
 'Authorized written delivery commitment on agreed configuration; dates explicitly tied to order/acceptance conditions.',
 'Unsubstantiated one-month estimate presented as committed delivery or required qualification omitted fails review.',
 ['USER'],'No capacity/inventory evidence; 1 month and 3–4 months remain meeting estimates.',['U02','U20','U21'],'RtR commercial/manufacturing; named owner unassigned')
row('CH30','Native runtime','Cài và vận hành trên HeraHub','P0','Derived required control-station readiness','BENCH_THEN_HIL',
 'As-built OS/ABI, approved native package, input/video/MCU/radio adapters, storage/power budgets and install/update policy.',
 'Install approved test artifact when separately authorized; complete native journey, focus/loss/reboot/restart/update and two-station tests.',
 'On-device native logs, external input/video measurements and persistent evidence hashes after restart.',
 'Supported hardware journey works within agreed budgets; restart restores records but no stale authority or flight commands.',
 'Development host/WebView/mock presented as HeraHub-qualified, evidence loss or authority restored automatically fails.',
 ['N31','N44','A63'],'Development APK and host/native seams are not installed HeraHub flight qualification.',['U06','U18','U19','U20'],'AERIS native maintainer + RtR HeraHub/radio engineer')

roadmap = [
 {'id':'CY-RM01','phase':'Now','priority':'P0','title':'Chốt requirements/configuration và hồ sơ procurement','status':'PLANNED_INTAKE_PENDING','previous':'RM-03 intake; no CyberHawk acceptance slice','covers':['CH01','CH02','CH07','CH19','CH22','CH29'],'dependsOn':[], 'owner':'RtR product/payload/procurement + CyberHawk equipment lead','needBy':'Before protocol/hardware baseline and any proposal commitment','exit':'Formal must/nice list, exact Phase One inventory, target kit/link topology and named approvers; unknowns remain open otherwise'},
 {'id':'CY-RM02','phase':'Now','priority':'P0','title':'Phase One contract và corpus điều khiển/capture','status':'NOT_STARTED','previous':'Generic payload routing before named-camera qualification','covers':['CH02','CH03','CH04','CH05','CH06'],'dependsOn':['CY-RM01'],'owner':'AERIS payload/media + RtR camera/gimbal integrator','needBy':'Before physical bench demo','exit':'Model/version capability contract, raw reference vectors, command/result/file distinctions and negative replay; then exact camera bench acceptance'},
 {'id':'CY-RM03','phase':'Now','priority':'P0','title':'Dual-operator authority, handover và loss contract','status':'NOT_STARTED','previous':'RM-13 multi-operator/trainer P2 Later','covers':['CH08','CH09','CH10','CH11','CH21'],'dependsOn':['CY-RM01'],'owner':'AERIS authority/security/native + RtR flight safety/radio','needBy':'Before two-controller HIL or customer operational demo','exit':'Approved roles/loss/emergency policy, authenticated endpoint contract, no dual exclusive owner/no stale restoration in replay; then two-station HIL'},
 {'id':'CY-RM04','phase':'Now','priority':'P0','title':'Tổ hợp payload và routing dùng chung','status':'FOUNDATION_SCOPED_HARDWARE_OPEN','previous':'RM-04 generic routing preparation; APROUTE28 scoped SITL achieved','covers':['CH12','CH13','CH14','CH15','CH19'],'dependsOn':['CY-RM01'],'owner':'AERIS routing/profile + RtR systems/payload','needBy':'Before advertised combination or swap demo','exit':'Approved combinations, identity/profile budgets, wrong-target/loss/reboot corpus and actual per-bus/physical bench evidence'},
 {'id':'CY-RM05','phase':'Next','priority':'P0','title':'Native cockpit, input/video và installed journey','status':'HOST_FOUNDATION_DEVICE_OPEN','previous':'RM-05/06 native/input/video already P0; prioritize inspection and two stations','covers':['CH06','CH21','CH25','CH26','CH30'],'dependsOn':['CY-RM02','CY-RM03','CY-RM04'],'owner':'AERIS native/video/UX + RtR HeraHub/radio','needBy':'Before hardware customer demo','exit':'Actual supported HeraHub installation, input/video/authority workflow, measured latency/resource budgets and restart/evidence recovery'},
 {'id':'CY-RM06','phase':'Next','priority':'P0','title':'Đóng Home/AUTO gate và an toàn theo cấu hình','status':'PARTIAL_AUTO63_NO_AUTO_ACCEPTANCE','previous':'AUTO63 mock complete; actual preflight/readback only','covers':['CH10','CH20','CH25'],'dependsOn':['CY-RM01'],'owner':'AERIS flight adapter + autopilot/flight safety','needBy':'Before any automatic mission demonstration','exit':'Corrected v5 mock/UI then fresh bounded SITL/raw acceptance; firmware/profile/dual-link HIL before actual automatic flight'},
 {'id':'CY-RM07','phase':'Next','priority':'P0','title':'Bench → HIL → demo utility inspection và endurance','status':'BLOCKED_PHYSICAL_INPUTS','previous':'RM-07/08/09 general survey qualification; focus first named customer configuration','covers':['CH01','CH04','CH07','CH08','CH09','CH10','CH13','CH15','CH22','CH23','CH25','CH27','CH28','CH30'],'dependsOn':['CY-RM02','CY-RM03','CY-RM04','CY-RM05','CY-RM06'],'owner':'RtR flight/payload/safety + CyberHawk evaluator','needBy':'At separately agreed California demo; no date inferred','exit':'Signed configuration-specific raw results, original images/inspection outputs and recipient verification; unresolved must items prevent operational acceptance'},
 {'id':'CY-RM08','phase':'Next','priority':'P0','title':'Fleet release, A/B và customer acceptance','status':'NOT_STARTED','previous':'RM-10/11 A/B and production release gates retained','covers':['CH01','CH21','CH26','CH27','CH28','CH29','CH30'],'dependsOn':['CY-RM07'],'owner':'RtR release/commercial/support + customer approver','needBy':'Before commercial shipment/replacement claim','exit':'Official signing/install/update/support/procurement acceptance and same-configuration workflow rubric; no DJI/RAGAS superiority claim without measurement'},
 {'id':'CY-RM09','phase':'Later_OR_PROMOTE_IF_FORMAL_MUST','priority':'P1','title':'Thermal/corona/LiDAR và môi trường mở rộng','status':'MODEL_AND_CRITERIA_UNKNOWN','previous':'RM-12 specialized payloads; remain conditional','covers':['CH16','CH17','CH18','CH23'],'dependsOn':['CY-RM01','CY-RM04'],'owner':'RtR sensor specialists + AERIS payload/media','needBy':'Before any contract requiring that sensor/environment','exit':'Model-specific calibration/processing/field data and customer output acceptance; promote to P0 immediately if formal must'},
 {'id':'CY-RM10','phase':'Later','priority':'P2','title':'Bonus obstacle avoidance, tower automation và AI nâng cao','status':'NOT_QUALIFIED','previous':'RM-12/13 specialist patterns/AI; do not displace basic control reliability','covers':['CH24'],'dependsOn':['CY-RM06','CY-RM07'],'owner':'RtR sensing/flight safety + AERIS autonomy','needBy':'Only after separate scope and safe qualification','exit':'Approved sensing/standoff model, HIL/field limits and independent safety evidence; AI never receives implicit authority'},
]

matrix={'version':1,'id':'CYBER64','date':'2026-10-15','timezone':'Asia/Ho_Chi_Minh','scope':'Planning overlay; no product/hardware acceptance','formalRequirementsReceived':False,'customerSignoff':None,'meetingDate':None,'demoDate':None,'rolloutYear':None,
 'sources':sources,'unknowns':unknowns,'criteria':rows,'customerAcceptanceSummary':'NOT_CHECKED',
 'thresholdPolicy':'All engineering criteria are proposed pending agreement; the 45+ minute number is reported by the meeting note and its binding scope is unknown. No fabricated latency/quality/weather/endurance limits.',
 'statusPolicy':{'PASS':'Only completed required gate, exact agreed configuration/criteria, independent evidence and authorized sign-off can establish customer acceptance; not granted by this planning artifact.','FAIL':'Observed violation of agreed criteria; retain raw evidence.','NOT_CHECKED':'Missing data, agreement, physical execution, valid evidence or sign-off.','SCOPE_LIMITED_FOUNDATION':'Prior mock/SITL report available; never promoted to customer PASS.'}}
preservation=json.loads((R/'evidence/cyber64/preservation-before.json').read_text())
matrix['preservationWarning']={'receipt':'evidence/cyber64/preservation-before.json','missingAtIntake':len([a for a in preservation['failures'] if 'error' in a]),'changedAtIntake':len([a for a in preservation['failures'] if 'actual' in a]),'restorationPerformed':False,'cause':'UNKNOWN','fullPreservationGate':'FAIL_PREEXISTING_MISSING_PATHS','effect':'Prior report content can be cited at its scope; missing historical artifacts cannot be assumed available or used to grant runtime/product acceptance.'}
overlay={'version':1,'date':'2026-10-15','supersedesPriorityOnly':'docs/ROADMAP-PRIORITIES-20261013.md','historicalStatusesUnchanged':True,'items':roadmap,'namedOwnersAssigned':False,'datesCommitted':False,
 'tradeoffs':['Dual-operator promoted from RM-13 Later/P2 to customer P0.','Named Phase One compatibility before broad generic camera features or new AI.','Multi-payload safety/target identity/physical configuration budgets remain P0; thermal/corona/LiDAR models conditional on formal must list.','Extra visual simulator polish, general-purpose infrastructure extensions and broad autonomous patterns move behind customer control/media reliability.','Survey/KML/Home/readback and evidence integrity retained as shared foundation; unresolved AUTO63 safety is not deferred away.','No ENDURE restart, interval stitching, signed Fly integration or signature is authorized here; current runtime/endurance status not reassessed. Existing release gates remain mandatory.'],
 'capacity':'No staffing, effort, commercial date or sprint capacity supplied; use ordered gates/roles, not invented RICE estimates or delivery promises.',
 'criticalPath':'CY-RM01 → CY-RM02/03/04 → CY-RM05, with CY-RM06 safety closure → CY-RM07 → CY-RM08. Work streams are sequencing options, not authorization for agents or hardware flight.'}

(P/'acceptance-matrix.json').write_text(json.dumps(matrix,ensure_ascii=False,indent=2)+'\n')
(P/'roadmap.json').write_text(json.dumps(overlay,ensure_ascii=False,indent=2)+'\n')

def safe(s): return s.replace('|',' / ').replace('\n',' ')
md=['# CyberHawk · Ma trận nghiệm thu HERA / AERIS','', '15/10/2026 · **PLANNING_COMPLETE / CUSTOMER_ACCEPTANCE_NOT_CHECKED**','',
 'Nguồn đầu vào là ghi chú cuộc họp do chủ việc cung cấp, chưa phải requirements email hay dữ liệu nghiệm thu. Các mô tả HERA là claim; cấu hình thực và phạm vi NDAA phải được chủ thể có thẩm quyền xác nhận. Không kết luận pháp lý hoặc chứng nhận từ tài liệu này.', '',
 'Tất cả tiêu chí dưới đây là đề xuất chờ thống nhất. Mọi hàng có trạng thái nghiệm thu khách hàng **NOT_CHECKED**. Hash báo cáo cũ chỉ xác nhận nội dung đã đọc; không phải chạy lại test hay xác nhận phần cứng. Ngày họp, ngày demo và năm triển khai chưa biết; không suy ra từ “đầu năm tới”.','',
 'Cảnh báo toàn vẹn: kiểm đầu lượt phát hiện '+str(matrix['preservationWarning']['missingAtIntake'])+' đường dẫn bảo vệ thiếu, nguyên nhân UNKNOWN. Không tự khôi phục hoặc sửa lịch sử; gate toàn bộ hồ sơ đang FAIL_PREEXISTING_MISSING_PATHS. Báo cáo và log sự cố ở evidence/cyber64.','',
 '| ID | Tiêu chí | Ưu tiên | Gate cần đạt | Gap hiện tại |','|---|---|---|---|---|']
for q in rows: md.append('| '+' | '.join(safe(q[k]) for k in ['id','title','priority','requiredGate','gap'])+' |')
md+=['','## Quy tắc kết luận','','PASS chỉ khi đã chốt tiêu chí/cấu hình, thực hiện gate bắt buộc, đủ bằng chứng đối chiếu và có nghiệm thu đúng thẩm quyền. FAIL là vi phạm quan sát được với tiêu chí đã thống nhất. Thiếu dữ liệu, tiêu chí, thử nghiệm hoặc sign-off là NOT_CHECKED; không gán FAIL cho một phép thử chưa chạy. MOCK/SITL không thay bench/HIL/field. ACK không chứng minh chuyển động, exposure, ảnh thực hay hoàn thành nhiệm vụ.','']
for q in rows:
 md += ['## '+q['id']+' · '+q['title'],'',f"**{q['priority']} · {q['requiredGate']} · NOT_CHECKED · PROPOSED_PENDING_AGREEMENT**",'', '**Căn cứ:** '+q['reportedDemand']+'; source USER.', '', '**Cấu hình/dữ liệu:** '+q['configurationAndData'],'','**Cách kiểm:** '+q['procedure'],'','**Đối chiếu độc lập cần có:** '+q['independentComparison'],'','**PASS đề xuất:** '+q['passCriteria'],'','**FAIL đề xuất:** '+q['failCriteria'],'','**Gap:** '+q['gap'],'','**Unknown:** '+', '.join(q['unknownIds'])+'. **Chủ trì đề xuất:** '+q['proposedOwnerRole']+'; chưa giao người cụ thể.','', '**Bằng chứng nền đã đọc:** '+', '.join(f"[{ref}](../../{sources[ref]['path']})" for ref in q['existingEvidenceRefs'])+'. Chỉ dùng trong scope của nguồn.','']
md+=['## Danh sách chưa biết','']+[f'- **{k}:** {v}' for k,v in unknowns.items()]
md+=['','## Nguồn và phạm vi bằng chứng','']+[f"- **{k}:** [{v['path']}](../../{v['path']}) — {v['scope']}. SHA-256: `{v['sha256']}`." for k,v in sources.items()]
(P/'ACCEPTANCE-MATRIX.md').write_text('\n'.join(md)+'\n')

md=['# AERIS · Ưu tiên CyberHawk từ 15/10/2026','', '**Bản overlay mới, giữ nguyên roadmap lịch sử và source/candidate/ENDURE.** Đổi thứ tự phát triển theo nhu cầu utility inspection, không đổi trạng thái nghiệm thu của milestone cũ. Mục tiêu khảo sát vẫn là nền dùng chung.','',
 'Điểm đổi lớn: Phase One đúng model khách và dual-operator lên P0; routing nhiều payload phải gắn cấu hình vật lý được kiểm. Không đoán ngày demo, số tuần triển khai hoặc khả năng giao hàng.','',
 '| ID | Nhóm | Ưu tiên | Hạng mục / trạng thái | Phụ thuộc |','|---|---|---|---|---|']
for q in roadmap:md.append(f"| {q['id']} | {q['phase']} | {q['priority']} | {q['title']} / {q['status']} | {', '.join(q['dependsOn']) or 'Intake'} |")
md+=['','## Trước → sau / đánh đổi','']+['- '+v for v in overlay['tradeoffs']]
md+=['','## Gate và chủ trì','']
for q in roadmap:md += ['### '+q['id']+' · '+q['title'],'','Trước: '+q['previous']+'.','', 'Gate ra: '+q['exit']+'.','', 'Chủ trì đề xuất: '+q['owner']+'; chưa giao nhân sự. Cần trước: '+q['needBy']+'.','', 'Phủ các tiêu chí: '+', '.join(q['covers'])+'.','']
md+=['## Đường găng','',overlay['criticalPath'],'',overlay['capacity'],'',
 'Dữ liệu và scope hiện có: [ma trận chi tiết](ACCEPTANCE-MATRIX.md). Tài liệu này không cấp quyền build/ký/chọn candidate, chạy soak/SITL/emulator, tích hợp Fly, bay thật hay liên hệ khách hàng. Phần chuẩn bị contract/corpus tiếp theo cần yêu cầu triển khai tương ứng; có thể làm bằng mock/replay trong module riêng.']
(P/'ROADMAP.md').write_text('\n'.join(md)+'\n')
print(json.dumps({'criteria':len(rows),'unknowns':len(unknowns),'roadmapItems':len(roadmap),'sources':len(sources)}))
