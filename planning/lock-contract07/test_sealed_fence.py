"""Two real Python processes and six actual OS locks. Fixtures have no flight authority."""
import copy,json,os,subprocess,sys,tempfile
from pathlib import Path
from contextlib import ExitStack
from unittest.mock import patch
from sealed_selection import AREA,REPO,selection

def injected(stack,fixture):
 from aeris_runtime import failed_owner as owner,handoff_registry as registry,paths
 from aeris_runtime.fence_component import observe_lock
 root=Path(fixture);p=copy.deepcopy(owner.proof());p.update(ledgerPath='evidence/betarc01/mock07/metadata-budget/metadata-ledger.json',slot='mock07',prefix='mock07')
 plan=copy.deepcopy(owner.current_plan());plan['metadataRoot']='evidence/betarc01/release-runtime-mock07';plan['steps'][0]['slot']='mock07'
 locks=[root/'source'/('lock'+str(i))for i in range(4)];asset={'locks':[observe_lock(p)for p in locks]}
 stack.enter_context(patch.object(owner,'proof',lambda:p));stack.enter_context(patch.object(owner,'current_plan',lambda:plan))
 stack.enter_context(patch.object(registry,'_asset',lambda:(asset,'f'*64)));stack.enter_context(patch.object(paths,'repository',lambda:root))
 return owner

def worker(case,fixture):
 with ExitStack()as stack:
  stack.enter_context(selection())
  owner=injected(stack,fixture)if fixture else None
  if case=='invalid-proof':
   plan=owner.current_plan();plan['metadataRoot']='evidence/betarc01/foreign-root';stack.enter_context(patch.object(owner,'current_plan',lambda:plan))
  from aeris_runtime.runtime_zip import checked_inherited_fence
  from aeris_runtime.failed_owner import fence_contract
  try:
   fence=checked_inherited_fence();contract=fence_contract();fence.check_ingress()
   if case=='busy-lock':
    from aeris_runtime.fence_component import SupervisorFence
    SupervisorFence.acquire(*(r['path']for r in contract['locks']),expected=contract['locks'])
   result={'accepted':True,'parentPID':os.getppid(),'childPID':os.getpid(),'lockCount':len(contract['locks']),'contract':contract,'actorAuthority':False};fence.close()
  except Exception as error:result={'accepted':False,'parentPID':os.getppid(),'childPID':os.getpid(),'error':type(error).__name__+':'+str(error),'actorAuthority':False}
  print(json.dumps(result,sort_keys=True))

def launch(case,fixture=None):
 with ExitStack()as stack:
  stack.enter_context(selection())
  owner=injected(stack,fixture)if fixture else __import__('aeris_runtime.failed_owner',fromlist=['fence_contract'])
  from aeris_runtime.fence_component import SupervisorFence,observe_lock,ENV_KEY
  contract=owner.fence_contract();records=contract['locks']
  if case=='stale-pair':
   records=records[:4]+[observe_lock(Path(fixture)/'old'/str(i))for i in range(2)]
  fence=SupervisorFence.acquire(*(r['path']for r in records),expected=records);stack.callback(fence.close)
  kw=fence.spawn_kwargs();desc=json.loads(kw['env'][ENV_KEY])
  if case=='wrong-parent':desc['supervisorPID']+=1
  if case=='wrong-order':
   for k in('locks','lockFDs'):desc[k][0],desc[k][1]=desc[k][1],desc[k][0]
  if case=='missing-fd':kw['pass_fds']=kw['pass_fds'][1:]
  if case=='replaced-inode':
   target=Path(records[-1]['path']);replacement=target.with_suffix('.replacement');replacement.write_bytes(b'');os.replace(replacement,target)
  if case=='supervisor-eof':fence.close_signal()
  kw['env'][ENV_KEY]=json.dumps(desc)
  p=subprocess.run([sys.executable,'-B',str(Path(__file__).resolve()),'--worker',case,str(fixture or '')],cwd=REPO,capture_output=True,timeout=25,**kw)
  folder=AREA/'sealed-fence-evidence'/case;folder.mkdir(parents=True,exist_ok=False)
  (folder/'stdout').write_bytes(p.stdout);(folder/'stderr').write_bytes(p.stderr);assert p.returncode==0,p.stderr.decode()
  result=json.loads(p.stdout);assert result['accepted']==(case in('real-six-locks','fixture-six-locks')),result
  if result['accepted']:assert result['contract']==contract and result['parentPID']==os.getpid()and result['childPID']!=os.getpid()
  return {'case':case,'pass':True,'result':result,'provenance':'REAL_PROTECTED_LOCKS_UNSEALED_SOURCE_NO_AUTHORITY'if fixture is None else 'REAL_OS_FIXTURE_WITH_EXPLICIT_MOCK_PROOF_AND_ASSET'}

if __name__=='__main__':
 if len(sys.argv)>1 and sys.argv[1]=='--worker':worker(sys.argv[2],sys.argv[3]);raise SystemExit
 results=[launch('real-six-locks')]
 for case in('fixture-six-locks','stale-pair','wrong-parent','wrong-order','missing-fd','replaced-inode','supervisor-eof','invalid-proof','busy-lock'):
  with tempfile.TemporaryDirectory(prefix='.lock07-',dir=AREA)as tmp:
   root=Path(tmp)
   paths=[root/'source'/('lock'+str(i))for i in range(4)]+[root/'evidence/betarc01/mock07/metadata-budget/metadata-ledger.lock',root/'evidence/betarc01/release-runtime-mock07/lock',*[root/'old'/str(i)for i in range(2)]]
   for p in paths:p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b'')
   results.append(launch(case,root))
 report={'status':'PASS','caseCount':len(results),'twoRealProcesses':True,'realProcessParentPID':os.getpid(),'actorAuthority':False,'cases':results}
 (AREA/'sealed-fence.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n');print(json.dumps({'status':'PASS','cases':len(results)}))
