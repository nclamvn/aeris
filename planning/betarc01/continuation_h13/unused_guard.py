"""Exact Root-approved CLOSED/UNUSED maintenance boundary, never automatic archive.

Overall g105 FAIL is retained. Source-closed zero-input generations may be
conserved by explicit maintenance only after fresh G1 and independent Root
acceptance, complete current cold equality and original source replay.
"""
from pathlib import Path
from aeris_runtime.release_plan_h13 import slot,role,case_root
from .anchor import need,sha,decode,canonical,rich,source_replay,_closed_unused,INDEX,MAGIC

def ref_read(ref,repo,*,maximum=2**20):
 need(type(ref)is dict and set(ref)=={'path','bytes','sha256'},'UNUSED_CAPSULE_REF_SCHEMA');p=Path(ref['path']).absolute();need(p.is_relative_to(repo/'evidence/betarc01')and not any(q.is_symlink()for q in[p,*p.parents])and p.is_file()and p.stat().st_nlink==1 and type(ref['bytes'])is int and 0<ref['bytes']<=maximum and p.stat().st_size==ref['bytes'],'UNUSED_CAPSULE_REF_SCOPE');raw=p.read_bytes();need(sha(raw)==ref['sha256'],'UNUSED_CAPSULE_REF_SHA');return p,raw

