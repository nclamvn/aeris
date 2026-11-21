"""Exact current cold state. OPEN is quarantined, never inferred CLOSED from magic.

Historical m801 remains a predecessor proof. This observation grants no rights,
SDK qualification, native acceptance, or continuous filesystem antirollback.
"""
from pathlib import Path
from types import SimpleNamespace
import base64,hashlib,json,re,tarfile
from .paths import PACKAGE_ROOT,repository
from .native17 import need,sha,decode,workspace17,conserved_workspace17
from .metadata_budget import encoded
from .once_reader import read_ref,read_receipts
from .installclosure_h4 import original_command
from planning.betarc01.continuation_h13 import anchor as historical
from planning.betarc01.tar_profile_h7.archive import verify_storage
ASSET='aeris_runtime/assets/current-state08-originals.json'
INDEX=historical.INDEX;MAGIC=historical.MAGIC;RAW_SHA='22d649b6f80a7e8d828a4d1b01d701973924c97e0c9f536480ac4a7d95cfa4b9';HEAD='8645628b1ab0016f96bcfeb6673981d431473bf9f87c737b37aa73602dc08e47';OPEN='08774b1ad5e0452abbf1f6ebf17c11b2'
def asset():
 raw=(PACKAGE_ROOT/'assets/current-state08-originals.json').read_bytes();need(len(raw)<=65536,'CURRENT08_ASSET_BOUND');v=decode(raw);s=v['state']
 need(v['format']=='aeris-current-private-state08'and type(v['version'])is int and v['version']==1 and v['raw']['sha256']==RAW_SHA and v['raw']['bytes']==259584 and s['format']=='aeris-current-private-state08-counts'and s['anchorRawSHA256']==RAW_SHA and s['registryHead']==HEAD and all(type(s[k])is int for k in('lifetimeGenerations','archivedGenerations','inputRecords','newCaseMaximumGenerations'))and s['lifetimeGenerations']==11 and s['archivedGenerations']==8 and s['inputRecords']==0 and s['newCaseMaximumGenerations']==2 and s['authorityRestorable']is False,'CURRENT08_EXACT_SCHEMA')
 direct=sorted(n.rsplit('/',1)[1][:-5]for n in v['table']['files']if re.fullmatch(r'files/product-input01/[a-f0-9]{32}[.]aj02',n));need(direct==s['directGenerations']and len(direct)==3 and OPEN in direct and len(v['table']['files'])==86 and len(v['table']['directories'])==9,'CURRENT08_EXACT86_DIRECT3')
 need(v['quarantine']=={'generation':OPEN,'registryDisposition':'OPEN','semanticDisposition':'OPEN_ZERO','bytes':23,'records':0,'head':'0'*64,'closeProven':False,'authorityRestorable':False},'CURRENT08_OPEN_NOT_CLOSED')
 return v

def state_descriptor():
 v=asset();return {'format':'aeris-current08-source-bound-state-reference','version':1,'assetSourcePath':ASSET,'assetSHA256':sha((PACKAGE_ROOT/'assets/current-state08-originals.json').read_bytes()),'state':v['state'],'quarantine':v['quarantine']}

