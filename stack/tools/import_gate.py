"""Import gate: flight-path modules must import in the fast lane without qualification machinery;
the remaining failures must be exactly the sealed-lane-only set (no new breakage)."""
import sys,os,json,subprocess
from pathlib import Path
S=Path(__file__).resolve().parents[1];R=S.parent
SEALED_ONLY_REASONS=("'SourceFileLoader' object has no attribute 'asset'","No module named 'launcher'","No module named 'polygon_capsule'","DOMAIN_FORENSIC_READER_SOURCE_ORIGIN")
FLIGHT_PATH=['aeris_runtime.backend','aeris_runtime.foundation.transport','aeris_runtime.foundation.owner','aeris_runtime.foundation.frame_adapter','aeris_runtime.foundation.journal_base','aeris_runtime.identity','aeris_runtime.policy','aeris_runtime.lane','aeris_runtime.fast_budget','pilot.betaintegrated01.runtime.physics']
env={**{k:v for k,v in os.environ.items() if not k.startswith('AERIS_')},'AERIS_LANE':'fast','PYTHONDONTWRITEBYTECODE':'1',**({'AERIS_REPOSITORY_ROOT':str(R)} if (R/'native/mission-runtime').is_dir() else {})}
p=subprocess.run([sys.executable,'-B',str(S/'tools/import_check.py'),str(S/'runtime')],env=env,capture_output=True,text=True,timeout=170)
res=json.loads(Path('/tmp/flat/import-result.json').read_text()) if False else None
code=f"""import sys,json,importlib;sys.path.insert(0,{str(S/'runtime')!r})
ok=[];fail={{}}
for m in {FLIGHT_PATH!r}:
  try:importlib.import_module(m);ok.append(m)
  except BaseException as e:fail[m]=repr(e)[:200]
print(json.dumps({{'ok':ok,'fail':fail,'metadataBudgetLoaded':'aeris_runtime.metadata_budget' in sys.modules,'loaded':len([k for k in sys.modules if k.startswith('aeris_runtime')])}}))"""
fp=json.loads(subprocess.run([sys.executable,'-B','-c',code],env=env,capture_output=True,text=True,timeout=120).stdout)
full=json.loads(Path('/tmp/flat/import-result.json').read_text())
unexpected={k:v for k,v in full['fail'].items() if not any(r in v for r in SEALED_ONLY_REASONS)}
out={'flightPathOk':len(fp['ok']),'flightPathTotal':len(FLIGHT_PATH),'flightPathFail':fp['fail'],'metadataBudgetLoaded':fp['metadataBudgetLoaded'],'flightPathModulesLoaded':fp['loaded'],
     'allModulesOk':len(full['ok']),'allModules':len(full['ok'])+len(full['fail']),'sealedOnly':len(full['fail'])-len(unexpected),'unexpectedFailures':unexpected}
print(json.dumps(out))
sys.exit(0 if not fp['fail'] and not fp['metadataBudgetLoaded'] and not unexpected else 1)
