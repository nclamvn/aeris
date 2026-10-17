#!/usr/bin/env python3
"""Build an additive research baseline. No application imports or flight I/O."""
import datetime, hashlib, html, json, re
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
NOW = datetime.datetime.now(datetime.timezone.utc).isoformat()
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def write(name, data):
    (HERE/name).write_text(json.dumps(data, ensure_ascii=False, indent=2)+'\n')

sources = json.loads((HERE/'sources.json').read_text())
by_source = {s['id']:s for s in sources}
releases = json.loads((HERE/'snapshots/releases.json').read_text())
versions = {r['tag_name']:r for r in releases}
old = json.loads((ROOT/'research/ragas-baseline/snapshots/ragas-releases.json').read_text())
current = versions['v4.0.14-b111']
previous = next(x for x in old if x['tag_name']==current['tag_name'])
manifest = json.loads((HERE/'snapshots/v4.0.14-b111--manifest-prod.json').read_text())
manifest_old = json.loads((ROOT/'research/herahub-software-20261012/snapshots/ragas-release-manifest.json').read_text())
claims=[]
def claim(cid, tag, label, value):
    s=by_source[tag]
    text=(HERE/'snapshots'/s['snapshot']).read_text()
    span=next(line for line in text.splitlines() if line.startswith('- **'+label+'**:'))
    claims.append({'id':cid, 'entity':tag+' / '+label, 'field':'publisher_statement', 'value':value,
                   'evidence_span':span,'extraction':'normalized','tier':'A',
                   'capture':{'url':s['url'],'fetched_at':s['fetched_at'],'snapshot':s['snapshot'],
                              'source':'Real-Time-Robotics/ragas-release','origin_id':'rtr-ragas-publisher'},
                   'scope':'Maintainer claim for this release; binary behavior NOT_CHECKED'})

specs=[
('C01','Camera Commands Reach the Autopilot','Giữ lệnh camera khi upload.'),
('C02','Surveys Laid Out the Way QGC Lays Them','Lưới nhập theo QGC.'),
('C03','Correct Area, Time and Photos','Sửa tổng khảo sát.'),
('C04','Photo Counts You Can Trust','Sửa khoảng chụp và làm tròn.'),
('C05','Layout Settings Survive a Round Trip','Giữ tùy chọn lưới qua nhập xuất.'),
('C06','Each Waypoint Its Own Altitude Mode','Chế độ cao độ từng waypoint.'),
('C07','Above Terrain, Calculated for You','Đổi terrain sang AMSL; chặn khi thiếu.'),
('C08','Where It Runs','3D dành cho Android ARM64.'),
('C09','Plan On the Surface','Sửa điểm trên địa hình.'),
('C10','Quick to Come Back To','Giữ góc nhìn và cache terrain.'),
('C11','Trigger Distance 0 in Manual','Khoảng 0 hiện số ảnh chưa biết.'),
('C12','Photos Taken vs Planned','Tách số ảnh báo về và dự kiến.'),
('C13','More Capture Options','Hover, refly và turnaround.'),
('C14','Warned Before It Is Too Fast','Cảnh báo vượt nhịp camera.'),
('C15','Ground Clearance Chart','Độ hở theo terrain dưới máy bay.'),
('C16','GSD You Can Rely On','GSD thuộc nhiệm vụ đã upload.'),
('C17','Resume Where It Stopped','Resume từ waypoint đã tới cuối.'),
('C18','Choose How It Takes Off','Hai cách lấy độ cao cất cánh.'),
('C19','Type the Exact Position','Nhập vị trí bằng số.'),
('C20','Circle Fence Around Home','Fence tròn quanh Home.'),
('C21','Cameras Found Automatically','Tự nhận diện các camera.'),
('C22','Reboot the Aircraft From RAGAS','Gửi reboot và báo thất bại.'),
('C23','Takeoff Placed by Tap Counts','Đổi takeoff cập nhật dự toán.'),
('C24','Camera Commands on a Waypoint','Chụp theo thời gian tại waypoint.'),
]
for cid,label,value in specs:claim(cid,'v4.0.14-b111',label,value)
for cid,label,value in [specs[i] for i in [1,2,3,4,7,8]]:
    claim(cid+'-4010','v4.0.10-b111',label,value)
(HERE/'claims.jsonl').write_text(''.join(json.dumps(c,ensure_ascii=False)+'\n' for c in claims))
(HERE/'domain.yaml').write_text('''domain: ragas54
entity_label: Version-scoped RAGAS publisher claims
schema:
  type_field: null
  fields: [publisher_statement, runtime_test_evidence, installed_apk_version]
rollup_field: null
universe:
  estimate: null
  basis: Selected release claims, not exhaustive software capabilities
refresh_days: {default: 7}
alias_map: {}
ambiguous_clusters: []
domain_gates:
  no_inferred_fields: [publisher_statement, runtime_test_evidence, installed_apk_version]
''')

asset_deltas=[]
for a in current['assets']:
    b=next((x for x in previous['assets'] if x['name']==a['name']),None)
    asset_deltas.append({'name':a['name'],'id_unchanged':bool(b and a['id']==b['id']),
                         'digest_unchanged':bool(b and a.get('digest')==b.get('digest')),
                         'size_unchanged':bool(b and a['size']==b['size']),
                         'current_id':a['id'],'old_id':None if b is None else b['id'],
                         'current_digest':a.get('digest'),'old_digest':None if b is None else b.get('digest'),
                         'binary_bytes_downloaded_or_verified':False})
def bullets(body):
    return {m.group(1):m.group(2) for m in re.finditer(r'^- \*\*(.+?)\*\*: (.+)$',body,re.M)}
new_b=bullets(current['body']); pre_b=bullets(versions['v4.0.10-b111']['body'])
baseline={'schema':1,'created_at':NOW,'kind':'RESEARCH_BASELINE_NOT_PRODUCT_ACCEPTANCE',
 'latest_in_captured_release_list':current['tag_name'],'captured_release_count':len(releases),
 'published_at':current['published_at'],'updated_at':current['updated_at'],
 'commit_4014':json.loads((HERE/'snapshots/tag-4014.json').read_text())['object'],
 'commit_4010':json.loads((HERE/'snapshots/tag-4010.json').read_text())['object'],
 'readme_head':json.loads((HERE/'snapshots/main-head.json').read_text())['sha'],
 'readme_badge':'4.0.0 (build 4)',
 'metadata_gate':{'status':'FAIL_METADATA_IDENTITY_CONSISTENCY','tag_build':111,'apk_filename_build':111,
                  'android_update_manifest_build':manifest['buildNumber'],'previous_manifest_build':manifest_old['buildNumber'],
                  'internal_apk_build':'NOT_CHECKED','binary_signer':'NOT_CHECKED',
                  'conclusion':'Publisher manifest now declares112 while tag/name remain111; do not infer APK internal version or code change.'},
 'old_capture_comparison':{'source':'research/ragas-baseline/snapshots/ragas-releases.json',
  'old_sha256':sha(ROOT/'research/ragas-baseline/snapshots/ragas-releases.json'),
  'old_release_updated_at':previous['updated_at'],'old_notes_sha256':hashlib.sha256(previous['body'].encode()).hexdigest(),
  'current_notes_sha256':hashlib.sha256(current['body'].encode()).hexdigest(),
  'notes_equal_raw':current['body']==previous['body'],
  'notes_equal_after_line_ending_normalization':current['body'].splitlines()==previous['body'].splitlines(),
  'manifest_changed_fields':{k:{'old':manifest_old.get(k),'current':manifest.get(k)} for k in set(manifest_old)|set(manifest)
                            if manifest_old.get(k)!=manifest.get(k) and k!='releaseNotes'},
  'manifest_release_notes_equal_normalized':manifest_old['releaseNotes'].splitlines()==manifest['releaseNotes'].splitlines(),
  'assets':asset_deltas},
 'comparison_4010_to_4014':{'method':'Published bullet labels and text; no implementation/source diff or first-introduction inference',
  'same_labels_same_text':sorted(k for k in new_b.keys()&pre_b.keys() if new_b[k]==pre_b[k]),
  'same_labels_changed_text':sorted(k for k in new_b.keys()&pre_b.keys() if new_b[k]!=pre_b[k]),
  'mentioned_in_4014_not_4010':sorted(new_b.keys()-pre_b.keys()),
  'only_4010':sorted(pre_b.keys()-new_b.keys())},
 'versions':[{'tag':x['tag_name'],'published_at':x['published_at'],'updated_at':x['updated_at'],
              'prerelease':x['prerelease'],'url':x['html_url'],'assets':[{k:a.get(k) for k in ['id','name','size','digest','created_at','updated_at','browser_download_url']} for a in x['assets']]}
             for x in releases],
 'runtime_ragas':'NOT_CHECKED','ap_claims_are_not_runtime_evidence':True}
