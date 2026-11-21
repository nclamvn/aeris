"""Cold fresh-profile qualification: original bytes, dynamic bound UID, no grants."""
from pathlib import Path
import hashlib,json,re,time
from .paths import repository,PACKAGE_ROOT
from .once_reader import read_ref
from .status15_reader import command
from .release_plan_h13 import role,case_root,role_for_slot
def need(v,n):
 if not v:raise ValueError('FRESH_G1_'+n)
def sha(b):return hashlib.sha256(b).hexdigest()
def anchor():
 from .integrated_release import enabled,genesis_anchor
 if enabled():return genesis_anchor()
 r=repository();a=json.loads((PACKAGE_ROOT/'assets/fresh-g1-anchor.json').read_bytes())
 for name,h in a['sourcePins'].items():
  p=r/name;need(p.is_file()and not p.is_symlink()and sha(p.read_bytes())==h,'GENESIS_ORIGINAL_SHA:'+name)
 doc=json.loads((r/a['coldReport']).read_bytes());need(doc['APKSHA256']==a['APK_SHA256']and doc['APKSourceSHA256']==a['nativeSourceSHA256']and doc['registryHead']==a['registryHead']and doc['authorizationSHA256']==a['authorizationSHA256']and doc['privateUID']==a['privateUID'],'GENESIS_BINDING')
 row=next(x for x in doc['originals']if x['name']=='initial-private-tar');record,argv,remote,raw=command(r/a['store'],row['ref']);need(record['exit']==0 and record['captureComplete']and raw and sha(raw)==doc['coldReplay']['privateTARSHA256'],'GENESIS_ORIGINAL_TAR')
 from planning.betaandroid01.fresh.replay import replay_private_tar
 replay_private_tar(raw,sha(raw),a['authorizationSHA256'],a['registryHead']);return a
def original(owner,ref,args):
 c=owner.case;store=c['device'].root;record,argv,remote,raw=command(store,ref)
 expected=args[1:]if args[:1]==['shell']else args
 need(record['exit']==0 and record['captureComplete']and read_ref(store,record['stderrRef'])==b''and argv[:3]==[c['device'].adb,'-s','emulator-5582']and remote==expected,'ORIGINAL_COMPLETE_COMMAND')
 return record,raw
def verify_sdk(owner,proof):
 if 'freshSDK'not in proof:
  from .reconcile_h13 import verify_sdk as legacy
  return legacy(owner,proof)
 a=anchor();v=proof['freshSDK'];name=role_for_slot(owner.root.name)[0]
 need(name in('sdk-first','sdk-second')and v['candidateSHA256']==owner.digest and v['APK_SHA256']==owner.manifest['native']['APK_SHA256']==a['APK_SHA256']and v['nativeSourceSHA256']==a['nativeSourceSHA256']and v['role']==name and v['activityStarted']is False and v['authorityRestorable']is False and v['APStarted']is False,'SDK_SCOPE')
 samples=v['samples'];need(len(samples)==2 and[s['offsetSeconds']for s in samples]==[0,30]and samples[1]['targetHostNs']-samples[0]['targetHostNs']==30_000_000_000,'SDK_FIXED_TARGETS')
 from planning.betaandroid01.fresh import runner as p
 boots=[]
 for s in samples:
  refs=s['refs'];row,b=original(owner,refs['boot'],list(p.BOOT));need(row['startedHostNs']>=s['targetHostNs'],'SAMPLE_NOT_BEFORE_TARGET');boot=b.decode().strip();need(re.fullmatch('[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}',boot),'REAL_BOOT_UUID');boots.append(boot)
  need(original(owner,refs['cold'],['shell','sh','-c',p.COLD])[1]==b'ABSENT\n','COLD')
  need(original(owner,refs['user'],['shell','am','get-current-user'])[1]==b'0\n','USER0')
  need(original(owner,refs['profile'],list(p.PROFILE))[1].decode().strip()=='aeris-beta-m1','PROFILE')
  need(original(owner,refs['path'],list(p.PM_PATH))[1].decode().strip()=='package:'+a['baseAPK'],'PERSISTED_PATH')
  need(original(owner,refs['apk'],['shell','sha256sum',a['baseAPK']])[1].decode().split()==[a['APK_SHA256'],a['baseAPK']],'PERSISTED_SHA')
  facts=original(owner,refs['stat'],['shell','sh','-c',p.PRIVATE_STAT])[1];need(re.fullmatch(f'directory {a["privateUID"]} {a["privateUID"]} [1-9][0-9]*\n'.encode(),facts)is not None,'EXACT_BOUND_UID')
 need(boots[0]==boots[1]==v['kernelBootUUID']and boots[0]!=a['kernelBootUUID'],'NEW_STABLE_BOOT')
 if name=='sdk-second':
  first=json.loads((case_root('sdk-first')/'reports/fresh-sdk.json').read_bytes());need(boots[0]!=first['kernelBootUUID']and first['candidateSHA256']==owner.digest,'DISTINCT_SECOND_BOOT')
 row,raw=original(owner,v['privateTARRef'],list(p.TAR));need(len(raw)<=32768 and sha(raw)==a['privateTARSHA256'],'WHOLE_GENESIS_PRIVATE_BYTES_PERSIST')
 from planning.betaandroid01.fresh.replay import replay_private_tar
 replay=replay_private_tar(raw,sha(raw),a['authorizationSHA256'],a['registryHead']);need(v['replay']==replay,'COLD_REPLAY_EXACT')
 need(original(owner,v['coldAfterRef'],['shell','sh','-c',p.COLD])[1]==b'ABSENT\n','STILL_COLD_AFTER_TAR')
 return{'originalPrivateBytesConserved':True,'pendingTransactions':0,'actualKernelBootUUID':boots[0],'flightAcceptance':False}
