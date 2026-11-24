"""Replay the exact changed-state observation, not an acceptance or resume authority.

m801 is a fresh observation anchor. Historical g105 remains FAIL, and the final
head was not independently ACKed before that failure. The immutable input map
is selected with the candidate; no caller may supply alternate source receipts.
"""
from pathlib import Path
import hashlib,json,re,tarfile

MAGIC=b'AERIS_INPUT_JOURNAL_V2\n'
INDEX='files/product-input-registry17/highwater.aj17'
M801='evidence/betarc01/m801/sessions/beta-rc01-forensic-capture01/native-restart-metadata.tar'
G105='evidence/betarc01/g105/sessions/beta-rc01-native01'
CURRENT_HEAD='24ea17accae28334715d452d025ec7dbac51f7bf426de69ea1d549fe310b9588'
M801_SHA='3e08bb8f8c23296c5ef6f6f576523b5b293f9d857478c3463cf1fdcfe7adfceb'

def need(value,code):
 if not value:raise ValueError('H11_CONTINUATION_'+code)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def canonical(value):return json.dumps(value,sort_keys=True,separators=(',',':')).encode()+b'\n'
def decode(raw):
 def unique(items):
  d={}
  for k,v in items:need(k not in d,'DUPLICATE_JSON_KEY');d[k]=v
  return d
 return json.loads(raw,object_pairs_hook=unique,parse_constant=lambda _ :(_ for _ in()).throw(ValueError('H11_NONFINITE')))

def asset():
 from aeris_runtime.paths import PACKAGE_ROOT,repository
 v=decode((PACKAGE_ROOT/'assets/continuation-m801-originals.json').read_bytes())
 need(v.get('format')=='aeris-h11-evolved-native-originals'and type(v.get('version'))is int and v['version']==1,'SELECTED_ASSET_SCHEMA')
 need(v.get('raw')=={'path':M801,'bytes':250880,'sha256':M801_SHA}and v.get('registryHead')==CURRENT_HEAD,'FIXED_RAW_OBSERVATION_ANCHOR')
 pins=v.get('inputs');need(type(pins)is dict and 20<=len(pins)<=80,'FINITE_ORIGINAL_INPUTS')
 for name,row in pins.items():
  need(type(name)is str and not Path(name).is_absolute()and'..'not in Path(name).parts and'\\'not in name,'ORIGINAL_INPUT_PATH')
  p=repository()/name;need(p.is_file()and not any(q.is_symlink()for q in[p,*p.parents])and type(row)is dict and set(row)=={'bytes','sha256'}and p.stat().st_size==row['bytes']and row['bytes']<=2**20 and sha(p.read_bytes())==row['sha256'],'ORIGINAL_INPUT_SHA:'+name)
 state=v.get('state');need(type(state)is dict and state.get('format')=='aeris-h11-native-continuation-state'and state.get('version')==1 and state.get('anchorRawSHA256')==M801_SHA and state.get('registryHead')==CURRENT_HEAD and type(state.get('lifetimeGenerations'))is int and type(state.get('archivedGenerations'))is int and state['lifetimeGenerations']==state['archivedGenerations']+len(state.get('directGenerations',[]))and state.get('inputRecords')==0 and state.get('newCaseMaximumGenerations')==2 and state.get('authorityRestorable')is False,'STATE_BOUNDARY_SCHEMA')
 direct=sorted(n.rsplit('/',1)[1][:-5]for n in v['table']['files']if re.fullmatch(r'files/product-input01/[a-f0-9]{32}[.]aj02',n));archived=[n for n in v['table']['files']if re.fullmatch(r'files/product-input-archives17/[a-f0-9]{64}/[a-f0-9]{32}[.]aj02',n)];need(direct==sorted(state['directGenerations'])and len(archived)==state['archivedGenerations']and len(v['table']['files'])==83 and len(v['table']['directories'])==9,'STATE_TABLE_COUNTS')
 return v

def state_descriptor():
 from aeris_runtime.paths import PACKAGE_ROOT
 raw=(PACKAGE_ROOT/'assets/continuation-m801-originals.json').read_bytes();v=asset();return {'format':'aeris-h11-source-bound-state-reference','version':1,'assetSourcePath':'aeris_runtime/assets/continuation-m801-originals.json','assetSHA256':sha(raw),'state':v['state']}