write('baseline.json',baseline)

# Retained evidence is inventoried, not re-executed or promoted to RAGAS proof.
qgc_summary=json.loads((ROOT/'evidence/qgc03/verification-summary.json').read_text())
reuse={'created_at':NOW,'scope':'Read-only hash/lineage validation of retained AERIS/QGC evidence, no new application run',
 'historical_qgc03':{k:qgc_summary[k] for k in ['result','strict_universal_Home_roundtrip','camera_navigation_roundtrip','actual_SITL_flights','simulated_CAM_events','CMD_scope','limits']},
 'receipt_checks':[], 'fixtures':[]}
for name,pin in qgc_summary['reports'].items():
    p=ROOT/'evidence/qgc03'/name
    reuse['receipt_checks'].append({'path':str(p.relative_to(ROOT)),'expected':pin['sha256'],'actual':sha(p),'matches':sha(p)==pin['sha256'],
                                    'historical_passed':pin['passed'],'historical_failed':pin['failed'],'rerun':False})
for folder in ['desktop','roundtrip03']:
    p=ROOT/'app/fixtures/qgc'/folder/'provenance.json'
    provenance=json.loads(p.read_text())
    for f in provenance['fixtures']:
        path=p.parent/f['file']
        reuse['fixtures'].append({'id':'QGC-'+folder+'-'+path.stem,'path':str(path.relative_to(ROOT)),
                                   'sha256':sha(path),'expected':f['sha256'],'matches':sha(path)==f['sha256'],
                                   'producer':f.get('producer',f.get('origin')),'scope':f.get('action',f.get('observed_action'))})
reuse['additional_receipts']=[{'path':p,'sha256':sha(ROOT/p),'scope':s} for p,s in [
 ('delivery/COMPLETION-GEO14.md','Retained-model datum/terrain/quality and five SITL trials; no field certification'),
 ('delivery/COMPLETION-MAPPING51.md','Mock KML/corridor/camera/RTK/PPK readiness; no actual image delivery'),
 ('docs/RAGAS-REPLACEMENT-GAPS-20261013.md','Historical gap priority, not current application acceptance')]]
write('reuse.json',reuse)

# Matrix criteria are proposed engineering acceptance gates, not test results.
matrix=[]
def case(n,title,priority,claims_,desired,data,oracle,passed,failed,artifacts,stage,reuse_='None'):
    matrix.append({'id':f'RG54-{n:02d}','feature':title,'priority':priority,'publisher_claim_ids':claims_,
      'claim_scope':'PUBLISHER_CLAIM' if claims_ else 'AERIS_ADDITIONAL_REQUIREMENT',
      'required_behavior':desired,'test_data':data,'independent_oracle':oracle,'pass_criterion':passed,
      'fail_criterion':failed,'required_evidence':artifacts,'terminal_first':stage,'retained_evidence':reuse_,
      'ragas_runtime_result':'NOT_CHECKED','new_aeris_runtime_result':'NOT_CHECKED',
      'threshold_status':'Proposed engineering gate; not a measurement standard or product certification'})

case(0,'Định danh phiên bản và gói A/B','P0',[],
 'Ghim tag, commit, platform, versionName, internal versionCode/build, size, SHA256, signer và manifest; phân biệt release metadata với bytes chạy.',
 'v4.0.10-b111 và v4.0.14-b111; manifest Android hiện112/tên APK111; Linux111; README badge4.',
 'API+checksum chỉ đối chiếu tính nhất quán cùng publisher; sau này dùng apkanalyzer/aapt và apksigner trên APK đã hash, dpkg-deb trên DEB. Không coi hai kênh cùng publisher là kiểm độc lập.',
 'Mọi trường identity đã xác minh khớp; khác biệt được publisher giải thích có chứng cứ và benchmark dùng chính gói đã pin.',
 'Tên/manifest/internal build bất nhất chưa giải thích; binary hash/signer sai hoặc dùng build111 làm khóa duy nhất.',
 'release API raw, manifests, checksums, version/signature inspection, environment.json.',
 'FULL cho metadata; kiểm binary khi có đúng môi trường. Hiện FAIL_METADATA_IDENTITY_CONSISTENCY, internal APK NOT_CHECKED.',
 'research/ragas-baseline và herahub-software-20261012 snapshots')
case(1,'Lệnh camera giữ nguyên qua upload/readback','P0',['C01','C24'],
 'Giữ camera intent, command, thứ tự, frame, tham số và target từ bản kế hoạch đã duyệt đến mission nhận lại; không thay placeholder hoặc bỏ lệnh.',
 'Camera206 bật/tắt khoảng cách;2000/2001 bắt đầu/dừng ảnh;2500/2501 video; null/0/reserved; unsupported và target sai. Chỉ chạy các lệnh firmware/camera đã quảng bá hỗ trợ.',
 'QGC5.1.5 cùng fixture → raw MAVLink capture → MISSION_REQUEST_LIST/readback ArduPilot pin firmware; decoder độc lập với exporter. Đối chiếu danh sách hỗ trợ từng command.',
 'Command/order/target/frame/flags khớp chính xác; số thực chỉ sai trong lượng tử float32, tọa độ≤1 đơn vị INT; mọi canonicalization có whitelist theo command.',
 'Mất/thay lệnh, silent downgrade, target sai, readback khác mà UI vẫn báo sẵn sàng.',
 'original.plan, reviewed.plan, sent/received.tlog, decoded inventory, semantic-diff.json; không chỉ ACK.',
 'FULL cho parser, corpus, comparator; SITL cho transport thật; không cần SDK.', 'QGC03 hai derivative, camera0 và19-item readback; chưa bao video hoặc nhiều camera')
case(2,'Thực thi camera khác ACK và khác file ảnh','P0',['C01','C12'],
 'Tách planned trigger → mission accepted → execution/camera report → file hiện diện và hash. Chỉ hiển thị tầng đã có chứng cứ.',
 'ACK thành công nhưng không có capture; captured event trùng/late/sai session; phản hồi failure; camera simulator; sau này camera thật với thẻ nhớ.',
 'ArduPilot DataFlash CAM/time/mission progress + camera responder riêng + file inventory/hash độc lập. CMD inventory không phải execution timestamp.',
 'Mỗi chỉ báo có aircraft/camera/session/index/time; simulator ghi simulated; file count chỉ tăng khi file kiểm được. Mất capture được báo thiếu.',
 'ACK hoặc CAM mô phỏng được tính thành ảnh thật; ảnh trùng được tính hai lần; log inventory được gọi execution.',
 'wire, DataFlash, event correlation, media manifest, missing/duplicate report.',
 'FULL cho replay và SITL event; ảnh thật/calibration cần payload bench/field.', 'QGC03:30 CAM mô phỏng/2 chuyến, không ảnh vật lý')