def require_sdk_pair(manifest,digest):
 from types import SimpleNamespace
 result=[]
 for name in('sdk-first','sdk-second'):
  root=case_root(name);path=root/'reports/fresh-sdk.json';need(path.is_file(),'SDK_PAIR_MISSING:'+name);v=json.loads(path.read_bytes());store=root/'sessions'/role(name)['run']/'android-api';owner=SimpleNamespace(root=root,digest=digest,manifest=manifest,case={'device':SimpleNamespace(root=store,adb=v['adb'])})
  verify_sdk(owner,{'freshSDK':v})
  for rel in('guardian/closure.json','diagnostics/guardian-process/close.json'):
   from .member_pack import logical_original
   p=root/rel;q=json.loads(logical_original(p));need(type(q['exit'])is int and q['exit']==0 and q.get('failure')is None,'SDK_CLOSE_EXIT0')
  terminal=json.loads((root/'reports/owner-terminal.json').read_bytes());need(terminal['candidateSHA256']==digest and terminal['status']=='FRESH_SDK_COLD_CLOSED_NOT_FLIGHT','SDK_TERMINAL')
  result.append({'slot':root.name,'kernelBootUUID':v['kernelBootUUID'],'reportSHA256':sha(path.read_bytes())})
 need(result[0]['kernelBootUUID']!=result[1]['kernelBootUUID'],'PAIR_DISTINCT_BOOTS');return result
def state_descriptor():
 a=anchor();return{'format':'aeris-fresh-native-g1-anchor','version':1,'genesisAuthorizationSHA256':a['authorizationSHA256'],'anchorRawSHA256':a['privateTARSHA256'],'registryHead':a['registryHead'],'directGenerations':[],'archivedGenerations':0,'lifetimeGenerations':0,'newCaseMaximumGenerations':2,'privateUID':a['privateUID'],'APK_SHA256':a['APK_SHA256'],'nativeSourceSHA256':a['nativeSourceSHA256']}
def prepare_native(owner,case,*,deadline_ns):
 require_sdk_pair(owner.manifest,owner.digest);a=anchor();d=case['device']
 need(d.command(['shell','sh','-c','if pidof vn.rtr.aeris.betasim09 >/dev/null; then echo RUNNING; else echo ABSENT; fi'],deadline_ns=deadline_ns,maximum_bytes=256)==b'ABSENT\n','NATIVE_START_COLD')
 export=d._export_private(case['context']['run'],d.root.parent/'native-restart-metadata.tar',deadline_ns=deadline_ns,metadata_only=True,maximum_bytes=64*2**20,product_full_closed=True)
 need(export['captureComplete']and export['sha256']==a['privateTARSHA256'],'NATIVE_PRIOR_WHOLE_GENESIS_TAR');case['backup17']=export;return export
