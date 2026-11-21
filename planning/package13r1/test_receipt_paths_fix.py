from pathlib import Path
import hashlib,json
from receipt_paths_fix import HERE,REPO,receipt_paths
A=Path(__file__).resolve().parent;lock=json.loads((A/'release-lock.json').read_text());PIN=lock['candidateSHA256']
refs=[]
for role,slot,seconds in lock['roles']:
 host,auth=receipt_paths(HERE/'polygon-capsule.zip',PIN,role)
 assert host.name=='shortqual12-'+role+'-host01.json'and auth.name=='shortqual12-'+role+'-authorization01.json'
 refs.append({'role':role,'slot':slot,'host':str(host.relative_to(REPO)),'authorization':str(auth.relative_to(REPO)),'pass':True})
for role,digest in [('corridor',PIN),('integrated',PIN),('fresh-install','0'*64)]:
 try:receipt_paths(HERE/'polygon-capsule.zip',digest,role)
 except ValueError as error:refs.append({'role':role,'digestChanged':digest!=PIN,'refused':str(error),'pass':True})
 else:raise AssertionError('UNSAFE_RECEIVER_BINDING_ACCEPTED')
# Original source publication is read only and remains tied to the old, gone PID.
actual={}
for kind in('host','authorization'):
 p=REPO/'evidence/betarc01/reports'/('shortqual12-fresh-install-'+kind+'01.json');raw=p.read_bytes();actual[kind]={'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw)}
(A/'receipt-path-fix-mock.json').write_text(json.dumps({'status':'PASS_PREPARED_NOT_RUNTIME_INTEGRATED','cases':refs,'originalReceipts':actual,'actorAuthorityGranted':False,'oldReceiptReusedForExecution':False,'retryPerformed':False},sort_keys=True,indent=2)+'\n')
# Draft only, cannot run in place of the pinned failed supervisor.
old=(REPO/lock['supervisor']['path']).read_text();needle="    path = REPO / 'evidence/betarc01/reports' / ('package13r1-' + role)\n    host_path, auth_path = (Path(str(path) + '-' + n + '01.json') for n in ('host', 'authorization'))"
replacement="    from receipt_paths_fix import receipt_paths\n    host_path, auth_path = receipt_paths(launcher.BUNDLE, SELECTED, role)"
assert old.count(needle)==1;draft=old.replace(needle,replacement);compile(draft,'<receiver repair draft>','exec',dont_inherit=True)
(A/'receiver-fix-supervisor.py.txt').write_text(draft)
print('Receiver source-path mock PASS',len(refs),'cases; no retry or activation')