case(3,'Camera nhiều payload và quyền điều khiển','P0',['C21'],
 'Camera theo sysid/compid/device id và session, không theo panel đang chọn; reboot/mất quyền thu hồi pending.',
 'Ba payload, đổi selection khi lệnh pending, ACK sai component, camera ID khác, reboot, timeout, duplicate; endpoint camera giả lập phải có nhãn.',
 'Ba responder độc lập, raw capture ở mỗi endpoint; đối chiếu command log theo flight session/boot và capability.',
 '0 lệnh tới endpoint sai; phản hồi foreign không hoàn tất transaction; authority mất thì dừng, không tự retry/resume.',
 'Gửi broadcast sai, nhận nhầm ACK, phát lại lệnh cũ sau boot hoặc UI chuyển camera đổi target pending.',
 'per-endpoint wire, routing-decision log, negative replay, authority timeline.',
 'FULL mock/replay; SITL router + responder giả lập; native/hardware tích hợp là gate riêng.', 'PROTOCOL22/TRANSPORT25/26 và APSTREAM40 chỉ dùng receipt đúng scope khi mở rộng')
case(4,'TriggerDistance0 và số ảnh chưa biết','P0',['C11','C12'],
 '0 có nghĩa được định nghĩa rõ: tắt distance trigger hoặc điều khiển bằng cơ chế khác; planned unknown không thành0; actual reported không thành verified files.',
 'Manual camera trigger0; time capture riêng; không footprint; count null; ảnh report7/file0; load lại.',
 'QGC semantic fixture + trạng thái raw camera + independent UI state assertions; JSON null khác numeric0.',
 'Unknown hiển thị—/chưa biết và giữ qua save/load; count7 chỉ ghi reported; không tự sinh distance trigger.',
 'Null biến0, báo nhiệm vụ0 ảnh nhưng vẫn chụp, hoặc báo đã nhận7 file khi chỉ có event.',
 'roundtrip JSON, UI screenshots, capture state evidence.', 'FULL mock/replay, UI automation; hardware count gate riêng.')
case(5,'Lưới khảo sát tương thích QGC','P0',['C02'],
 'Giữ angle, spacing phase, số transect và hướng bay; sửa lỗi quay90° bằng đối chiếu hình học.',
 'QGC survey-angle35 thực; góc0/35/90/179; rectangle, concave, rotated; entry corner0–3; side overlap và turnaround.',
 'QGC5.1.5 binary pin tái sinh ComplexItem; decoder chỉ đọc SimpleItems; oracle hình học độc lập (clipping/projection) và ảnh overlay.',
 'Line count/order chính xác; angle/spacing phase khớp; nearest matched endpoints≤0,10m sau cùng projection. Sai số này là đề xuất kỹ thuật, không độ chính xác thực địa.',
 'Quarter turn, shift nửa khoảng tuyến, đổi entry, thêm/mất tuyến hoặc chỉ nhìn ảnh rồi báo khớp.',
 'QGC input/output, regenerated lines, geometric diff, signed runtime pin.',
 'FULL fixture/diff; QGC GUI một lượt tạo oracle thực, sau đó replay headless.', 'app/fixtures/qgc/desktop/qgc-survey-angle35.plan; QGC03 flatten snapshot chưa chứng minh complex regeneration')
case(6,'Nhập xuất giữ ý đồ và thuộc tính','P0',['C05','C06'],
 'So sánh đồng thời editable ComplexItem và mission đã mở rộng; trường không hỗ trợ phải chặn hoặc bảo tồn opaque có cảnh báo, không lặng lẽ bỏ.',
 'Entry, alternate transects, split-concave, camera flags, fence/rally, DO_JUMP, unsupported version; ba chu kỳ AERIS↔QGC↔AERIS.',
 'QGC serializer thực + schema validator độc lập; canonical semantic graph, không so text JSON hoặc dùng duy nhất importer/exporter cùng thư viện.',
 'Không đổi hành vi/geometry/camera/frame qua3 vòng; key ordering vô nghĩa được bỏ; mọi khác biệt Home/ID/null có báo cáo và cần review riêng.',
 'Chỉ giữ SimpleItems rồi gọi là giữ khả năng sửa Survey; tự bỏ unsupported; normalized Home làm che thay đổi độ cao.',
 'three-cycle plans, editable/executable diffs, unknown-field report.', 'FULL semantic harness; cần QGC UI/runtime để xác nhận serialization.', 'QGC03 vẫn OPEN Home10→7; DO_JUMP không hỗ trợ')
case(7,'Home và nguồn mốc cao độ','P0',['C06'],
 'Tách plannedHomePosition khỏi HOME_POSITION quan sát; thay Home/session làm hết hiệu lực duyệt và yêu cầu quyết định lại ý đồ độ cao.',
 'QGC Home10→7 đã quan sát; simulator Home10,1; relative15m và AMSL25m; reboot; Home mới cách3m; dữ liệu stale.',
 'Raw QGC plans + HOME_POSITION thực + tính tay AMSL=HomeAMSL+relative; không dùng marker UI làm nguồn Home autopilot.',
 'Hiển thị đúng khác biệt và mỗi waypoint absolute/relative; không upload/cho phép thực thi khi Home chưa giải quyết; byte gốc còn tải được.',
 'Tự sửa Home để diff xanh; bỏ3m chênh cao; reuse consent sau reboot/stale.',
 'Home timeline, original/reviewed hashes, per-waypoint altitude table, refusal tests.',
 'FULL mock, read-only replay; SITL kiểm Home thật sau gate.', 'QGC03 Home/editor equality OPEN; GEO14 nguồn/Home guard trong mô hình giữ lại')
case(8,'Diện tích và đổi đơn vị','P0',['C03'],
 'Định nghĩa rõ diện tích mặt bằng, bề mặt địa hình và coverage union; không trộn m²/ha/km², không cộng trùng coverage.',
 'Rectangle local100×100m=10.000m²=1ha; triangle5.000m²; hai polygon rời; overlap; đảo winding; lat cao và antimeridian.',
 'Công thức shoelace cho fixture phẳng; GeographicLib geodesic WGS84 độc lập cho geographic fixture, pin phiên bản. Không coi diện tích ENU bằng geodesic ở mọi nơi.',
 'Fixture phẳng sai≤1e-6 tương đối; geodesic so oracle≤max(0,01m²,1e-6 tương đối) trước làm tròn; unit display theo rule đã ghi; không sai100×.',
 'Nhầmha/m², hiện diện tích footprint thay polygon mà không ghi, hoặc geometry không hợp lệ vẫn ra số.',
 'analytic vectors, geodesic oracle pin, precision/unit report.', 'FULL terminal; không cần drone hoặc binary RAGAS để dựng oracle.')
case(9,'Thời gian và tổng nhiều pattern','P1',['C03','C23'],
 'Tính travel, ascent/descent, hover/capture, turn và transit có mô hình rõ; tổng không phụ thuộc pattern đang chọn.',
 'L=1.000m,v=6m/s cho fixture không gia tốc=166,6667s; đổi cruise3/12; hover1/60s; hai survey; takeoff dời100m; khác hover/cruise.',
 'Oracle cộng từng leg và delay độc lập + QGC estimates cùng cấu hình; SITL thực chỉ kiểm sai lệch theo mô hình gia tốc/wind đã công bố.',
 'Fixture analytic≤0,01s, tổng đúng; mô hình/unknown hiển thị. Với SITL phải chốt sai số model trước đo, chưa đặt SLA khi chưa có dữ liệu.',
 'Dùng hoverSpeed ẩn thay cruise, selected-only total, bỏ transit/capture delay; lấy ETA làm thời gian bay bảo đảm.',
 'leg budget, selected-item invariance, measured timeline và residuals.', 'FULL toán/replay; SITL sau này cho mô hình thời gian.')