def rich(path,digest):
 from planning.betarc01.tar_profile_h7.reader import native_tar
 scan=native_tar(path,digest,allow_empty_active=True);files={};dirs={}
 with tarfile.open(path,'r:')as t:
  for m in t:
   n=m.name.rstrip('/');row={'mode':m.mode,'uid':m.uid,'gid':m.gid}
   if m.isdir():dirs[n]=row
   else:files[n]={**row,'bytes':m.size,'sha256':sha(t.extractfile(m).read())}
 return {'files':files,'directories':dirs},scan

def source_replay():
 """Read-only replay of original G103/G105 and m801, independent of QA JSON."""
 from aeris_runtime.paths import repository
 from aeris_runtime.reconcile_h7 import originals,reconcile as initial_apply
 from aeris_runtime.product_native09 import verify_originals,decode_aj02
 from aeris_runtime.once_reader import read_receipts,read_ref
 from planning.betarc01.tar_profile_h7.archive import verify_storage
 v=asset();repo=repository();p=repo/M801;table,scan=rich(p,M801_SHA)
 need(table==v['table']and len(table['files'])==83 and len(table['directories'])==9,'EXACT83FILE9DIR_CURRENT_ANCHOR')
 old=repo/G105/'native-restart-metadata.tar';old_sha=v['inputs'][str(old.relative_to(repo))]['sha256'];origin=originals()
 initial=initial_apply(old,old_sha,source_candidate=v['g105CandidateSHA256'],native_apk_sha=v['APKSHA256'],native_source_sha=v['nativeSourceSHA256'])
 before,_=rich(old,old_sha);old_index=None
 with tarfile.open(old,'r:')as t:old_index=t.extractfile(INDEX).read()
 new_index=scan['inputOriginals'][INDEX]
 need(new_index.startswith(old_index)and sha(new_index)==v['registrySHA256']and len(new_index.splitlines())==13,'REGISTRY12_ROWS_AND_EXACT_G103_PREFIX')
 for name,row in before['files'].items():
  if name!=INDEX:need(table['files'].get(name)==row,'PRIOR_FILE_BYTES_MODE_UID_GID:'+name)
  else:need(all(table['files'][name][k]==row[k]for k in('mode','uid','gid')),'REGISTRY_MODE_UID_GID')
 need(table['directories']==before['directories'],'ALL_PRIOR_DIRECTORY_METADATA')
 need(set(table['files'])-set(before['files'])==set(v['additionalFiles'])and len(v['additionalFiles'])==8,'EXACT8_G105_ADDITIONS')
 manifest=decode((repo/v['g105CandidatePath']).read_bytes());need(sha(canonical(manifest).rstrip(b'\n'))==v['g105CandidateSHA256'],'ORIGINAL_G105_CANDIDATE')
 root=repo/G105/'android-api';observations=verify_originals(root,manifest);rows=read_receipts(root,'request');need(len(rows)==6 and observations['count']==6,'SIX_ORIGINAL_G105_STATUS_JOINS')
 snapshots=[decode(read_ref(root,r['snapshotRef']))for r in rows];generations=[]
 with tarfile.open(p,'r:')as t:cold_dtos={n:t.extractfile(n).read()for n in table['files']if n.startswith('files/product-observations01/status-')and n in v['additionalFiles']}
 for ordinal,(row,snapshot)in enumerate(zip(rows,snapshots)):
  name='files/product-observations01/status-'+row['requestNonce']+'.json';raw=read_ref(root,row['snapshotRef']);need(cold_dtos.get(name)==raw,'COLD_DTO_EQUALS_ORIGINAL_STATUS:'+name)
 for end in(snapshots[2],snapshots[5]):
  inp=end['input'];j=inp['journal'];g=j['generation'];raw=scan['inputOriginals'].get('files/product-input01/'+g+'.aj02')
  need(type(raw)is bytes and raw==MAGIC and inp['sequence']==0 and inp['closed']is True and inp['configured']is False and inp['failed']is False and inp['pending']is False,'SOURCE_CLOSED_UNUSED_NATIVE')
  need(inp.get('closeRequested')is True and inp.get('workerTerminated')is True and inp.get('ioReservations')==0 and inp.get('terminalReleaseUnknown')is None,'SOURCE_TERMINAL_WORKER_AND_NO_UNKNOWN_RELEASE')
  proof=decode_aj02(raw,inp['producerKeyId'],snapshot_journal=j,require_closed=True);need(proof['sequence']==0 and proof['signedEnvelopeCount']==0 and proof['unresolvedIntentSequence']is None,'GENUINE_ZERO_INPUT_JOURNAL')
  generations.append({'generation':g,'keyId':inp['producerKeyId'],'processEpoch':end['processEpoch'],'pid':end['pid'],'requestNonce':end['requestNonce'],'bytes':len(raw),'sha256':sha(raw),'sourceClosedStatusBound':True,'disposition':'UNUSED'})
 need(sorted(g['generation']for g in generations)==sorted(v['state']['directGenerations']),'SHARED_STATE_EXACT_CURRENT_GENERATIONS')
 need(len({g['generation']for g in generations})==2 and len({g['keyId']for g in generations})==2 and len({g['processEpoch']for g in generations})==2,'TWO_REAL_DISTINCT_NATIVE_PRODUCERS')
 first=repo/G105/'native-journal17-after-first-close.tar';first_sha=v['inputs'][str(first.relative_to(repo))]['sha256'];_,first_scan=rich(first,first_sha);need(new_index.startswith(first_scan['inputOriginals'][INDEX]),'EXACT_G105_FIRST_CLOSE_PREFIX')
 receiver=repo/'evidence/betarc01/g103/reports/native17-receiver-original.json';raw=receiver.read_bytes();ref={'path':str(receiver),'bytes':len(raw),'sha256':sha(raw)}
 proof=verify_storage(p,M801_SHA,CURRENT_HEAD,source_candidate=v['g105CandidateSHA256'],archive_receivers=[ref],approved_sources=[],node='NOT_CALLED_UNUSED_ONLY',require_selected_closed=[g['generation']for g in generations])
 need(proof['registryHead']==CURRENT_HEAD and proof['pendingTransactions']==0 and proof['activeJournals']==len(v['state']['directGenerations'])and proof['archivedJournals']==v['state']['archivedGenerations'],'COMPLETE_CHANGED_INDEX_COUNTS')
 need(proof['counters']=={'reservedGenerations':v['state']['lifetimeGenerations'],'committedGenerations':v['state']['lifetimeGenerations'],'reservedRecords':0,'committedRecords':0,'reservedArchives':1,'committedArchives':1,'reservedRequests':1,'committedReceipts':1},'EXACT_LIFETIME_COUNTERS_NO_RESET')
 return {'asset':v,'table':table,'scan':scan,'origin':origin,'registryProof':proof,'closedUnused':generations,'observationProof':observations,'archiveReceiver':ref,'historicalInitialReconciliation':initial}

