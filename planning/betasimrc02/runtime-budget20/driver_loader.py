"""Six source-held drivers, one verified package execution contract.

Compile the held ORIGINAL bytes, never an importer-selected .pyc. Driver globals
have __name__='__main__' and their real package/spec/file, while Root's actual
sys.modules['__main__'] remains visible to its existing source guards.
"""
from pathlib import Path
import ast,hashlib,importlib,importlib.machinery,importlib.util,inspect,os,signal,sys,types
SOURCE=Path(__file__).read_bytes()
if compile(SOURCE,__file__,'exec',dont_inherit=True,optimize=sys.flags.optimize)!=sys._getframe().f_code:raise RuntimeError('DRIVER_LOADER_LOADED_BYTECODE_SOURCE_DRIFT')
DRIVERS=(('forensic',None,None),('sdk','planning.betaandroid02.runtime.sdk','planning/betaandroid02/runtime/sdk.py'),('native','planning.betaandroid02.runtime.native','planning/betaandroid02/runtime/native.py'),('maintenance','planning.betasimrc02.runtime.archive','planning/betasimrc02/runtime/archive.py'),('owner','planning.betasimrc02.g3live.owner','planning/betasimrc02/g3live/owner.py'),('observe','planning.betasimrc02.g3live.reboot_owner','planning/betasimrc02/g3live/reboot_owner.py'))
def need(value,reason):
 if not value:raise ValueError('DRIVER_LOADER_'+reason)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def code_members(code):
 result={}
 for child in code.co_consts:
  if isinstance(child,types.CodeType):result[child.co_qualname,child.co_firstlineno]=child;result.update(code_members(child))
 return result
def original(path,graph,repo):
 path=Path(path).absolute();need(path.is_relative_to(repo)and not any(p.is_symlink()for p in[path,*path.parents])and path.is_file(),'HELD_REGULAR_PATH')
 with path.open('rb')as stream:
  before=os.fstat(stream.fileno());need(before.st_nlink==1 and before.st_size<=2**20,'SOURCE_NO_ALIAS_OR_OVERBOUND');raw=stream.read(2**20+1);after=os.fstat(stream.fileno())
 identity=lambda s:(s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_size,s.st_blocks,s.st_mtime_ns,s.st_ctime_ns)
 need(identity(before)==identity(after)==identity(path.stat())and len(raw)==before.st_size,'SOURCE_READ_DRIFT')
 need(graph.get('pins',{}).get(str(path.relative_to(repo)))==sha(raw),'EXACT_HELD_SOURCE_SHA');return raw

def namespace_chain(name,repo):
 """Only these real repo namespaces; harmless duplicate paths are collapsed."""
 parts=name.split('.')
 for at in range(1,len(parts)):
  current='.'.join(parts[:at]);expected=repo.joinpath(*parts[:at]);need(expected.is_dir()and not any(p.is_symlink()for p in[expected,*expected.parents])and not(expected/'__init__.py').exists(),'NAMESPACE_INITIALIZER_OR_ALIAS')
  loaded=sys.modules.get(current)
  if loaded is not None:
   need(type(loaded)is types.ModuleType and getattr(loaded,'__file__',None)is None and hasattr(loaded,'__path__'),'FOREIGN_PACKAGE_MODULE')
   paths=list(loaded.__path__);need(paths and all(not any(p.is_symlink()for p in[Path(n),*Path(n).parents])for n in paths),'NAMESPACE_ALIAS')
   need({Path(n).resolve()for n in paths}=={expected.resolve()},'FOREIGN_NAMESPACE_PATH')
 need(name not in sys.modules,'PRELOADED_TARGET_MODULE_REFUSED')
 spec=importlib.util.find_spec(name)
 need(spec is not None and type(spec.loader)is importlib.machinery.SourceFileLoader and spec.submodule_search_locations is None,'EXACT_SOURCE_FILE_MODULE')
 return spec

def verify_helpers(graph,repo,area):
 """Reuse the source reader verifier, after verifying its actual callable code."""
 reader_name='.'.join(Path(area).parts)+'.reader_contract';reader=sys.modules.get(reader_name);path=repo/area/'reader_contract.py'
 need(type(reader)is types.ModuleType and Path(reader.__file__).absolute()==path,'SOURCE_READER_MUST_ALREADY_BE_LOADED')
 raw=original(path,graph,repo);expected=code_members(compile(raw,str(path),'exec',dont_inherit=True))
 for name in('_verify_loaded','_code_map','_authored_functions','need'):
  function=vars(reader).get(name);need(inspect.isfunction(function)and function.__globals__ is vars(reader)and expected.get((function.__qualname__,function.__code__.co_firstlineno))==function.__code__,'SOURCE_READER_CALLABLE:'+name)
 need(all(vars(reader).get(k)is v for k,v in{'Path':Path,'ast':ast,'inspect':inspect,'types':types,'sys':sys}.items()),'SOURCE_READER_STDLIB_GLOBALS')
 reader._verify_loaded(reader,reader_name,path,raw)
 module=sys.modules.get(__name__);own=Path(__file__).absolute();own_raw=original(own,graph,repo);need(own_raw==SOURCE,'LOADED_SELF_SOURCE')
 reader._verify_loaded(module,__name__,own,own_raw)
 # Bootstrap/protocol reader modules were verified before Root dispatch. Verify
 # those actual loaded origins again, not unused clean sibling modules.
 for name,relative in reader.MODULES:
  loaded=sys.modules.get(name);need(type(loaded)is types.ModuleType,'SOURCE_READER_NOT_LOADED:'+name)
  source_path=repo/relative;reader._verify_loaded(loaded,name,source_path,original(source_path,graph,repo))