case(10,'Khoảng chụp và số ảnh','P0',['C04','C13'],
 'Overlap chỉ áp một lần, làm tròn theo transect và định nghĩa chụp ở entry/exit; cộng tất cả pattern, refly và turnaround theo flags.',
 'Footprint dọc40m, overlap80% → spacing8m; transect32m; hai transect, hai survey; length ngay dưới/trên bội8; footprint0; hover/refly90°.',
 'Oracle optics/interval độc lập + QGC pinned outputs. Expected count cho endpoint policy phải lấy từ fixture QGC đã capture, không tự đoán floor/ceil.',
 'Spacing analytic sai≤1e-6m; integer count khớp oracle cho từng transect và tổng; footprint bất khả dụng trả unknown/no trigger, không chia0.',
 'Overlap áp hai lần; ceil toàn mission khác ceil từng tuyến; UI total theo selection; số vô cực hoặc count giả khi thiếu camera.',
 'camera profile, per-transect ledger, QGC output/semantic compare.', 'FULL toán/corpus; QGC regeneration riêng; ảnh thật không được suy từ count.')
case(11,'Nhịp chụp và tính khả thi camera','P0',['C14'],
 'So khoảng trigger/vận tốc với chu kỳ camera đã biết; unknown chu kỳ phải hiện chưa xác nhận; không chứng nhận mapping khi chỉ có model.',
 'Spacing8m, v10m/s →0,8s; camera tối thiểu1s; v8m/s bằng ngưỡng; v6m/s hợp lệ; metadata cycle unknown; blur/exposure fixtures.',
 'Tính tay Δt=d/v và ledger camera model; sau này đo timestamp exposure thực với clock calibration.',
 '0,8s<1s bị cảnh báo/chặn theo policy mapping; biên bằng1s tính đúng; thiếu cycle không được báo đạt camera thực.',
 'Chỉ cảnh báo dựa trên số ảnh tổng, sai đơn vịms/s, hoặc profile tự khai được coi là đo thực.',
 'cadence calculation, UI state, profile provenance, physical timing when available.', 'FULL mock/replay; đo camera thực là gate bench.', 'MAPPING51 readiness là mock, actualFiles0')
case(12,'Tọa độ, thứ tự trục và đơn vị','P0',['C19'],
 'WGS84 lat/lon có hợp đồng rõ; GeoJSON/KML lon/lat và MAVLinkx=lat,y=lon scale1e7 đúng từng định dạng; bất kỳ CRS khác phải khai chuyển đổi.',
 '10,854°N/106,807°E; Tây/Nam; longitude179,999/−179,999; latitude giới hạn; mét/feet; localeVI dấu phẩy; NaN/null.',
 'Decoder MAVLink độc lập; known control coordinates và geodesic distance; KML parser oracle riêng; invalid input rejected trước serialization.',
 'INT sai≤1 đơn vị1e-7° mỗi trục do encoding; đổi đơn vị rồi đổi lại sai≤1e-6m trên fixture; lon/lat không tráo; không coi tolerance encoding là GPS accuracy.',
 'Tráo trục, wrapdate line sai, nhân/chia1e7 sai, foot thànhm, CRS unknown tự nhận WGS84.',
 'cross-format vectors, wire coordinate fields, unit/locale report.', 'FULL terminal; numeric UI thêm browser test.', 'MAPPING51 KML subset; không fullKML/CRS')
case(13,'Cao độ từng waypoint và MAV_FRAME','P0',['C06'],
 'Giữ relative/absolute/terrain intent per NAV item; phân biệt UI terrain-to-AMSL bake với autopilot native terrain frame.',
 'HomeAMSL100m; relative50→AMSL150; DEM120+AGL50→AMSL170; waypoint absolute175; export/import mixed frames; đổi Home.',
 'Bảng tính tay + MAVLink common.xml pinned cho frame0/3/10 và biến thể INT5/6/11 theo message thực; AP readback + measured mission item.',
 'Mỗi độ cao chỉ đổi theo contract; frame/id chính xác; sai số serialization z≤max(1e-4m,2float32ULP); relative phụ thuộc observed Home, absolute không đổi.',
 'AGL bị gửi như relative/AMSL mà không convert; toàn mission ép chung frame; frame INT/nonINT bị đổi không có rule.',
 'altitude-intent ledger, mission readback, source/DEM/Home hashes.', 'FULL mock/decoder; SITL hỗn hợp theo firmware capability.', 'QGC03 hai lựa chọn explicit; GEO14 mô hình datum có scope')
case(14,'Datum DEM, geoid và chất lượng nguồn','P0',['C07'],
 'Khai vertical datum/CRS, version/resolution, geoid và no-data; h ellipsoid khác H AMSL; không suy launch datum từ nhãn AMSL.',
 'N=+30m,h150→H120m khi N=h−H cùng điểm; DEM H120+AGL50→170; N âm; mixedEGM96/EGM2008; datum unknown.',
 'Geoid grid nguồn chính thức có SHA + evaluator độc lập + control points cùng datum; dùng fixture analytic trước; không import kết quả chính AERIS làm oracle duy nhất.',
 'Fixture analytic≤1e-6m; chuyển đổi thực khớp oracle trong sai số công bố của grid; thiếu nguồn/datum chặn export terrain-dependent và trình bày unknown.',
 'Ngầm đồng nhất ellipsoid/AMSL, dùng geoid không đúng vị trí/version, hoặc độ phân giải DEM được gọi độ chính xác an toàn.',
 'DEM/geoid manifests, references, control residuals, refusal report.', 'FULL contract/replay; field launch tie và checkpoint cần khảo sát thực.', 'GEO14 tách WGS84/EGM2008; không field datum acceptance')
case(15,'DEM thiếu, lỗi và thay nguồn','P0',['C07','C10'],
 'Terrain-dependent export bị chặn khi cần dữ liệu chưa xác minh; cache sai hash/version không cấp phép; clear pending khi network/DEM đổi.',
 'HTTP404/timeout, tilehole/nodata, stale cache, altered tile byte, datums lệch, offline cached đủ/thiếu; sửa waypoint khi fetch đang chạy.',
 'Local deterministic tile server + expected analytic height; request timeline/hash independent; kiểm không phát sinh mission write khi gate fail.',
 'Mọi negative giữ nguyên ý đồ gốc, báo ô/nguồn thiếu, không fallback0/Home. Cache đầy đủ đúng pin có thể dùng offline với provenance.',
 'Xuất altitude0/flat thay terrain; response cũ áp vào waypoint mới; cache chưa xác minh vẫn READY.',
 'fault timeline, tilehash ledger, export refusal và zero-write trace.', 'FULL terminal/mock/browser; không cần SDK.')