def source_replay():
 from .product_native09 import verify_originals
 v=asset();repo=repository()
 for name,row in v['inputs'].items():
  p=repo/name;need(p.is_file()and not any(q.is_symlink()for q in[p,*p.parents])and p.stat().st_size==row['bytes']and sha(p.read_bytes())==row['sha256'],'CURRENT08_SOURCE_ORIGINAL:'+name)
 prior=historical.source_replay();p=repo/v['raw']['path'];table,scan=historical.rich(p,RAW_SHA);need(table==v['table'],'CURRENT08_EXACT_FULL_TABLE')
 old=prior['table'];need(table['directories']==old['directories'],'CURRENT08_ALL_DIRECTORY_METADATA')
 for n,row in old['files'].items():
  if n!=INDEX:need(table['files'].get(n)==row,'CURRENT08_PRIOR82_IMMUTABLE:'+n)
  else:need(all(table['files'][n][k]==row[k]for k in('mode','uid','gid')),'CURRENT08_INDEX_METADATA')
 new=scan['inputOriginals'][INDEX];before=prior['scan']['inputOriginals'][INDEX];need(new.startswith(before)and len(new)-len(before)==573,'CURRENT08_EXACT_TWO_ROW_SUFFIX')
 lines=new[len(before):].splitlines();need(len(lines)==2,'CURRENT08_TWO_REGISTRY_ROWS');r13=lines[0].decode().split('\t');r14=lines[1].decode().split('\t')
 need(r13[0]=='13'and r13[1]==historical.CURRENT_HEAD and r13[2]=='GEN_BEGIN'and base64.b64decode(r13[3],validate=True).decode()==OPEN and r14[0]=='14'and r14[1]==r13[4]and r14[2]=='GEN_COMMIT'and r14[4]==HEAD,'CURRENT08_GENERATION_APPEND_ORDER')
 need(base64.b64decode(r14[3],validate=True).decode().split('\t')==[r13[4],OPEN,'23','0'*64,'65055','140431'],'CURRENT08_EXACT_COMMIT_NO_CLOSE')
 manifest=decode((repo/'evidence/nativejournal17/candidates'/v['observedCandidateSHA256']/'candidate.json').read_bytes());need(sha(encoded(manifest).rstrip(b'\n'))==v['observedCandidateSHA256']and manifest['native']['APK_SHA256']==v['APKSHA256']and manifest['native']['sourceSHA256']==v['nativeSourceSHA256'],'CURRENT08_ORIGINAL_G107_CANDIDATE')
 root=repo/'evidence/betarc01/g107/sessions/beta-rc01-native01/android-api';observations=verify_originals(root,manifest);rows=read_receipts(root,'request');need(len(rows)==2 and observations['count']==2,'CURRENT08_TWO_G107_ORIGINAL_STATUS')
 additions=set(table['files'])-set(old['files']);expected={'files/product-input01/'+OPEN+'.aj02'}
 with tarfile.open(name=p,mode='r:')as t:
  for row in rows:
   raw=read_ref(root,row['snapshotRef']);s=decode(raw);name='files/product-observations01/status-'+row['requestNonce']+'.json';need(t.extractfile(name).read()==raw,'CURRENT08_COLD_STATUS_EQUALS_SOURCE');expected.add(name);i=s['input'];j=i['journal']
   need(s['pid']==2113 and s['processEpoch']=='2dd62692e86f46bdaef83ed527eceddf'and i['producerKeyId']=='80fccd8c9eaa2ae5f3abdc4550a57d97cb5074d831092336e9e7de50732e3b4e'and j['generation']==OPEN and j['sequence']==0 and j['bytes']==23 and j['head']=='0'*64 and j['lifetimeReservedGenerationCount']==11 and j['lifetimeReservedRecordCount']==0 and all(i.get(k)is False for k in('closed','failed','pending','configured','closeRequested','workerTerminated'))and i['ioReservations']==0 and i['terminalReleaseUnknown']is None and all(j.get(k)is False for k in('closed','failed','durablyDrained','pendingOutcome')),'CURRENT08_SOURCE_OPEN_ZERO_NOT_UNUSED_CLOSED')
 need(additions==expected and scan['inputOriginals']['files/product-input01/'+OPEN+'.aj02']==MAGIC,'CURRENT08_EXACT_THREE_G107_ADDITIONS')
 proof=verify_storage(p,RAW_SHA,HEAD,source_candidate=v['observedCandidateSHA256'],archive_receivers=[prior['archiveReceiver']],approved_sources=[],node='NOT_CALLED_UNUSED_ONLY',require_selected_closed=[g['generation']for g in prior['closedUnused']])
 need(proof['pendingTransactions']==0 and proof['activeJournals']==3 and proof['archivedJournals']==8 and proof['counters']=={**prior['registryProof']['counters'],'reservedGenerations':11,'committedGenerations':11},'CURRENT08_WHOLE_REGISTRY_COUNTERS')
 return {**prior,'asset':v,'table':table,'scan':scan,'registryProof':proof,'quarantine':v['quarantine'],'observationProof':observations}

def reconcile(path,digest,*,source_candidate,native_apk_sha,native_source_sha):
 replay=source_replay();v=replay['asset'];need(type(source_candidate)is str and re.fullmatch('[a-f0-9]{64}',source_candidate)is not None and native_apk_sha==v['APKSHA256']and native_source_sha==v['nativeSourceSHA256'],'CURRENT08_CANDIDATE_APK_SOURCE')
 table,scan=historical.rich(path,digest);need(table==replay['table'],'CURRENT08_EXACT86_COLD_STATE')
 return {'format':'aeris-current08-cold-reconciliation','version':1,'status':'CURRENT86_OPEN_QUARANTINED_NOT_AUTHORITY','candidateSHA256':source_candidate,'TARSHA256':digest,'anchorTARSHA256':RAW_SHA,'registryHead':HEAD,'pendingTransactions':0,'registryProof':{**replay['registryProof'],'sourceCandidateSHA256':source_candidate,'nativeTARSHA256':digest},'tarTransportProfile':scan['transportProfile'],'fileTableSHA256':sha(encoded(table)),'fileCount':86,'directoryCount':9,'closedUnused':replay['closedUnused'],'quarantine':v['quarantine'],'authorityRestorable':False,'flightAcceptance':False,'continuousFilesystemAntiRollbackClaim':False}

