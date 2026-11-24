"""Fast-lane smoke: host FDM backend + transport hub + clock owner, no AP, no Android.

Proves the flight-path host process primes its real guards, opens its sockets and
closes its journals in the fast lane without MetadataBudget. Not flight evidence.
Usage (repo root): python3 -B stack/tools/fast_backend_smoke.py [seconds]
"""
import sys,os,json,subprocess,time,secrets,signal,socket
from pathlib import Path
R=Path(__file__).resolve().parents[2];S=R/'stack/runtime'
env={**{k:v for k,v in os.environ.items() if not k.startswith('AERIS_')},'AERIS_LANE':'fast','AERIS_REPOSITORY_ROOT':str(R),'PYTHONPATH':str(S),'PYTHONDONTWRITEBYTECODE':'1'}
os.environ.update(env);sys.path.insert(0,str(S))
from aeris_runtime import policy,identity,lane
run='fast-'+secrets.token_hex(6);root=R/'runtime/fast-lane'/run;raw=root/'sessions'/run/'raw';raw.mkdir(parents=True)
cfg=policy.build_config('nominal',run,'e1','b1',raw,'smoke',maximum_seconds=180)
cfg.update(runtimeCandidateSHA256=lane.BASE_SHA256,externalNativeClientSelection=identity.native_selection(lane.native_manifest()))
(raw/'run-config.json').write_text(json.dumps(cfg))
env['AERIS_FAST_EVIDENCE']=str(root);env['AERIS_RUNTIME_OWNER_PID']=str(os.getpid())
hold=float(sys.argv[1]) if len(sys.argv)>1 else 25
t0=time.monotonic()
p=subprocess.Popen([sys.executable,'-B','-m','aeris_runtime.backend','--config',str(raw/'run-config.json')],cwd=S,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
ready=None
while time.monotonic()-t0<hold and p.poll() is None:
    if ready is None and (raw/'transport-state.json').exists():ready=round(time.monotonic()-t0,2)
    time.sleep(.2)
alive=p.poll() is None
if alive:p.send_signal(signal.SIGTERM)
try:out,err=p.communicate(timeout=60)
except subprocess.TimeoutExpired:p.kill();out,err=p.communicate()
files=sorted(str(x.relative_to(raw)) for x in raw.rglob('*') if x.is_file())
state=json.loads((raw/'transport-state.json').read_text()) if (raw/'transport-state.json').exists() else None
res={'lane':'fast','run':run,'evidence':str(root.relative_to(R)),'aliveAtHold':alive,'exit':p.returncode,'transportStateAfterS':ready,
     'transportReady':state and state.get('ready'),'transportError':state and state.get('error'),'files':len(files),'sample':files[:12],
     'stdoutTail':out[-600:],'stderrTail':err[-1200:]}
print(json.dumps(res,indent=1))