case(16,'Độ hở địa hình toàn đoạn bay','P0',['C15'],
 'Chart dưới drone và kiểm nguy cơ dọc đường dùng cùng nguồn/clock nhưng scope khác; test điểm giữa segment và stale aircraft position.',
 'DEM leg120→180→120m, plannedAMSL150m → clearance−30m ở ridge; endpoints đều+30; no-data cell; stale telemetry; landing/takeoff phases.',
 'Analytic ridge và cell-bound oracle độc lập, không sample riêng endpoints; raw telemetry interpolated với timestamp.',
 'Phát hiện ridge giữa tuyến, no-data là unknown; clearance ở drone đúng theo datum/time; mesh đẹp không được thay route safety evidence.',
 'Chart lấy ground ở Home, bỏ ridge, khẳng định obstacle-safe từ DEM hoặc ground-plane viewer.',
 'path/cell intersections, expected clearance, chart screenshot, freshness report.', 'FULL numeric/replay/UI; obstacle/physical trajectory gate riêng.', 'GEO14 continuous retained-model bounds; không terrain field certification')
case(17,'Sửa nhiệm vụ trong terrain3D','P1',['C09'],
 'Pick/drag ở góc nghiêng đổi đúng lat/lon/height intent; bản đồ2D, editor3D và compiled mission dùng cùng model; undo atomic.',
 'Flat/ridge analytic tiles; camera tilt0/45/80°; dragwaypoint, altitude handle, survey corner, structure; ray miss, seam, nhanh switch2D↔3D.',
 'Ray-surface intersections analytic + serialized mission diff + 2D geodesic overlays. Screenshot chỉ kiểm hình, không chứng minh mission.',
 'Fixture hit error≤0,10m horizontal/vertical so analytic retained model; đúng handle đổi đúng trục; save/load không drift; miss không tự đặt điểm.',
 'Point visually ở một chỗ nhưng command khác; drag height đổi datum; ray miss tạo0,0; undo sót camera command.',
 'input/replay log, model diff, before/after image, compiled mission.', 'PARTIAL terminal: toán/replay tự động; interaction thật trên Android ARM64 cần target phù hợp.')
case(18,'3D platform và hiệu suất UI','P1',['C08'],
 'Capability UI rõ theo platform; mấtGPU/context phải giữ mission; đo frame time/input latency và memory trên đúng thiết bị, tách GCS terrain khỏi physics simulator.',
 'AndroidARM64 target, Linuxx64; corpus1.000points/10patterns là stress fixture đề xuất; tile cache, video mock, contextlost; màn hình chiếu1080p.',
 'GPU timer/perf trace và event timestamp end-to-end trên máy pin; cùng cảnh/QGC workload nếu hỗ trợ. Không lấy FPS laptop làm HeraHub.',
 'Đúng platform theo công bố. Engineering target demo1080p p95frame≤33,3ms/input-to-render≤100ms; HeraHub budget chưa chốt cho tới có target. Không rơi task khi contextlost.',
 'Suy cóDEB=>có3D, browser screenshot=>AndroidPASS; FPS trung bình che p99stall hoặc mission data mất.',
 'capability matrix, device/build/GPU, frametime histogram, latency trace.', 'PARTIAL terminal benchmarking; cần Android/GPU target, không cần SDK để dựng mock.')
case(19,'Cache, restart và nhiệm vụ không trôi','P1',['C10','C05'],
 'Mission/model/DEM pin và pending edit khôi phục đúng sau restart; view camera được giữ riêng khỏi flight altitude.',
 'Switch2D3D, reload, crash trước/sau commit, offline, cachequota, partial tile, plan export/reimport.',
 'Journal replay + pre/post semantic hashes; independent filesystem manifest; browser fault injection.',
 'Committed plan khớp; pending được hiển thị rõ; không tự chọn source/altitude mới; cache hỏng báo lỗi và không chấp nhận nhiệm vụ terrain-dependent.',
 'Mất edit không báo; camera view altitude ghi vào flight altitude; restart đổi grid/entry/camera silently.',
 'journal, semantic before/after, crash receipts, cache inventory.', 'FULL mock/browser; Android lifecycle thật là gate riêng.', 'JOURNAL08 và HERA workspace receipts chỉ scope từng module')
case(20,'Resume không bỏ sót tuyến','P0',['C17'],
 'Tiếp tục có duyệt từ tiến độ đã kiểm, giữ camera start/stop và state; policy có thể bay lại đoạn nhưng không skip coverage.',
 'Mất link giữa transect; stop sau lastreachedk; reachk+1 trễ; reboot/newmission; camera stop trước recovery; landing.',
 'Raw MISSION_CURRENT/ITEM_REACHED timeline + AP mission readback + coverage/trigger interval oracle; không dùng index UI một mình.',
 'Không thiếu đoạn theo policy coverage; đúng session/plan/mission seq; reboot hoặc nguồn không đủ phải từ chối resume tự động; recording guard khép rõ.',
 'Resume nextpoint bỏ dải, bay tiếp nhầm nhiệm vụ, cameraoff vẫn báo mapping đủ.',
 'progress/session timeline, reviewed recovery plan, coverage gaps, camera events.', 'FULL replay; SITL cho execution; ảnh/coverage thật cần field.')
case(21,'Takeoff và thay điểm khởi hành','P0',['C18','C23'],
 'Hai policy takeoff có đường bay/độ cao minh bạch; di chuyển takeoff làm invalid review, cập nhật transit/time/terrain/fence.',
 'FirstpointAMSL150m, safealt tương đối40m, Home100m; ridge giữa firstpoint và Home; takeoff dời100m; coordinate nhập tay.',
 'Independent command/path decoder và analytic expected phases; SITL telemetry so đường bay đã duyệt.',
 'Mission command và UI path cùng policy, update summaries ngay; terrain/fence nguy hiểm được chặn; không suy SafeTakeoff là obstacleavoidance.',
 'Chỉ thay marker không tính lại, mixeddatum, đường preview khác AP thực thi hoặc default đổi silent.',
 'policy/phase diagram, mission readback, recomputation timestamps, negative terrain case.', 'FULL contract/mock; SITL sau gate.')
case(22,'GSD/footprint theo camera của nhiệm vụ','P0',['C16','C12'],
 'GSD và footprint lấy đúng pattern/camera/height/range, không thay theo selection; predicted khác measured; map footprint khác ảnh đã kiểm.',
 'Hai camera sensor/focal/pixel khác, hai độ cao; selection đổi trước/sau upload; tilt; unknownlens; mission clear nhưng footprinthistory còn.',
 'Pinhole flat-nadir analytic GSD=H*sensorWidth/(focalLength*imageWidth), ray-ground for tilt; calibration thực khi có.',
 'Flat analytic relative error≤1e-6; tổng hợp mixed GSD hiển thị range/perpattern, không số của camera đang chọn; ảnh reported không gọi coverage verified.',
 'GSD selection phụ thuộc, unitmm/m sai, footprint=measuredcoverage, nilprofile được đặt camera mặc định.',
 'per-pattern optics ledger, selection invariance, captured-vs-predicted state.', 'FULL math/replay; true optical/GSD validation cần camera/GCP.', 'MAPPING51 optics mock; GEO14 source-bound quality không field PASS')
case(23,'Fence quanh Home, reboot và trạng thái mới','P0',['C20','C22'],
 'Fence dùng đúng observedHome/altitudes và có mission_type riêng; reboot làm mới boot/session/capabilities và thu hồi duyệt cũ.',
 'Circle radius100m/Home shift3m; FENCE/rally vsmission namespace; reboot ACK nhưng link không về; returned firmware khác; stale cached status.',
 'AP fence readback+status thực, raw heartbeat/boot-time và firmware discovery; mock theo firmware4.7.1 profile. Chỉ thực hiện control trong SITL riêng.',
 'Fence center/radius/units đúng; mismatch chặn; reboot chỉ thành công sau rediscovery đúng identity mới; không rearm/auto/resume từ snapshot cũ.',
 'Ghi nhầm mission namespace, ACKreboot=success, nhầm boot và vẫn dùng fresh state trước reboot.',
 'fence readback, boot/discovery timeline, rejected stale transactions.', 'FULL replay; SITL dedicated sau gate.', 'APSTREAM40/PREFLIGHT43 receipts theo đúng firmware; không proof RAGAS')
