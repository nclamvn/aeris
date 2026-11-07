"""Hold qualification source and aliases in the one staging runtime package."""
from pathlib import Path
import hashlib,json,os,sys
R=Path(__file__).resolve().parents[2];H=R/'planning/betaandroid02';S=R/'planning/betaandroid01/runtime/source/aeris_runtime';E=R/'evidence/betaandroid06'
os.environ['AERIS_REPOSITORY_ROOT']=str(R);sys.path[:0]=[str(S.parent),str(R)]
from aeris_runtime.product_inputs import discover
from aeris_runtime.pipeline_contract import source_pins,sites,owners,health_contract,require_closed_contract
from aeris_runtime.metadata_budget import observer_envelope
from aeris_runtime.dependencies import LEAVES
sha=lambda b:hashlib.sha256(b).hexdigest()
enc=lambda v:(json.dumps(v,sort_keys=True,separators=(',',':'))+'\n').encode()
def put(p,b):
 if p.exists()and p.read_bytes()==b:return
 tmp=p.with_name('.'+p.name+'.g1-pending');assert not tmp.exists()
 with tmp.open('xb')as f:f.write(b);f.flush();os.fsync(f.fileno())
 os.replace(tmp,p)
def main():
 c1=json.loads((R/'evidence/betaandroid05/candidate02.json').read_bytes());m=json.loads((R/c1['candidatePath']/'candidate.json').read_bytes());old=m['productInputClosure']
 entries=[n.replace('planning/betaandroid05/forensic.py','planning/betaandroid06/driver.py')for n in old['entrypoints']]
 a=json.loads((S/'assets/fresh-g1-anchor.json').read_bytes());extra=[str(p.relative_to(R))for p in H.glob('*.py')if not p.name.startswith('test_')and p.name not in('hold.py','prepare.py')]+['planning/betaandroid02/state.mjs','planning/betaandroid02/native-unused.mjs','planning/betarc01/active/sdk.py','planning/betarc01/active/native.py']+list(a['sourcePins'])+list(json.loads((S/'assets/domain-forensic-anchor.json').read_bytes())['sourcePins'])+['planning/betaandroid01/runtime/fresh.py']
 extra+=['planning/betaandroid05/forensic.py','planning/betaandroid06/replay.py','planning/betaandroid06/RecoveryCore06.java','planning/betaandroid06/AndroidRecovery06.java','planning/betaandroid06/run-guest.sh','planning/betaandroid06/recovery06.jar']+list(json.loads((S/'assets/recovery06-anchor.json').read_bytes())['sourcePins']);graph=discover(entries,old['readInputs']+extra);put(S/'assets/product-input-closure.json',enc(graph))
 pins={'format':'aeris-positive-campaign-writer-contract','version':4,'sourceSHA256':source_pins(S),'sites':sites(S,include_source_sha=False),'siteFileHashBinding':'SOURCE_SHA256_BY_EXACT_LOGICAL_MODULE','owners':owners(),'envelope':observer_envelope(),'frozenLeafSHA256':{n:sha((R/n).read_bytes())for n in LEAVES},'productInputClosure':graph,'healthContract':health_contract(),'metadataBoundary':'EXPLICIT_PREWRITE_HOOK_OR_PARENT_BOUNDED_PIPE'}
 put(S/'assets/pipeline-writer-pins.json',enc(pins));proof=require_closed_contract();full={str(Path('aeris_runtime')/p.relative_to(S)):sha(p.read_bytes())for p in sorted(S.rglob('*'))if p.is_file()and p.suffix in('.py','.json','.txt','.parm')and '__pycache__'not in p.parts}
 report={'format':'aeris-fresh-g1-source-gate','status':'PASS','sourceSHA256':full,'productSourceSHA256':graph['pins'],'nativeBuildReceiptSHA256':sha((R/'evidence/betaandroid01/fresh-native-build01.json').read_bytes()),'proof':proof,'independentReviewer':False,'scope':'SOURCE_CLOSURE_ONLY_NOT_RUNTIME_ACCEPTANCE'}
 n=1
 while(E/f'source-gate{n:02d}.json').exists():n+=1
 (E/f'source-gate{n:02d}.json').open('x').write(json.dumps(report,indent=2)+'\n');print(json.dumps({'sourceFiles':len(full),'productPins':len(graph['pins']),'gate':f'source-gate{n:02d}.json','proof':proof}))
if __name__=='__main__':main()
