from pathlib import Path
import json,hashlib
D=Path(__file__).resolve().parent
sources=[x for n in ['sources.json','sources2.json','sources3.json']for x in json.loads((D/n).read_text())]
by={x['id']:x for x in sources if x.get('status')==200}
specs=[
('Mapping on stabilized gimbal','dji-p1','3-axis stabilized gimbal','P1 photogrammetry dùng gimbal3trục; camera gắn cứng không phải yêu cầu chung.'),
('Focal length policy','agisoft-capture','focal length should be set','Agisoft ưu tiên lens fixed; zoomlens cần giữ tiêu cự và nhóm calibration phù hợp.'),
('Focus distinct from focal length','dji-faq','Initial waypoint auto focus','P1 hỗ trợ autofocus waypoint đầu hoặc calibrated infinity trongRoute; fixed lens không cấm lấy nét.'),
('Variable angle acquisition','dji-faq','-45° to -90°','P1 SmartOblique dùng khoảng tilt riêng; mapping3D không luôn khóa nadir.'),
('Exposure synchronization','dji-faq','Time synchronization for the camera','P1 đồng bộ camera/gimbal/flightcontrol/RTK và bù vị trí/orientation.'),
('Overlap general planning','pix4d-plan','75% frontal overlap','Pix4D khuyến nghị chung75%dọc/60%ngang; không phải chuẩn nghiệm thu mọi địa hình.'),
('Image capture quality','agisoft-capture','Shutter speed','Phơi sáng cần chống nhòe; ảnh gốc và calibration quan trọng.'),
('Rolling readout','pix4d-rolling','line-by-line','Rollingreadout có thể gây biến dạng khi chuyển động; khác với blur do phơi sáng.'),
('Trigger versus exposure feedback','ap-shutter-canonical','ArduPilot logs TRIG messages','ArduPilot phân biệt trigger vàGPIOfeedback có thể ghiCAM tại thời điểm chụp; phải kiểm đấu nối/firmware.'),
('ILX LR1 exposure port','sony-terminal','EXPOSURE','ILX-LR1 có EXPOSUREoutput cùngFOCUS/TRIGGER; chưa biết61T đã nối/ghi tín hiệu này.'),
('ILX LR1 shutter selection','sony-shutter','mechanical shutter or an electronic shutter','ILX-LR1 cho chọn shutter cơ/điện tử; không suy ra shutter cơ này giống globalleaf P1.'),
('Terrain changes overlap','qgc-survey','effective overlap in images','Địa hình khácHome làm overlap thực khác tính phẳng; terrainfollowing cần dữ liệu phù hợp.'),
('Independent accuracy checks','pix4d-checkpoints','Checkpoints are used','Checkpoint dùng đánh giá, tách khỏiGCP dùng hiệu chỉnh.'),
('Photogrammetry deliverables','odm-outputs','odm_orthophoto.tif','ODM có orthophotoGeoTIFF vàpointcloud/DSM/DTM theo cấu hình; chưa tích hợpAERIS.'),
('TrueView641 PPK workflow','geocue641-guide','PPK system','TrueView641 ghiGNSSraw để hiệu chỉnh hậu kỳLP360; cần chọnbaseworkflow trước thu thập.'),
('TrueView641 alignment workflow','geocue641-guide','heading alignment maneuver needs to be done','TrueView641 yêu cầu headingalignment trước/sau nhiệm vụ mỗi chuyến; demo chưa xác nhận.'),
('TrueView641 data flush','geocue641-guide','Do not power off the system during this time','Cần hoàn tất ghi/chuyển dữ liệu rồi mới tắtpayload; chưa xác nhận demo.'),
('LP360 RTK scope','geocue-rtk-scope','If your cycle is from an RTK drone','LP360 có workflowguestRTK; không mở rộng giới hạnTrueView641 thành mọiLP360 không hỗ trợRTK.')]
rows=[]
for entity,src,needle,value in specs:
 s=by[src];p=D/'snapshots'/(src+'.txt');text=p.read_text();i=text.find(needle);assert i>=0,(src,needle)
 span=text[max(0,i-25):min(len(text),i+len(needle)+110)]
 rows.append({'entity':entity,'field':'finding','value':value,'evidence_span':span,'extraction':'normalized','tier':'A','capture':{'url':s['url'],'fetched_at':s['at'],'snapshot':p.name,'source':src,'origin_id':('dji'if src.startswith('dji')else'pix4d'if src.startswith('pix4d')else'geocue'if src.startswith('geocue')else src.split('-')[0]),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'raw_snapshot':s['snapshot'],'raw_sha256':s['sha256'],'derivation':'HTML text extraction or PDF pdftotext-layout; raw retained'},'scope':'Publisher documentation only; not demo root cause, as-built Hera capability or field acceptance'})
(D/'claims.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n'for r in rows))
(D/'domain.yaml').write_text('''domain: mapping-camera-fixed-20261015
entity_label: Selected primary mapping acquisition references
schema:
  type_field: null
  fields: [finding, demoApplicability]
rollup_field: null
universe:
  estimate: null
  basis: Selected references, not a census or product compliance matrix
alias_map: {}
ambiguous_clusters:
  - [Mapping on stabilized gimbal, Focal length policy, Focus distinct from focal length]
domain_gates:
  no_inferred_fields: [finding]
''')
print(json.dumps({'claims':len(rows),'successfulCaptures':len(by),'rawBytes':sum(s['bytes']for s in by.values())}))