case(24,'Độ chính xác sản phẩm mapping thực','P0',[],
 'Nghiệm thu ảnh và dữ liệu theo nhiệm vụ, datum và checkpoint độc lập; camera gimbal/fixed chỉ một phần cấu hình thu nhận.',
 'Camera/lens calibration, shutter/readout, RTK/PPK raw/base, exposuretime, gimbal/nadir stability, overlap thực, independentGCP/checkpoints, client corridorKML.',
 'Photogrammetry pipeline độc lập với GCS; check RMSE trên điểm không dùng căn chỉnh, blur/overlap/coverage/file hashes; khách hàng chốt tiêu chí.',
 'Có ảnh thật/provenance, datum và checkpoint hợp lệ, đạt ngưỡng khách hàng đã chốt trước chuyến; chưa có dữ liệu/ngưỡng=>NOT_CHECKED.',
 'Lấy diện tích đúng/count đủ/GSD dự kiến hoặc fixed camera làm bằng chứng bản đồ đạt; dùng GCP training làm checkpoint độc lập.',
 'media/GNSS/time/calibration manifests, processing config, independent accuracy report.', 'PARTIAL terminal processing; thu nhận/đo đạc/hardware bắt buộc.', 'Demo An An + MAPPING51 readiness chỉ giúp chốt cấu hình và corpus')

claim_map={c['id']:c for c in claims}
for item in matrix:
    labels=[claim_map[cid]['entity'].split(' / ',1)[1] for cid in item['publisher_claim_ids']]
    item['published_note_presence']={}
    for tag in ['v4.0.14-b111','v4.0.10-b111','v4.0.8-b110','v4.0.5-b109','v4.0.4-b108']:
        labels_found=sorted(set(labels)&bullets(versions[tag]['body']).keys())
        item['published_note_presence'][tag]={'matched_labels':labels_found,
            'status':'ADDITIONAL_REQUIREMENT' if not labels else 'MENTIONED' if len(labels_found)==len(labels)
                     else 'PARTIAL_MENTION' if labels_found else 'NOT_MENTIONED_IN_MATCHED_BULLETS',
            'not_mentioned_does_not_mean_unsupported':True}
write('release-comparison.json',{'method':'Exact published bullet labels, manually scoped to each case; not an implementation diff',
    'cases':[{'id':x['id'],'feature':x['feature'],'presence':x['published_note_presence']} for x in matrix]})

write('verification-matrix.json',{'schema':1,'created_at':NOW,'scope':'Proposed comparative acceptance; all RAGAS runtime cases NOT_CHECKED',
 'count':len(matrix),'global_rules':['Không có PASS tổng nếu P0 FAIL hoặc NOT_CHECKED.',
 'Giữ bản gốc, pin binary/firmware/camera/DEM/QGC và mọi transform.',
 'Unknown không phải0; unsupported không được âm thầm bỏ.',
 'Một agent có thể làm builder/verify nhưng không gọi là đánh giá độc lập.',
 'QGC là oracle tương thích; hình học/độ cao dùng oracle độc lập bổ sung, vì hai app có thể cùng sai.',
 'Ngưỡng numeric/performance là đề xuất engineering, không phải độ chính xác thực địa.'], 'cases':matrix})

fixtures={'schema':1,'kind':'Fixture recipes and retained corpus, not newly executed RAGAS tests',
 'retained':reuse['fixtures'],
 'synthetic_recipes':[
 {'id':'S-AREA','status':'RECIPE_NOT_EXECUTED','frame':'local planar meters','vertices':[[0,0],[100,0],[100,100],[0,100]],'expected':{'area_m2':10000,'area_ha':1},'not_geographic_fixture':True},
 {'id':'S-TIME','status':'RECIPE_NOT_EXECUTED','distance_m':1000,'cruise_mps':6,'acceleration_model':'constant-speed synthetic','expected_seconds':1000/6},
 {'id':'S-TRIGGER','status':'RECIPE_NOT_EXECUTED','footprint_along_m':40,'front_overlap':0.8,'transect_lengths_m':[32,32],
  'expected_spacing_m':8,'expected_count':None,'count_basis':'Populate from pinned QGC output after explicit entry/exit policy; do not guess count.'},
 {'id':'S-CADENCE','status':'RECIPE_NOT_EXECUTED','spacing_m':8,'velocity_mps':10,'camera_min_period_s':1,'expected_period_s':0.8,'expected_feasible':False},
 {'id':'S-ALT','status':'RECIPE_NOT_EXECUTED','home_amsl_m':100,'relative_m':50,'terrain_amsl_m':120,'agl_m':50,
  'ellipsoid_m':150,'geoid_N_m':30,'N_definition':'ellipsoid minus orthometric height',
  'expected':{'relative_as_amsl_m':150,'terrain_as_amsl_m':170,'ellipsoid_as_amsl_m':120}},
 {'id':'S-RIDGE','status':'RECIPE_NOT_EXECUTED','terrain_amsl_m':[120,180,120],'planned_amsl_m':150,'expected_clearance_m':[30,-30,30]},
 {'id':'S-COORD','status':'RECIPE_NOT_EXECUTED','lat_deg':10.854,'lon_deg':106.807,'expected_mavlink_int_xy':[108540000,1068070000]},
 {'id':'S-FAILURES','status':'RECIPE_NOT_EXECUTED','cases':['no-data DEM','HTTP timeout','wrong-camera ACK','duplicate capture','boot/session change','unknown datum','partial cache','mission mutation after review']},
 ],'new_runtime_results':'NOT_CHECKED'}
write('fixtures.json',fixtures)