def resolve_driver(role_name,graph):
 from aeris_runtime.paths import repository
 from aeris_runtime.integrated_release import config
 from aeris_runtime.release_plan_h13 import role
 from aeris_runtime.product_inputs import validate
 repo=repository();planned=role(role_name);area=Path(config()['profileSpec']).parent
 validate(graph);verify_helpers(graph,repo,area)
 table={kind:(module,path)for kind,module,path in DRIVERS};kind=planned['driver'];need(kind in table,'UNDECLARED_DRIVER_KIND')
 name,relative=table[kind]
 if kind=='forensic':relative=str(area/'fresh.py');name='.'.join(area.parts)+'.fresh'
 path=repo/relative;raw=original(path,graph,repo);spec=namespace_chain(name,repo)
 need(Path(spec.origin).absolute()==path and spec.name==name and spec.parent==name.rsplit('.',1)[0]and Path(spec.loader.path).absolute()==path,'MODULE_PATH_PACKAGE_ORIGIN')
 return {'role':role_name,'driver':kind,'strategy':'VERIFIED_SOURCE_MODULE','module':name,'package':spec.parent,'path':path,'source':raw,'sha256':sha(raw),'spec':spec}

def validate_argv(resolved,argv):
 from aeris_runtime.paths import repository
 need(type(argv)is list and argv and all(type(v)is str for v in argv)and argv[0]==str(resolved['path']),'EXACT_DRIVER_ARGV')
 # These identities have exactly one value, before the real driver parser runs.
 from aeris_runtime.release_plan_h13 import role,plan
 planned=role(resolved['role']);expected={}
 if resolved['driver']=='sdk':expected['--role']=resolved['role']
 if resolved['driver']=='native':expected.update({'--slot':planned['slot'],'--run':planned['run']})
 if resolved['driver']in('maintenance','owner'):expected.update({'--campaign-slot':planned['slot'],'--run':planned['run']})
 if resolved['driver']=='owner':expected.update({'--seconds':str(planned['seconds']),'--remaining-generations':str(planned['remainingGenerations']),'--scenario':str(repository()/plan()['sourceScenario'])})
 keys=('--candidate','--candidate-sha','--spec',*expected);found={key:[]for key in keys}
 for at,value in enumerate(argv[1:],1):
  key=value.split('=',1)[0]
  if key in found:
   need(value==key and at+1<len(argv)and not argv[at+1].startswith('--'),'IDENTITY_ARGV_SHAPE');found[key].append(argv[at+1])
 need(all(len(found[key])==1 for key in keys),'EXACT_SINGLE_IDENTITY_AND_SPEC')
 need(all(found[key][0]==value for key,value in expected.items()),'DECLARED_ROLE_ARGUMENTS_MISMATCH')
 from aeris_runtime.paths import repository
 from aeris_runtime.integrated_release import config
 repo=repository();candidate=Path(found['--candidate'][0]).absolute();digest=found['--candidate-sha'][0]
 need(len(digest)==64 and all(c in'0123456789abcdef'for c in digest)and candidate==repo/'evidence/nativejournal17/candidates'/digest,'EXACT_CANDIDATE_ARGV_SCOPE')
 need(Path(found['--spec'][0]).absolute()==repo/config()['profileSpec'],'EXACT_SELECTED_SPEC_ARGV')
 return found

def execute_driver(role_name,argv,graph):
 # Guard resolution as well as execution: find_spec/validation failure must not
 # leave a changed invocation environment or conceal Root's actual module.
 original_argv=sys.argv;argv_contents=list(original_argv);original_path=sys.path;path_contents=list(original_path);main=sys.modules.get('__main__');environment=dict(os.environ);handlers={sig:signal.getsignal(sig)for sig in(signal.SIGTERM,signal.SIGINT)}
 try:
  resolved=resolve_driver(role_name,graph);validate_argv(resolved,argv)
  code=compile(resolved['source'],str(resolved['path']),'exec',dont_inherit=True,optimize=sys.flags.optimize)
  namespace={'__name__':'__main__','__package__':resolved['package'],'__file__':str(resolved['path']),'__spec__':resolved['spec'],'__loader__':resolved['spec'].loader,'__cached__':None,'__builtins__':__builtins__}
  sys.argv=list(argv);exec(code,namespace);need(sys.modules.get('__main__')is main,'EXECUTING_ROOT_MAIN_WAS_REPLACED');return namespace
 finally:
  original_argv[:]=argv_contents;sys.argv=original_argv;original_path[:]=path_contents;sys.path=original_path
  if main is None:sys.modules.pop('__main__',None)
  else:sys.modules['__main__']=main
  for key in tuple(os.environ):
   if key not in environment:os.environ.pop(key,None)
  os.environ.update(environment)
  for sig,handler in handlers.items():signal.signal(sig,handler)