def reconcile(path,digest,*,source_candidate,native_apk_sha,native_source_sha):
 """Current cold bytes must equal the evolved observation, not the old75 state."""
 replay=source_replay();v=replay['asset'];need(type(source_candidate)is str and re.fullmatch('[a-f0-9]{64}',source_candidate)is not None,'CURRENT_SOURCE_CANDIDATE_ID')
 need(native_apk_sha==v['APKSHA256']and native_source_sha==v['nativeSourceSHA256'],'SAME_INSTALLED_APK_NATIVE_SOURCE')
 current,scan=rich(path,digest);need(current==replay['table'],'CURRENT_COMPLETE83FILE_TABLE_EQUALS_ANCHOR')
 # Tar transport headers can differ between root/run-as exports. Full logical
 # contents and UID/GID/mode are exact; the source raw is never overwritten.
 proof={**replay['registryProof'],'sourceCandidateSHA256':source_candidate,'nativeTARSHA256':digest,'externalHostAnchorVerified':True,'anchorSemantics':'FRESH_M801_OBSERVATION_NOT_PREEXISTING_G105_FINAL_ACK'}
 return {'format':'aeris-h11-evolved-state-cold-reconciliation','version':1,'status':'CURRENT_COLD_CHANGED_STATE_REPLAYED_NO_AUTHORITY','candidateSHA256':source_candidate,'TARSHA256':digest,'anchorTARSHA256':M801_SHA,'registryHead':CURRENT_HEAD,'pendingTransactions':0,'registryProof':proof,'tarTransportProfile':scan['transportProfile'],'fileTableSHA256':sha(canonical(current)),'fileCount':83,'directoryCount':9,'closedUnused':replay['closedUnused'],'allOriginalBytesModeUIDGIDConserved':True,'authorityRestorable':False,'flightAcceptance':False,'historicalG105Accepted':False,'continuousFilesystemAntiRollbackClaim':False}