notes='''# RAGAS 4.0.14 và đường cơ sở kiểm chứng AERIS

15/10/2026. Bản cập nhật nghiên cứu độc lập trong research/ragas54; không sửa đường cơ sở đóng băng. Kết luận: dùng release/binary identity làm mốc, đưa độ đúng mission vào gate trước mở rộng đồ họa. Chưa có phép chạy RAGAS trong đợt này; kết quả cũ của AERIS không chuyển thành bằng chứng RAGAS.

## Những điểm đã đối chiếu

- Release4.0.14 công bố09/10/2026 10:26:59UTC, metadata cập nhật13/10 02:36:25UTC. Android manifest mới tự khai build112; tag/tên APK vẫn111. Internal APK build và signer chưa kiểm. Ghi FAIL_METADATA_IDENTITY_CONSISTENCY cho release identity; đây không phải kết luận binary lỗi khi bay.
- So snapshot12/10: ghi chú release chỉ khác xuống dòng LF/CRLF; manifest đổi buildNumber111→112; các trường còn lại không đổi. API assetID/digest/size APK/DEB và checksum vẫn khớp snapshot trước. Chỉ manifest Android có ID/hash mới. Không suy tính liên tục của bytes hoặc khẳng định đã hash binary chưa tải.
- 4.0.10 đã công bố3D, sửa lưới QGC, tổng khảo sát, khoảng chụp và giữ thiết lập lưới. 4.0.14 thêm các mục được nêu trong ghi chú như camera-upload, cao độ riêng và terrain-export. Đây là khác biệt nội dung công bố, không chứng minh lần đầu code có tính năng.
- 4.0.8 thiên về UpdateCenter/map/payload responsiveness;4.0.5 và4.0.4 có ghi chú trùng nội dung về đơn vị/editor/payload. Không có benchmark định lượng được coi là đã kiểm. test-linux-u20 là bản test riêng, không lấy làm baseline thương mại.
- README vẫn badge4.0.0build4;3D được công bố cho AndroidARM64. CóLinuxDEB không chứng minh3D trênLinux. Main/tag commit của repo phát hành không phải commit source implementation hay chữ ký của APK.

## Bằng chứng cũ dùng lại

QGC03 lưu hai chuyến SITL,30 CAM mô phỏng; QGC5.1.5 open/save giữ camera/navigation cho hai derivative trong scope. Home10→7 còn OPEN; ComplexItem đã flatten không chứng minh editor regeneration; CMD inventory không phải thời điểm thực thi. Receipt và fixture được hash lại ở reuse.json. GEO14 kiểm nguồn/Home/datum và mô hình terrain giữ lại, không có field certification. MAPPING51 mới mock KML/corridor/thu nhận, actualFiles0. Các báo cáo này không chứng minh parity hay thắng RAGAS/DJI.

## Hợp đồng nghiệm thu

verification-matrix.json chứa25 mục, mỗi mục có hành vi, fixture, oracle độc lập, PASS/FAIL, artifact và cách thực hiện terminal-first. NOT_CHECKED vẫn là chưa kiểm, không phải FAIL ứng dụng. FAIL chỉ đặt khi quan sát trái tiêu chí; đây là đề xuất ngưỡng engineering, không phải chuẩn đo vẽ.

Không so riêng file JSON hoặc screenshot. Pipeline đối chiếu phải đi qua ý đồ editable → compiled mission → wire → AP readback → execution → media; mỗi tầng có đối tượng và bằng chứng riêng. Chuẩn hóa chỉ dùng rule theo command/schema đã duyệt, không che thay đổi Home/altitude/target. QGC là oracle tương thích; cần oracle toán/datum khác để phát hiện lỗi chung.

## Gói việc terminal-first cho Claude Code hoặc Codex

1. **B0 — pin và identity (P0):** giải quyết manifest112/tên111 với chủ phát hành; kiểm actual APK version/signature khi có binary. Đầu ra environment.json/asset-manifest.json; giữ tag, fullcommit, artifactSHA, OS/ABI, firmware và QGC pin. Không tự sửa gói hay manifest để qua gate.
2. **B1 — corpus và semantic diff (P0):** dùng lại fixture QGC03 có provenance; thêm góc/concave/multi-survey, camera206/2000/2001/2500/2501, mixedheight, unsupported/fence/rally. Tách editable graph và executable sequence; phát hiện placeholder và Home mismatch. Đầu ra original/expected/observed/diff với fullSHA. Không dùng exporter và importer cùng lõi làm oracle duy nhất.
3. **B2 — oracle toán/địa lý (P0):** shoelace, geodesic, per-leg time, optics/cadence, rounding per-transect, frame/datum/geoid và ridge/no-data; pin thư viện/schema. Đầu ra vectors.json và independently-derived expected. Có thể làm trước khi có HeraHub, không cần APK hay SITL mới.
4. **B3 — QGC/RAGAS A/B + ArduPilot SITL (P0):** chỉ sau pinidentity; cùng fixture/camera/firmware/Home/DEM. Tách cổng capture và decoder; gửi/upload/readback trong SITL cô lập; test camera mutation, loss/reboot/resume. RAGAS3D cần AndroidARM64 target phù hợp; Mac/Linux không thay target. Camera responder giả lập không thành payload thực. Đầu ra raw.tlog/DataFlash, missioninventory, execution/capture correlation và report theo từng binary.
5. **B4 — terrain UI/offline (P1):** ray/drag/undo/2D3D/restart/cache và frame-time/input trace. Kiểm bản mission sau thao tác, không chỉ screenshot. Chỉ kiểm engine trên máy chạy; target HeraHub còn chờ thiết bị. Không nhập mock vào Fly hiện hành.
6. **B5 — mapping/payload thực (P0 trước thương mại):** bench camera timing/settings/calibration, ảnh và GNSS/base, thời gian/GCP/checkpoint; field corpus và tiêu chí khách hàng. Terminal hỗ trợ xử lý/đối chiếu, không thay phép đo thực.

Dependency: B0 và B1/B2 chuẩn bị song song về mặt công việc; B3 phụ thuộc identity rõ và B1/B2; B4 cần datum/semantic contract; B5 trước khi kết luận thay RAGAS cho khảo sát thương mại. Không dời SIMTRAIN53 sang production vì bản trình chiếu bay đẹp: mô phỏng huấn luyện và an toàn/độ đúng mission là hai phạm vi nghiệm thu riêng.

## Điều chỉnh ưu tiên sản phẩm

Trước mắt: P0 camera end-to-end, mixedheight/Home/DEM, QGC regeneration/roundtrip và quota/restart integrity. Tiếp theo:3D editor và performance trên target; không chỉ nâng chất lượng rendering. UI cần hiện datum/nguồn DEM/tuổi dữ liệu, mốcHome, trạng thái camera planned/reported/files và khác biệt nhập xuất; không cho status xanh che dữ liệu thiếu. Sau đó mở camera profile thực và nghiệm thu mapping với checkpoint. Chưa thể tuyên bố AERIS thay thế toàn bộ RAGAS hoặc vượt DJI từ các test host/mock hiện có.

Nguồn chính: https://github.com/Real-Time-Robotics/ragas-release/releases/tag/v4.0.14-b111 ; https://github.com/Real-Time-Robotics/ragas-release/releases/tag/v4.0.10-b111 ; https://github.com/Real-Time-Robotics/ragas-release/releases/tag/v4.0.8-b110 ; https://github.com/Real-Time-Robotics/ragas-release/releases/tag/v4.0.5-b109 ; README pin theo main-head.json. URL, thời điểm, SHA và nguồn gốc chung nằm trong sources.json. API/HTML/manifest cùng publisher không được coi là ba kiểm chứng độc lập.
'''
notes=notes.replace('## Hợp đồng nghiệm thu','''## So sánh phiên bản

| Mốc | Nội dung được công bố | Cách dùng làm baseline |
|---|---|---|
|4.0.4-b107/b108 và4.0.5-b109|Ghi chú cùng nội dung editor/đơn vị/payload; takeoff đổi đơn vị cao độ|Giữ fixture đơn vị/formatting; ghi chú trùng không chứng minh binary giống nhau|
|4.0.8-b110|UpdateCenter, map/trajectory và phản hồi payload|Các cải thiện hiệu năng là claim định tính; chưa có số đo RAGAS|
|4.0.10-b111|3D AndroidARM64 và nhiều sửa lỗi lưới/tổng khảo sát/roundtrip|Là mốc trước cần benchmark; không tính các mục này là mới riêng4.0.14|
|4.0.14-b111|Giữ15 bullet giống4.0.10, thêm37 bullet trong ghi chú; camera-upload/cao độ/terrain-export nằm trong phần thêm|Khác biệt nội dung công bố; không xác định lần đầu hỗ trợ implementation|
|Metadata13/10 của4.0.14|Android manifest tự khai112; tag/tênAPK111, Linux manifest111; ghi chú chỉ khác xuống dòng so capture12/10|Identity gate FAIL cho tới giải thích/kiểm internalversion; không kết luận chức năng bay FAIL|

release-comparison.json nối từng mục nghiệm thu với nội dung ghi chú của từng bản. NOT_MENTIONED không có nghĩa bản cũ không hỗ trợ.

## Hợp đồng nghiệm thu''')
notes=notes.replace('RAGAS4','RAGAS 4').replace('QGC5','QGC 5').replace('AndroidARM64','Android ARM64').replace('build112','build 112').replace('build111','build 111')
(HERE/'assessment.md').write_text(notes)

