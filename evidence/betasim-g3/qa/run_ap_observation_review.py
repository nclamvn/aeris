"""Cold AP-observation proof attacks with synthetic original CRC records."""
from pathlib import Path
from types import SimpleNamespace
import hashlib,json,os,sys,tempfile
ROOT=Path(__file__).resolve().parents[3];SRC=ROOT/'planning/betasimrc02/g3/runtime/source'
os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT);sys.path[:0]=[str(SRC),str(ROOT),str(Path(__file__).parent)]
from transport_fixture import fixture
from aeris_runtime.telemetry import CommittedTransportReader
from aeris_runtime.g3_reboot import replay_observation
QA=Path(__file__).parent;source=SRC/'aeris_runtime/g3_reboot.py';startsha=hashlib.sha256(source.read_bytes()).hexdigest();results=[]
with tempfile.TemporaryDirectory(prefix='codex-tmp-g3-ap-independent-20261107-',dir=QA)as td:
 for i,(name,old_same,stale)in enumerate([('valid-new-context',False,False),('same-old-context-must-refuse',True,False),('stale-recorded-observation-must-refuse',False,True)]):
  c,p=fixture(Path(td)/str(i));r=CommittedTransportReader(c['root']/'raw/transport-journal',c['context'])
  while not r.advance(p):pass
  old=dict(c['context'])if old_same else{**c['context'],'run':'qa-old','boot':'d'*32}
  launch={**{k:c['context'][k]for k in('run','epoch','boot')},'APSHA256':'f'*64,'supervisorPID':1001}
  (c['root']/'raw/ap-supervisor-launch.json').write_text(json.dumps(launch))
  c.update(g3ReadOnlyPrior={'context':old},launcher=SimpleNamespace(receipt={'AP':launch}),config={'APSHA256':'f'*64})
  obs={'candidateSHA256':'a'*64,'newContext':c['context'],'oldContext':old,'committedTransportPrefix':dict(r.witness.prefix),'originalCRCHeartbeat':r.witness.h,'originalCRCGlobalPositionWithBootMs':r.witness.p,'observedActualAPBootMs':r.witness.p['bootMs'],'observationHostNs':12_000_000_001 if stale else 10_002_000_000}
  owner=SimpleNamespace(case=c,digest='a'*64)
  try:replay_observation(owner,obs);accepted=True;error=None
  except (ValueError,KeyError,TypeError)as e:accepted=False;error=str(e)
  expected=i==0;results.append({'name':name,'expectedAccepted':expected,'actualAccepted':accepted,'pass':accepted==expected,'error':error})
report={'format':'aeris-g3-independent-ap-observation-review','version':1,'provenance':'SYNTHETIC_ORIGINAL_CRC_NO_ACTOR','verifierPatched':False,'tests':results,'count':len(results),'passed':sum(q['pass']for q in results),'sourceSHA256':startsha,'sourceStable':startsha==hashlib.sha256(source.read_bytes()).hexdigest(),'scratchRemoved':not Path(td).exists(),'flightAcceptance':False};report['status']='PASS'if all(q['pass']for q in results)else'FAIL'
existing=list(QA.glob('ap-observation-review*.json'));p=QA/('ap-observation-review%02d.json'%(len(existing)+1));p.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'status':report['status'],'passed':report['passed'],'count':report['count'],'report':str(p)}))
