"""Read-only independent new-source/profile/charged-artifact verification."""
from pathlib import Path
import copy,hashlib,json,os,sys
R=Path(__file__).resolve().parents[3];E=R/'evidence/betasim-g3-live';Q=E/'qa';NEW=R/'planning/betasimrc02/g3live';OLD=R/'planning/betasimrc02/g3'
os.environ['AERIS_REPOSITORY_ROOT']=str(R);sys.path[:0]=[str(NEW/'runtime/source'),str(R)]
from aeris_runtime import product_inputs as product,integrated_release as release,release_plan_h13 as role
from planning.betasimrc02.g3live.fresh import avd_gate
sha=lambda b:hashlib.sha256(b).hexdigest()
def need(x,n):
 if not x:raise ValueError(n)
checks=[]
def check(name,fn):
 try:q=fn();checks.append({'name':name,'pass':True,'detail':q})
 except Exception as e:checks.append({'name':name,'pass':False,'error':type(e).__name__+':'+str(e)})
gatepath=sorted(E.glob('source-gate*.json'))[-1];gate=json.loads(gatepath.read_bytes());graph=product.validate()
def exact_sources():
 sources={str(Path('aeris_runtime')/p.relative_to(NEW/'runtime/source/aeris_runtime')):sha(p.read_bytes())for p in(NEW/'runtime/source/aeris_runtime').rglob('*')if p.is_file()and p.suffix in('.py','.json','.txt','.parm')and'__pycache__'not in p.parts}
 need(sources==gate['sourceSHA256']and graph['pins']==gate['productSourceSHA256'],'GATE_SOURCE_DRIFT');return {'runtimeFiles':len(sources),'productPins':len(graph['pins']),'readInputs':len(graph['readInputs']),'gateSHA256':sha(gatepath.read_bytes())}
check('new-source-gate-exact-runtime-product-bytes',exact_sources)
def charged():
 names=['AndroidG3Native.java','helper-build.json','native-g3.jar','identity.sh','run.sh'];prefix='planning/betasimrc02/g3live/native/'
 need(all(prefix+n in graph['pins']for n in names),'FIVE_NATIVE_INPUTS_HELD');need(graph['outsideArtifactReadOnly']is False and set(graph['newChargedArtifacts'])=={prefix+'helper-build.json',prefix+'native-g3.jar'},'EXACT_NEW_CHARGED_SET')
 for n,q in graph['newChargedArtifacts'].items():
  need(set(q)=={'sha256','bytes','CASObjectPath','classification'}and q['sha256']==graph['pins'][n]and q['bytes']==(R/n).stat().st_size and q['classification']=='NEW_CUMULATIVE_ARTIFACT32M_ALREADY_CHARGED_NOT_READONLY_EXEMPTION','PORTABLE_TYPED_CHARGED_MAP')
 return {'outsideArtifactReadOnly':False,'chargedArtifacts':graph['newChargedArtifacts'],'allFiveNativeInputsHeld':True}
check('actual-two-charged-artifacts-and-five-held-native-inputs',charged)
attacks=[('flag-readonly',lambda g:g.update(outsideArtifactReadOnly=True)),('omit-all-charge-facts',lambda g:g.update(newChargedArtifacts={})),('charge-size-refund',lambda g:next(iter(g['newChargedArtifacts'].values())).update(bytes=0)),('exempt-classification',lambda g:next(iter(g['newChargedArtifacts'].values())).update(classification='OLD_READONLY_INPUT')),('wrong-CAS-object',lambda g:next(iter(g['newChargedArtifacts'].values())).update(CASObjectPath='evidence/old.jar')),('mutable-physical-fact-serialization',lambda g:next(iter(g['newChargedArtifacts'].values())).update(inode=1)),('drop-actual-JAR-input',lambda g:g['readInputs'].remove('planning/betasimrc02/g3live/native/native-g3.jar'))]
for name,attack in attacks:
 def reject(attack=attack):
  g=copy.deepcopy(graph);attack(g)
  try:product.validate(g)
  except ValueError as e:return {'rejected':str(e),'actualCASOrSourceMutated':False}
  raise ValueError('FORGED_CLASSIFICATION_ACCEPTED')
 check('reject-'+name,reject)