e=html.escape
rows=''.join('<tr><td><b>'+e(c['id'])+' · '+e(c['priority'])+'</b><h3>'+e(c['feature'])+'</h3><small>'+e(c['claim_scope'])+'<br>RAGAS: NOT_CHECKED</small></td><td>'+''.join('<p><b>'+label+'</b> '+e(c[key])+'</p>' for label,key in [('Cần đạt','required_behavior'),('Dữ liệu thử','test_data'),('Đối chiếu độc lập','independent_oracle'),('PASS','pass_criterion'),('FAIL','fail_criterion'),('Bằng chứng','required_evidence'),('Terminal-first','terminal_first'),('Dùng lại','retained_evidence')])+'</td></tr>' for c in matrix)
versionrows=''.join('<tr><td>'+e(v['tag_name'])+'</td><td>'+e(v['published_at'])+'</td><td>'+str(len(v['assets']))+'</td></tr>' for v in releases)
page='''<!doctype html><html lang="vi"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>RAGAS 4.0.14 — đường cơ sở kiểm chứng AERIS</title><style>
*{box-sizing:border-box}body{margin:0;background:#f4f4f1;color:#161719;font:16px/1.65 system-ui,sans-serif}main{max-width:1200px;margin:auto;padding:48px 28px}header{border-top:6px solid #e0b72e;border-bottom:1px solid #aaa;padding:20px 0 28px}h1{font-size:36px;line-height:1.2;letter-spacing:-1px;max-width:900px}h2{font-size:25px;margin-top:44px}h3{font-size:18px;line-height:1.4}a{color:#343e58}small{font-size:12px;color:#595d64}table{width:100%;border-collapse:collapse;background:white}td,th{text-align:left;vertical-align:top;padding:20px;border-bottom:1px solid #d2d3d2}th{background:#202225;color:#fff}td:first-child{width:24%}td p{margin:0 0 12px}.notice{padding:18px 22px;background:#fff4cc;border-left:4px solid #c49300;margin:24px 0}.links{display:flex;gap:22px;flex-wrap:wrap}details{background:white;border:1px solid #ddd;padding:18px;margin-top:20px}summary{cursor:pointer;font-weight:600}@media(max-width:700px){main{padding:24px 16px}h1{font-size:28px}td,th{padding:12px}td:first-child{width:30%}body{font-size:14px}}@media print{body{background:#fff}main{padding:0}tr{break-inside:avoid}a{color:inherit}.notice{border:1px solid #999}}
</style><main><header><small>RtR · AERIS · NGHIÊN CỨU NGÀY15/10/2026 · KHÔNG PHẢI NGHIỆM THU SẢN PHẨM</small><h1>RAGAS4.0.14 và ma trận kiểm chứng nhiệm vụ bay</h1><p>Ưu tiên độ đúng của ý đồ, dữ liệu và thực thi trước khi kết luận tương đương chức năng.25 mục dưới đây phân biệt công bố, bằng chứng cũ và phép kiểm cần chạy.</p></header>
<div class="notice"><b>Bất nhất metadata:</b> manifest Android hiện ghi build112; tag/tên APK vẫn111. Internal APK version và signer chưa kiểm. So snapshot12/10, ghi chú chỉ khác LF/CRLF; API identity/digest/size APK và DEB khớp bản chụp trước. Manifest Android bị thay riêng. Không suy đã kiểm binary hoặc có thay code.</div>
<p>3D và nhiều sửa lỗi khảo sát đã được công bố từ4.0.10.3D được giới hạn AndroidARM64 theo ghi chú; góiLinux không chứng minh cùng khả năng3D. README badge4.0.0build4 không dùng làm mốc phiên bản.</p>
<nav class="links"><a href="assessment.md">Phân tích và thứ tự triển khai</a><a href="verification-matrix.json">Ma trận JSON</a><a href="baseline.json">Phiên bản, asset và delta</a><a href="reuse.json">Bằng chứng cũ dùng lại</a><a href="fixtures.json">Corpus và fixture recipes</a><a href="sources.json">Nguồn và SHA</a></nav>
<h2>Bằng chứng hiện có</h2><p>QGC03: hai chuyến SITL,30 CAM mô phỏng; open/save QGC5.1.5 giữ camera/navigation cho hai derivative. Home10→7 vẫn OPEN; complex regeneration chưa được chứng minh. Đây là bằng chứng AERIS/QGC trong scope cũ, không phải RAGAS. GEO14 dùng mô hình terrain có pin; MAPPING51 là mock thu nhận. Chưa có ảnh mapping thực được nghiệm thu từ các kết quả này.</p>
<h2>Ma trận nghiệm thu đề xuất</h2><p>Mọi kết quả runtime RAGAS: <b>NOT_CHECKED</b>. Tiêu chí numeric là gate engineering đề xuất; độ chính xác thực địa phải có dữ liệu và yêu cầu khách hàng. P0 chưa kiểm không được đổi thành PASS tổng.</p><table><thead><tr><th>Chức năng và phạm vi</th><th>Hành vi, dữ liệu, oracle và PASS/FAIL</th></tr></thead><tbody>'''+rows+'''</tbody></table>
<h2>Thứ tự thực hiện</h2><p>B0 giải quyết identity; B1 corpus/semantic diff và B2 oracle toán/địa lý; B3 A/B cùng QGC/ArduPilotSITL; B4 terrainUI/performance; B5 payload và mapping thực trước thương mại. ClaudeCode/Codex có thể làm B0–B2 và phần replay B3 ngay bằng terminal, không dùng mã nguồn RAGAS.</p><details><summary>Lịch sử13 release được trả về</summary><table><tr><th>Tag</th><th>Published UTC</th><th>Asset do người phát hành đính kèm</th></tr>'''+versionrows+'''</table><p>GitHub còn hiển thị hai source archives tự sinh; chúng không nằm trong API release.assets và không phải hai binary bổ sung. Không coi chúng là mã nguồn ứng dụng RAGAS.</p></details>
<h2>Nguồn chính</h2><p><a href="https://github.com/Real-Time-Robotics/ragas-release/releases/tag/v4.0.14-b111">RAGAS4.0.14</a> · <a href="https://github.com/Real-Time-Robotics/ragas-release/releases/tag/v4.0.10-b111">4.0.10</a> · <a href="https://github.com/Real-Time-Robotics/ragas-release/releases/tag/v4.0.8-b110">4.0.8</a> · <a href="https://docs.qgroundcontrol.com/master/en/qgc-dev-guide/file_formats/plan.html">QGCPlan</a> · <a href="https://mavlink.io/en/services/camera.html">MAVLinkCamera</a></p><small>Publisher claim ≠ runtime proof. Một agent biên soạn và tự kiểm; oracle đề xuất có thể độc lập với implementation, không có đánh giá viên độc lập trong đợt nghiên cứu này. Không đổi source/candidate/SOT/trust hoặc ENDURE.</small></main></html>'''
page=page.replace('RAGAS4','RAGAS 4').replace('QGC5','QGC 5').replace('AndroidARM64','Android ARM64').replace('build112','build 112').replace('build111','build 111')
(HERE/'index.html').write_text(page)
print(json.dumps({'claims':len(claims),'matrix_cases':len(matrix),'retained_fixtures':len(reuse['fixtures']),
                  'receipt_hash_failures':sum(not x['matches'] for x in reuse['receipt_checks']),
                  'fixture_hash_failures':sum(not x['matches'] for x in reuse['fixtures']),
                  'identity_metadata':'FAIL','ragas_runtime':'NOT_CHECKED'}))
