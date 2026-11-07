"""Regenerate only new derivative closure assets; does not launch actors."""
from pathlib import Path
import hashlib,json,os,sys
R=Path(__file__).resolve().parents[2];H=Path(__file__).resolve().parent;S=H/'runtime/source/aeris_runtime'
os.environ['AERIS_REPOSITORY_ROOT']=str(R);sys.path[:0]=[str(S.parent),str(R)]
from aeris_runtime.product_inputs import discover
from aeris_runtime.pipeline_contract import source_pins,sites,owners,health_contract,require_closed_contract
from aeris_runtime.metadata_budget import observer_envelope
from aeris_runtime.dependencies import LEAVES
sha=lambda b:hashlib.sha256(b).hexdigest()
enc=lambda v:(json.dumps(v,sort_keys=True,separators=(',',':'))+'\n').encode()
def put(path,raw):
 if path.exists()and path.read_bytes()==raw:return
 tmp=path.with_name('.'+path.name+'.pending-betaandroid');assert not tmp.exists()
 with tmp.open('xb')as f:f.write(raw);f.flush();os.fsync(f.fileno())
 os.replace(tmp,path)
def main():
 build=json.loads((R/'evidence/betaandroid01/fresh-native-build01.json').read_bytes())
 held={k:build[k]for k in('sourcePins','sourceSHA256','inputArchiveSHA256')};held['APK_SHA256']=build['sha256'];put(S/'assets/fresh-native-source.json',enc(held))
 old=json.loads((R/'planning/betarc01/active/source/aeris_runtime/assets/product-input-closure.json').read_bytes())
 entries=[n.replace('planning/betarc01/active/forensic.py','planning/betaandroid01/runtime/fresh.py').replace('planning/betarc01/active/companion.mjs','planning/betaandroid01/runtime/companion.mjs')for n in old['entrypoints']]
 reads=old['readInputs']+[str(p.relative_to(R))for p in(H/'fresh').glob('*.py')]+list(build['sourcePins'])+['planning/betaandroid01/runtime/fresh-emulator-spec.json','planning/betaandroid01/runtime/fresh.py','planning/betarc01/active/forensic.py']
 graph=discover(entries,reads);put(S/'assets/product-input-closure.json',enc(graph))
 pins={'format':'aeris-positive-campaign-writer-contract','version':4,'sourceSHA256':source_pins(S),'sites':sites(S,include_source_sha=False),'siteFileHashBinding':'SOURCE_SHA256_BY_EXACT_LOGICAL_MODULE','owners':owners(),'envelope':observer_envelope(),'frozenLeafSHA256':{n:sha((R/n).read_bytes())for n in LEAVES},'productInputClosure':graph,'healthContract':health_contract(),'metadataBoundary':'EXPLICIT_PREWRITE_HOOK_OR_PARENT_BOUNDED_PIPE'}
 put(S/'assets/pipeline-writer-pins.json',enc(pins));proof=require_closed_contract()
 full={str(Path('aeris_runtime')/p.relative_to(S)):sha(p.read_bytes())for p in sorted(S.rglob('*'))if p.is_file()and p.suffix in('.py','.json','.txt','.parm')and '__pycache__'not in p.parts}
 report={'format':'aeris-betaandroid01-runtime-source-hold','sourceSHA256':full,'productSourceSHA256':graph['pins'],'proof':proof,'nativeBuildReceiptSHA256':sha((R/'evidence/betaandroid01/fresh-native-build01.json').read_bytes()),'status':'PASS','verificationScope':'DETERMINISTIC_SOURCE_CLOSURE_NOT_RUNTIME_OR_INDEPENDENT_QA','independentReviewer':False}
 n=1
 while(R/f'evidence/betaandroid01/fresh-source-gate{n:02d}.json').exists():n+=1
 out=R/f'evidence/betaandroid01/fresh-source-gate{n:02d}.json';out.open('x').write(json.dumps(report,indent=2)+'\n');print(json.dumps({'gate':str(out.relative_to(R)),'sourceFiles':len(report['sourceSHA256']),'readInputs':len(graph['readInputs']),'productPins':len(graph['pins']),'proof':proof}))
if __name__=='__main__':main()