def profile():
 spec=json.loads((NEW/'fresh-emulator-spec.json').read_bytes());old=json.loads((OLD/'fresh-emulator-spec.json').read_bytes());home=R/'.local/betaintegrated01/betasim-g3-live';avd=home/'avd/aeris-beta-m1.avd'
 need(spec['ANDROID_USER_HOME']==str(home)and spec['AVD']==str(avd)and spec['AVD']!=old['AVD'],'DISTINCT_PROFILE_ROOT')
 need(spec['argv']==avd_gate.expected_argv(R)and spec['AVDConfigSHA256']==sha(avd_gate.expected_config(R)),'EXPECTED_ARGV_CONFIG')
 index=spec['prerequisites']['avdIndex'];need(index=={'path':str(avd.parent/'aeris-beta-m1.ini'),'sha256':sha(avd_gate.expected_index(R))},'NEW_INDEX_PATH_SHA')
 need(spec['SDK']==old['SDK']and spec['ADB']==old['ADB']and not home.exists(),'EXISTING_SDK_NO_PROFILE_CREATED')
 return {'newHome':str(home),'exists':False,'AVDConfigSHA256':spec['AVDConfigSHA256'],'indexSHA256':index['sha256'],'argvExact':True}
check('new-profile-spec-config-index-and-argv-consistency',profile)
def manifest():
 v=release.config();old=json.loads((OLD/'runtime/source/aeris_runtime/assets/integrated-release.json').read_bytes())
 need(v['steps']==old['steps']and len(v['steps'])==21,'SAME_21_ROLE_OBJECTS');need(v['guards']==old['guards']and all(v[k]==old[k]for k in('artifactCapBytes','metadataCapBytes','repairReserve','automaticRetries','automaticArchive','authorityRestorable')),'NO_GUARD_OR_QUOTA_CHANGE')
 need(v['metadataRoot']=='evidence/betarc01/release-g3-live'and v['profileHome']=='.local/betaintegrated01/betasim-g3-live'and v['profileSpec']=='planning/betasimrc02/g3live/fresh-emulator-spec.json','NEW_NAMESPACES')
 need(not(R/v['metadataRoot']).exists()and not any((R/'evidence/betarc01'/s['slot']).exists()for s in v['steps']),'NO_PRIOR_ADOPTED_LEDGER_OR_SLOT')
 return {'roles':21,'allOldRoleObjectsEqual':True,'guardsEqual':True,'noLedgerOrSlotsCreated':True,'metadataRoot':v['metadataRoot']}
check('all21-order-and-guards-preserved-no-ledger-or-slot-adoption',manifest)
def hold():
 try:role.require_runtime_package({'label':'betasim-rc02-code-mock-hold'})
 except ValueError as e:need('CODE_MOCK_PACKAGE' in str(e),'EXACT_HOLD');return {'oldCodeMockHoldStillRefused':True,'noCandidateLoadOrExecution':True}
 raise ValueError('CODE_MOCK_HOLD_REMOVED')
check('code-mock-hold-remains-effective',hold)
def old210():
 b=json.loads((E/'entry-baseline01.json').read_bytes());drift=[n for n,h in b['frozenG3SourceFiles'].items()if not(R/n).is_file()or sha((R/n).read_bytes())!=h];need(not drift and len(b['frozenG3SourceFiles'])==210,'OLD_SOURCE_DRIFT');return {'files':210,'drift':[]}
check('old210-still-exact-byte-preserved',old210)
report={'format':'aeris-g3-live-independent-namespace-source-review','version':1,'status':'PASS_PREPARATION_ONLY_NOT_RUNTIME_QUALIFIED'if all(q['pass']for q in checks)else'FAIL','checks':checks,'sourceGateRef':{'path':str(gatepath.relative_to(R)),'sha256':sha(gatepath.read_bytes())},'negativeCasesUseMemoryOnly':True,'compilerRun':False,'AndroidStarted':False,'SITLStarted':False,'AVDCreated':False,'candidateCreated':False,'flightAcceptance':False};p=Q/('namespace-verification%02d.json'%(len(list(Q.glob('namespace-verification*.json')))+1));p.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'status':report['status'],'passed':sum(x['pass']for x in checks),'count':len(checks),'failures':[x for x in checks if not x['pass']],'report':str(p)}))
