"""Publish one funded source artifact only; never creates C0, slot, owner or actor permission."""
from assemble import assemble,AREA,REPO,HERE,BASE_PATH,sha
from selected import selection,SLOTS,PARENT
from pathlib import Path
import os,json,stat,importlib.util,sys
CAP=42356736;RESERVE=5*2**20;OWN_BOUND=64*1024
raw,bootstrap,source,forecast=assemble();assert not HERE.exists()
review=json.loads((REPO/'planning/native-console03-qa/final-review.json').read_text());assert review['readyForArtifactSeal']is True and review['rawModuleSHA256']==sha(source['aeris_runtime/sdk_raw_console.py'])and review['actorsStarted']is False
with selection()as(base,s):
 from aeris_runtime.pipeline_contract import require_closed_contract
 from aeris_runtime.launch_namespace import retained_campaigns
 from launcher import current_artifact_union
 contract=require_closed_contract();basebytes=current_artifact_union(BASE_PATH.parent);retained=retained_campaigns()
 assert source==s
 for slot in SLOTS:assert not(REPO/'evidence/betarc01'/slot).exists()
 cfg=json.loads(s['aeris_runtime/assets/integrated-release.json']);assert not(REPO/cfg['profileHome']).exists()
 forecast_own=sum(forecast[k]for k in('zipPhysicalForecastBytes','bootstrapPhysicalForecastBytes','specPhysicalForecastBytes','apkAliasForecastBytes'))
 assert forecast_own<=OWN_BOUND
 # Same baseline metadata artifact (4 KiB), unchanged cap/reserve and retained-source accounting as R4.
 projected=4096+basebytes+sum(r['artifactBytes']for r in retained)+forecast_own+RESERVE
 assert projected<=CAP,(projected,CAP)
 pin=sha(raw)
 def publish(path,body):
  assert not path.exists();fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o444)
  with os.fdopen(fd,'wb')as f:f.write(body);f.flush();os.fsync(f.fileno())
 HERE.mkdir(mode=0o700)
 publish(HERE/'launcher.py',bootstrap);os.link(HERE/'launcher.py',HERE/'polygon_capsule.py')
 publish(HERE/'emulator-spec.json',s['emulator-spec.json']);assert(HERE/'emulator-spec.json').stat().st_nlink==1
 publish(HERE/'polygon-capsule.zip',raw)
 assets=HERE/pin;assets.mkdir(mode=0o700);os.link(BASE_PATH/'native.apk',assets/'native.apk')
 for path in(assets,HERE):
  fd=os.open(path,os.O_RDONLY)
  try:os.fsync(fd)
  finally:os.close(fd)
 seen=set();own=0
 for name in('launcher.py','polygon_capsule.py','emulator-spec.json','polygon-capsule.zip'):
  p=HERE/name;q=p.stat();key=q.st_dev,q.st_ino
  assert stat.S_ISREG(q.st_mode)and not q.st_mode&0o222
  if key not in seen:own+=q.st_blocks*512;seen.add(key)
 own+=assets.stat().st_blocks*512
 assert own==forecast_own and own<=OWN_BOUND
 total=4096+basebytes+sum(r['artifactBytes']for r in retained)+own+RESERVE;assert total<=CAP
 spec=importlib.util.spec_from_file_location('e2e02_capsule',HERE/'polygon_capsule.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
 manifest,resolved,policy,actual=m.load(HERE/'polygon-capsule.zip',pin,BASE_PATH,base);assert resolved==source
 report=dict(status='SEALED_SOURCE_QUALIFIED_REQUIRES_HOST_ADMISSION_NO_ACTOR_AUTHORITY',candidateSHA256=pin,candidatePath=str((HERE/'polygon-capsule.zip').relative_to(REPO)),parentSHA256=PARENT,logicalBytes=len(raw),deltaCount=forecast['deltaCount'],sourceCount=len(source),roles=manifest['roles'],artifact=dict(projectedBytes=total,capBytes=CAP,reserveBytes=RESERVE,marginBytes=CAP-total,currentOwnBytes=own,baseBytes=basebytes,retained=retained),contract=contract,guards=manifest['guards'],native=base['native'],admitted=False,authorityGranted=False,C0Created=False,slotsCreated=False,AVDCreated=False,actorsStarted=False,sourceBudgetAllSixRoles=True,rawConsoleClaimPerRoleBytes=528384,rawConsoleMetadataPerRoleBytes=8192,childOutputRequiredBytes=2080768,childOutputAvailableBytes=2080768,childOutputDeficitBytes=0,capsRaised=False)
 (AREA/'release-lock.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n');print(json.dumps(report))
