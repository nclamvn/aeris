"""Selected real client predicates, deterministic wire timing and corruptions."""
import json,os,socket,tempfile,time
from pathlib import Path
from unittest.mock import patch as mockpatch
from sealed_selection import selection,AREA,REPO
with selection():
 from aeris_runtime import host_health as h,ipc_trace10 as trace
 original=trace.decode((REPO/'evidence/betarc01/m6201/reports/hosthealth-ipc-client.bin').read_bytes())['rows'][0]['responseParsed'];groups=[]
 for label,duration,change,peer in [('boundary',100_000_000,None,None),('late',100_000_001,None,None),('nonce',10_000_000,lambda r:r.update(challenge='f'*32),None),('source',10_000_000,lambda r:r.update(healthSourceSHA256='f'*64),None),('stale',10_000_000,lambda r:r.update(hostNs=0),None),('peer',10_000_000,None,os.getpid()+1),('mock-authority',10_000_000,None,None)]:
  with tempfile.TemporaryDirectory(prefix='.guard-',dir=AREA)as tmp:
   root=Path(tmp);os.chmod(root,0o700);endpoint=root/'health.sock';sock=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM);sock.bind(str(endpoint));os.chmod(endpoint,0o600)
   try:
    binding={k:original[k]for k in ('version','instance','pid','processStart','guardianSourceSHA256','healthSourceSHA256','budgetSourceIdentity','budgetRoot','evidenceRoot')};binding.update(pid=os.getpid(),healthSourceSHA256=h.source_sha());now=[10**15]
    class Wire:
     def settimeout(self,v):assert v==.1
     def connect(self,p):assert p==str(endpoint)
     def sendall(self,raw):self.request=json.loads(raw);self.data=None
     def close(self):pass
     def recv(self,n):
      if self.data is None:
       now[0]+=duration;r={**original,**binding,'challenge':self.request['challenge'],'responseHostNs':now[0],'hostNs':now[0],'mockOnly':True,'inventoryInFlightStartNs':None};r['disk']=dict(r['disk'],hostNs=now[0],completedHostNs=now[0]);r['power']=dict(r['power'],queryStartedHostNs=now[0],queryCompletedHostNs=now[0]);r['inventory']=dict(r['inventory'],startedHostNs=now[0],completedHostNs=now[0])
       if change:change(r)
       self.data=h._json(r)
      result=self.data[:n];self.data=self.data[n:];return result
    wire=Wire();client=h.GuardianClient.__new__(h.GuardianClient);client.root=root;client.path=endpoint;client.socket_identity=(endpoint.stat().st_dev,endpoint.stat().st_ino);client.binding=binding;client.allow_mock=label!='mock-authority';client.trace=trace.TraceRing('client',binding,endpoint,client.socket_identity,candidate='d'*64)
    error=None
    with mockpatch.object(time,'monotonic_ns',lambda:now[0]),mockpatch.object(h.socket,'socket',return_value=wire),mockpatch.object(h,'peer_pid',return_value=peer or os.getpid()):
     try:client()
     except BaseException as e:error=e
    if label=='boundary':assert error is None
    else:assert error is not None
    if label in ('late','nonce','source'):assert str(error)=='HOST_HEALTH_FRESH_RESPONSE_BINDING'
    if label=='peer':assert str(error)=='HOST_HEALTH_KERNEL_PID_BINDING'
    if label=='mock-authority':assert str(error)=='HOST_HEALTH_MOCK_CANNOT_ADMIT_ACTORS'
    groups.append({'name':label,'status':'PASS','rejection':None if error is None else str(error)})
   finally:sock.close()
 report={'status':'PASS','groups':groups,'deadlineNs':100_000_000,'actorsStarted':False,'scratchRemoved':not root.exists()};(AREA/'sealed-guard-mock.json').write_text(json.dumps(report,indent=2)+'\n');print('PASS:',len(groups),'actual client guard cases')