def archive_check(owner,case,export,stage,*,deadline_ns,selected_closed=()):
 from .metadata_budget import capture_command
 a=anchor();checks=case.setdefault('freshArchiveChecks',set());need(stage in('migration','first-close','final-close')and stage not in checks,'ONE_FRESH_COLD_CHECK_PER_STAGE');checks.add(stage)
 previous=case.get('lastRegistryProof17');head=previous['registryHead']if previous else a['registryHead'];source=repository()/'planning/betaandroid02/archive.py'
 argv=[__import__('sys').executable,'-B',str(source),'--backup',export['path'],'--backup-sha',export['sha256'],'--expected-head',head,'--candidate-sha',owner.digest,'--authorization-sha',a['authorizationSHA256']]
 for g in selected_closed:argv+=['--selected-closed',g]
 owner.budget.tick('commands')
 with owner.budget.operation({'commands':65536+4096+8192,'external_task':65536+4096+8192}):r=capture_command(owner.budget,'external_task',argv,deadline_ns=deadline_ns,stdout_limit=65536,stderr_limit=4096)
 out=r['stdout'];err=r['stderr'];owner.budget.write('external_task',owner.root/'reports'/('fresh-'+stage+'-stdout.bin'),out);owner.budget.write('external_task',owner.root/'reports'/('fresh-'+stage+'-stderr.bin'),err)
 owner.write('fresh-'+stage+'-capture.json',{'argv':argv,'pid':r['pid'],'exit':r['exit'],'captureComplete':r['captureComplete'],'failure':None if r['failure']is None else str(r['failure']),'stdoutSHA256':sha(out),'stderrSHA256':sha(err)})
 need(r['failure']is None and r['captureComplete']and r['exit']==0 and not err,'COLD_REPLAY_COMPLETE');proof=json.loads(out)
 need(proof['sourceCandidateSHA256']==owner.digest and proof['nativeTARSHA256']==export['sha256']and proof['pendingTransactions']==0 and proof['freshGenesisAuthorizationSHA256']==a['authorizationSHA256'],'COLD_SOURCE_BINDING')
 need(previous is None or all(proof['counters'][k]>=v for k,v in previous['counters'].items()),'MONOTONIC_HIGHWATER')
 case['lastRegistryProof17']=proof
 if stage=='migration':
  need(proof['counters']['committedGenerations']==0,'PRISTINE_GENESIS_BEFORE_ACTIVITY')
  from .domain_contract import bind_existing
  bind_existing(owner,case,deadline_ns=deadline_ns);case['device'].migration17_verified=True
 if stage=='final-close':
  need(proof['activeJournals']==2 and proof['archivedJournals']==0 and proof['counters']['reservedRecords']==proof['counters']['committedRecords']==0,'TWO_UNUSED_NO_INPUT_NO_ARCHIVE')
  path=owner.root/'reports/native-journal17-archive-proof.json';owner.budget.write('external_task',path,out);case['archiveProofRef17']={'path':str(path),'bytes':len(out),'sha256':sha(out)}
  # The next cold archive owns no Activity. Its anchor is this release's
  # original two-generation native close, never an older profile's receipt.
  owner.write('native-storage-anchor-rc02.json',{'format':'aeris-fresh-release-storage-anchor','version':1,
   'candidateSHA256':owner.digest,'APK_SHA256':owner.manifest['native']['APK_SHA256'],
   'nativeSourceSHA256':owner.manifest['native']['sourceSHA256'],
   'genesisAuthorizationSHA256':a['authorizationSHA256'],'registryHead':proof['registryHead'],
   'nativeTARSHA256':export['sha256'],'archiveReceivers':[],'approvedSources':[],
   'authorityRestorable':False})
 return proof
