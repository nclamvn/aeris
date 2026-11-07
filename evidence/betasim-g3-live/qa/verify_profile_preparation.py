"""Read-only future profile creator checks; actual profile creation forbidden."""
from pathlib import Path
from unittest.mock import patch
import ast,hashlib,importlib,json,os,sys
R=Path(__file__).resolve().parents[3];N=R/'planning/betasimrc02/g3live';Q=R/'evidence/betasim-g3-live/qa';os.environ['AERIS_REPOSITORY_ROOT']=str(R);sys.path[:0]=[str(N/'runtime/source'),str(R)]
home=R/'.local/betaintegrated01/betasim-g3-live';before=home.exists();module=importlib.import_module('planning.betasimrc02.g3live.profile');source=(N/'profile.py').read_bytes();tree=ast.parse(source);checks=[]
checks.append({'name':'import-does-not-provision','pass':not before and not home.exists(),'actualProfileCreated':False})
imports={(n.level,n.module)for n in tree.body if isinstance(n,ast.ImportFrom)}
strings={n.value for n in ast.walk(tree)if isinstance(n,ast.Constant)and type(n.value)is str}
top_calls=[n for n in tree.body if isinstance(n,ast.Expr)and isinstance(n.value,ast.Call)and getattr(n.value.func,'id',None)=='provision']
checks.append({'name':'new-specific-relative-imports-paths-no-auto-entry','pass':{(1,'admission'),(1,'fresh.avd_gate')}<=imports and 'planning/betasimrc02/g3live/fresh-emulator-spec.json'in strings and '.local/betaintegrated01/betasim-g3-live'in strings and not top_calls})
for denied in('diskWholeAdmitted','artifactWholeAdmitted','metadataSourceInventoryAdmitted'):
 flags={n:n!=denied for n in('diskWholeAdmitted','artifactWholeAdmitted','metadataSourceInventoryAdmitted')};created=[]
 def forbidden(*a,**k):created.append(a);raise AssertionError('PROFILE_WRITE_FORBIDDEN_IN_QA')
 with patch.object(module,'assess',return_value=flags),patch.object(Path,'mkdir',side_effect=forbidden):
  try:module.provision();rejected=False;error=None
  except ValueError as e:rejected='PROFILE_ADMISSION_REFUSED' in str(e);error=str(e)
 checks.append({'name':'refuse-'+denied,'pass':rejected and not created and not home.exists(),'actualProfileCreated':False,'error':error,'provider':'MEMORY_ONLY_ADMISSION_VECTOR_NOT_REAL_ADMISSION'})
report={'format':'aeris-g3-live-independent-profile-preparation-check','version':1,'status':'PASS_NO_PROFILE_CREATION'if all(q['pass']for q in checks)else'FAIL','checks':checks,'profileSourceSHA256':hashlib.sha256(source).hexdigest(),'sourceUnchanged':source==(N/'profile.py').read_bytes(),'provisionSuccessPathInvoked':False,'AVDCreated':False,'AndroidStarted':False,'SITLStarted':False,'candidateCreated':False,'flightAcceptance':False};p=Q/'profile-preparation-check01.json';p.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'status':report['status'],'checks':len(checks),'passed':sum(x['pass']for x in checks),'report':str(p)}))