def forensic_prior(manifest):
 from .forensic_h13 import verify_capture
 from .sdk_shutdown05 import normal_close
 v=source_replay()['asset'];repo=repository();root=repo/'evidence/betarc01/m1105';reportpath=root/v['forensic']['report'];report=decode(reportpath.read_bytes());oldmanifest=decode((repo/'evidence/nativejournal17/candidates'/v['observedCandidateSHA256']/'candidate.json').read_bytes());api=root/'sessions'/v['forensic']['run']/'android-api';c,boot,_=original_command(api,report['samples'][-1]['commandRefs']['boot'],['cat','/proc/sys/kernel/random/boot_id']);adb=decode(read_ref(api,c['argvRef']))[0];owner=SimpleNamespace(root=root,digest=v['observedCandidateSHA256'],manifest=oldmanifest,case={'device':SimpleNamespace(root=api,adb=adb)})
 verify_capture(owner,{'forensicOnlyH10':report},current08_historical=True)
 need(report['rootPrivateBackup']['sha256']==RAW_SHA and report['rootPrivateBackup']['bytes']==259584 and manifest['native']['APK_SHA256']==v['APKSHA256']and manifest['native']['sourceSHA256']==v['nativeSourceSHA256'],'CURRENT08_FORENSIC_SAME_RAW_AND_APK')
 proc=decode((root/'diagnostics/guardian-process/close.json').read_bytes());normal_close(root,proc,v['observedCandidateSHA256'],oldmanifest);terminal=decode((root/'reports/owner-terminal.json').read_bytes());need(terminal.get('status')=='FORENSIC_CAPTURE_CLOSED_AWAITING_INDEPENDENT_SEMANTICS_NOT_QUALIFICATION_NOT_G1'and all(terminal.get(k)is False for k in('SDKQualificationClaimed','G1AcceptanceClaimed','registrySemanticsChecked','flightAcceptance','authorityRestorable')),'CURRENT08_FORENSIC_NOT_QUALIFICATION')
 return {'scope':'CURRENT_FORENSIC_M1105_NORMAL_RAW_ANCHOR_NOT_QUALIFICATION','slot':'m1105','candidateSHA256':v['observedCandidateSHA256'],'reportSHA256':sha(reportpath.read_bytes()),'kernelBootUUID':boot.decode().strip(),'baseAPK':report['baseAPK'],'report':report,'qualification':False}

# Selected G1 conservation uses the same original public workspace joins and
# exactly the selected fresh CLOSED producers, never the pre-existing OPEN.
def verify_progress(owner,case,export,stage,*,selected_closed=(),replay=source_replay,expected_slot=None,state_version='08'):
 from .product_native09 import verify_originals
 if expected_slot is None:
  from .release_plan_h13 import slot
  expected_slot=slot('native-gate')
 need(stage in('migration','first-close','final-close')and owner.root.name==expected_slot,'CURRENT08_G1_SCOPE');a=replay();before=a['table'];table,scan=historical.rich(export['path'],export['sha256'])
 if stage=='migration':need(table==before,'CURRENT08_BEFORE_ACTIVITY_EXACT_ANCHOR');return {'unchangedAnchor':True,'quarantine':a['quarantine'],'authorityRestorable':False}
 root=case['device'].root;verify_originals(root,owner.manifest);rows=read_receipts(root,'request');need(1<=len(rows)<=240,'CURRENT08_BOUNDED_G1_STATUS');by={};expected=set()
 with tarfile.open(name=export['path'],mode='r:')as t:
  for row in rows:
   raw=read_ref(root,row['snapshotRef']);s=decode(raw);n='files/product-observations01/status-'+row['requestNonce']+'.json';need(t.extractfile(n).read()==raw,'CURRENT08_G1_EXACT_STATUS_BYTES');expected.add(n);by[s['input']['journal']['generation']]=s
  for g,s in by.items():
   need(g not in a['asset']['state']['directGenerations'],'CURRENT08_FRESH_NOT_PRIOR');n='files/product-input01/'+g+'.aj02';historical._closed_unused(s,t.extractfile(n).read());expected.add(n)
 need(len(by)==(1 if stage=='first-close'else 2)and set(selected_closed)==set(by),'CURRENT08_ONLY_FRESH_SELECTED_CLOSED')
 for n,row in before['files'].items():
  if n in(INDEX,'files/betasim-workspace01/HEAD'):need(n in table['files']and all(table['files'][n][k]==row[k]for k in('mode','uid','gid')),'CURRENT08_MUTABLE_HEAD_METADATA')
  else:need(table['files'].get(n)==row,'CURRENT08_ALL_PRIOR_FILES_PRESERVED:'+n)
 need(table['directories']==before['directories']and scan['inputOriginals'][INDEX].startswith(a['scan']['inputOriginals'][INDEX]),'CURRENT08_DIRECTORY_AND_REGISTRY_PREFIX')
 workspace=conserved_workspace17(case['continuationColdBackupH11']['path'],export['path'],case['firstNative17']['savedWorkspace']);current=workspace17(export['path']);old=workspace17(repository()/a['asset']['raw']['path']);expected|=set(current['rows'])-set(old['rows']);additions=set(table['files'])-set(before['files']);need(additions==expected,'CURRENT08_EXACT_G1_ADDITIONS')
 for n in additions:need(all(table['files'][n][k]==v for k,v in {'mode':0o600,'uid':10141,'gid':10141}.items()),'CURRENT08_NEW_FILE_METADATA')
 return {'format':f'aeris-current{state_version}-g1-conservation','stage':stage,f'original{len(before["files"])}FilesConserved':True,'selectedClosedGenerations':sorted(by),'quarantine':a['quarantine'],'workspace':workspace,'authorityRestorable':False,'flightAcceptance':False}