def verify(owner,case,backup,storage):
 from aeris_runtime.once_reader import read_receipts,read_ref
 from aeris_runtime.product_native09 import verify_originals
 need(owner.root.name==slot('unused-maintenance')and case.get('unusedCapsuleH11')is not None,'EXPLICIT_UNUSED_MAINTENANCE_SLOT')
 path,digest=case['unusedCapsuleH11'];p=Path(path).absolute();need(p.is_relative_to(owner.repo/'evidence/betarc01')and p.is_file()and p.stat().st_size<=32768 and not any(q.is_symlink()for q in[p,*p.parents]),'ROOT_UNUSED_CAPSULE_SCOPE');raw=p.read_bytes();need(0<len(raw)<=32768 and sha(raw)==digest,'ROOT_EXACT_UNUSED_CAPSULE_DIGEST')
 cap=decode(raw);need(cap.get('format')=='aeris-h13-root-unused-maintenance-acceptance'and cap.get('version')==1 and cap.get('status')=='ROOT_VERIFIED_ALL_CURRENT_DIRECT_CLOSED_UNUSED_NOT_FLIGHT'and cap.get('candidateSHA256')==owner.digest and cap.get('sourceG1Slot')==slot('native-gate')and cap.get('authorityRestorable')is False and cap.get('historicalG105Accepted')is False,'ROOT_UNUSED_ACCEPTANCE_SCOPE')
 refs=cap.get('originalEvidence');roles={'g1Acceptance','g1Terminal','g1CaseClosure','g1GuardianClosure','g1SDKClosure','g1ClosedNative'};need(type(refs)is dict and set(refs)==roles,'ROOT_UNUSED_EXACT_ORIGINAL_ROLES')
 values={k:ref_read(r,owner.repo,maximum=64*2**20 if k=='g1ClosedNative'else 32768)for k,r in refs.items()}
 root=case_root('native-gate');need(values['g1Terminal'][0]==root/'reports/owner-terminal.json'and values['g1CaseClosure'][0]==root/'reports/native17-case-closure.json'and values['g1GuardianClosure'][0]==root/'guardian/closure.json'and values['g1SDKClosure'][0]==root/'diagnostics/guardian-process/close.json'and values['g1ClosedNative'][0]==root/'sessions'/role('native-gate')['run']/'native-closed.tar','G1_ORIGINAL_SCOPE_PATHS')
 accepted=decode(values['g1Acceptance'][1]);need(accepted.get('format')=='aeris-h13-root-native-gate-acceptance'and accepted.get('version')==1 and accepted.get('status')=='ROOT_COLD_G1_ACCEPTED_NO_FLIGHT'and accepted.get('slot')==slot('native-gate')and accepted.get('candidateSHA256')==owner.digest and accepted.get('authorityRestorable')is False and accepted.get('flightAcceptance')is False and accepted.get('closedNativeTARSHA256')==refs['g1ClosedNative']['sha256'],'G1_REAL_INDEPENDENT_ACCEPTANCE_REQUIRED')
 terminal=decode(values['g1Terminal'][1]);need(terminal.get('status')=='NATIVE_ONLY_CLOSED_AWAITING_INDEPENDENT_ACCEPTANCE'and terminal.get('candidateSHA256')==owner.digest and terminal.get('primaryFailure')is None and terminal.get('normalNativeClosureClaimed')is True and terminal.get('APStarted')is False,'G1_NORMAL_NATIVE_TERMINAL')
 closure=decode(values['g1CaseClosure'][1]);writer=closure.get('writer')or{};need(closure.get('status')=='NATIVE_ONLY_MANAGED_CLOSED_AWAITING_INDEPENDENT_ACCEPTANCE'and closure.get('APStarted')is False and writer.get('closed')is True and writer.get('failure')is None and writer.get('observerFailure')is None and writer.get('allRoleThreadsStopped')is True and writer.get('threadStopped')is True,'G1_ACTUAL_NORMAL_WRITER_CLOSURE')
 guardian=decode(values['g1GuardianClosure'][1]);sdk=decode(values['g1SDKClosure'][1]);need(type(guardian.get('exit'))is int and guardian['exit']==0 and guardian.get('failure')is None and guardian.get('exceptionalPhysicalDisposal')is False and guardian.get('durablyDrained')is True and guardian.get('cleanupNotes')==[]and all(q.get('captureComplete')is True and q.get('failure')is None for q in guardian['outputCapture'].values()),'G1_GUARDIAN_NORMAL_CLOSURE')
 need(sdk.get('format')=='aeris-diagnostic-child-close'and type(sdk.get('exit'))is int and sdk['exit']==0 and sdk.get('failure')is None and type(sdk.get('pid'))is int and sdk['pid']>0 and all(sdk.get('capture',{}).get(k,{}).get('captureComplete')is True and sdk['capture'][k].get('failure')is None for k in('stdout','stderr')),'G1_SDK_PROCESS_CLOSURE')
 g1tar=values['g1ClosedNative'][0];g1table,g1scan=rich(g1tar,refs['g1ClosedNative']['sha256']);table,scan=rich(backup['path'],backup['sha256']);need(table==g1table and scan['inputOriginals']==g1scan['inputOriginals'],'NEW_COLD_EXACT_G1_COMPLETE_STATE')
 replay=source_replay();state=replay['asset']['state'];added=role('native-gate')['newGenerations'];expectedActive=len(state['directGenerations'])+added;expectedLifetime=state['lifetimeGenerations']+added;api=g1tar.parent/'android-api';observed=verify_originals(api,owner.manifest);rows=read_receipts(api,'request');need(observed['count']==len(rows)and 2<=len(rows)<=240,'FRESH_G1_ORIGINAL_BOUNDED_STATUS');snapshots=[decode(read_ref(api,r['snapshotRef']))for r in rows];last_by_generation={}
 for s in snapshots:last_by_generation[s['input']['journal']['generation']]=s
 need(len(last_by_generation)==added,'FRESH_G1_EXACT_TWO_SOURCE_GENERATIONS');closed=[]
 for s in last_by_generation.values():
  g=s['input']['journal']['generation'];raw=scan['inputOriginals'].get('files/product-input01/'+g+'.aj02');_closed_unused(s,raw);closed.append(g)
 prior=[q['generation']for q in replay['closedUnused']];need(len(set(prior+closed))==expectedActive,'FOUR_DISTINCT_REAL_CURRENT_UNUSED_GENERATIONS')
 actual=set(scan['journals']);need(actual==set(prior+closed),'EXACT_CURRENT_DIRECT_UNUSED_SET')
 need(storage['activeJournals']==expectedActive and storage['archivedJournals']==state['archivedGenerations'] and storage['pendingTransactions']==0 and storage['counters']['committedGenerations']==expectedLifetime and storage['counters']['reservedGenerations']==expectedLifetime and storage['counters']['committedRecords']==storage['counters']['reservedRecords']==0 and cap.get('registryHead')==storage['registryHead'],'EXACT_CURRENT_STORAGE_COUNTERS_HEAD')
 need(cap.get('closedNativeTableSHA256')==sha(canonical(g1table))and cap.get('generations')==sorted(actual),'ROOT_APPROVAL_EXACT_BYTES_GENERATIONS')
 return {'format':'aeris-h11-source-replayed-unused-maintenance-authorization','version':1,'capsuleSHA256':digest,'priorG105HistoricalOutcome':'FAIL_PRESERVED','freshG1AcceptedByRoot':True,'currentExactColdFileCount':len(table['files']),'generations':sorted(actual),'allOriginalSTATUSAndZeroInputJournalsVerified':True,'authorityRestorable':False,'flightAcceptance':False}