def _closed_unused(snapshot,raw):
 from aeris_runtime.product_native09 import decode_aj02
 inp=snapshot['input'];j=inp['journal'];need(raw==MAGIC and inp.get('sequence')==0 and inp.get('configured')is False and inp.get('closed')is True and inp.get('failed')is False and inp.get('pending')is False and inp.get('closeRequested')is True and inp.get('workerTerminated')is True and inp.get('ioReservations')==0 and inp.get('terminalReleaseUnknown')is None,'EXACT_SOURCE_CLOSED_UNUSED_ZERO_INPUT')
 p=decode_aj02(raw,inp['producerKeyId'],snapshot_journal=j,require_closed=True);need(p['signedEnvelopeCount']==0 and p['unresolvedIntentSequence']is None,'ZERO_SIGNED_INPUT_AND_NO_UNKNOWN_OUTCOME');return p

def verify_progress(owner,case,export,stage,*,selected_closed=()):
 """Exact declared G1 additions around a complete immutable 83-file anchor."""
 from aeris_runtime.once_reader import read_receipts,read_ref
 from aeris_runtime.product_native09 import verify_originals
 from aeris_runtime.native17 import workspace17,conserved_workspace17
 need(stage in('migration','first-close','final-close')and owner.root.name==__import__('aeris_runtime.release_plan_h13',fromlist=['slot']).slot('native-gate'),'EXACT_G1_STAGE_SCOPE')
 anchor=source_replay();before=anchor['table'];table,scan=rich(export['path'],export['sha256'])
 if stage=='migration':
  need(table==before,'G1_BEFORE_ACTIVITY_EXACT83FILE_STATE');return {'unchangedAnchor':True,'authorityRestorable':False}
 root=case['device'].root;verify_originals(root,owner.manifest);rows=read_receipts(root,'request');need(1<=len(rows)<=240,'G1_EXACT_BOUNDED_STATUS_REQUESTS')
 snapshots=[decode(read_ref(root,r['snapshotRef']))for r in rows];by_generation={};expected=set();contents={}
 with tarfile.open(export['path'],'r:')as t:
  for row,s in zip(rows,snapshots):
   name='files/product-observations01/status-'+row['requestNonce']+'.json';raw=read_ref(root,row['snapshotRef']);need(t.extractfile(name).read()==raw,'G1_IMMUTABLE_STATUS_BYTES');expected.add(name);by_generation[s['input']['journal']['generation']]=s
  for g,s in by_generation.items():
   name='files/product-input01/'+g+'.aj02';raw=t.extractfile(name).read();_closed_unused(s,raw);expected.add(name)
 need(len(by_generation)==(1 if stage=='first-close'else 2)and set(selected_closed)==set(by_generation),'G1_ALL_CURRENT_SOURCE_CLOSED_GENERATIONS')
 for name,row in before['files'].items():
  if name in(INDEX,'files/betasim-workspace01/HEAD'):
   need(name in table['files']and all(table['files'][name][k]==row[k]for k in('mode','uid','gid')),'G1_MUTABLE_HEAD_METADATA')
  else:need(table['files'].get(name)==row,'G1_ALL83_PRIOR_PRIVATE_ORIGINALS:'+name)
 need(table['directories']==before['directories'],'G1_DIRECTORIES_UNCHANGED_MODE_UID_GID')
 need(scan['inputOriginals'][INDEX].startswith(anchor['scan']['inputOriginals'][INDEX]),'G1_REGISTRY_APPEND_ONLY_M801_PREFIX')
 workspace=conserved_workspace17(case['continuationColdBackupH11']['path'],export['path'],case['firstNative17']['savedWorkspace'])
 current_workspace=workspace17(export['path']);old_workspace=workspace17(__import__('aeris_runtime.paths',fromlist=['repository']).repository()/M801)
 expected|=set(current_workspace['rows'])-set(old_workspace['rows'])
 additions=set(table['files'])-set(before['files']);need(additions==expected,'G1_EXACT_DECLARED_NEW_STATUS_JOURNAL_WORKSPACE_FILES')
 for name in additions:need(all(table['files'][name][k]==v for k,v in {'mode':0o600,'uid':10141,'gid':10141}.items()),'G1_NEW_FILE_SOURCE_METADATA')
 return {'format':'aeris-h11-current-generation-conservation','stage':stage,'original83FilesConserved':True,'newFiles':len(additions),'selectedClosedGenerations':sorted(by_generation),'workspace':workspace,'authorityRestorable':False,'flightAcceptance':False}
