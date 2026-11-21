"""Narrow replacement for the ONE broken Root dispatch line.
The compatible successor Root calls dispatch instead of runpy.run_path. All
pre-existing source/authority/budget/one-use checks stay before this boundary.
"""
from pathlib import Path
import ast,hashlib,importlib,importlib.machinery,inspect,os,sys,types
CONTROLLER_BASENAME='entry_delta.py'
ROOT=Path(__file__).resolve().parents[3]
def need(value,reason):
 if not value:raise ValueError('DRIVER_ENTRY_'+reason)
def controller_source():return Path(__file__).with_name(CONTROLLER_BASENAME)
def before_supervisor(role_name,through=None):
 scope=importlib.import_module(__package__+'.funding_scope');scope.require_funded_role(role_name);selected=scope.funded_roles()[-1]if through is None else through;scope.require_through(selected);need(scope.funded_roles().index(selected)>=scope.funded_roles().index(role_name),'THROUGH_BEFORE_SELECTED_ROLE');return selected
def before_owned(role_name):
 return importlib.import_module(__package__+'.funding_scope').require_funded_role(role_name)
def require_execution_scope(role_name,candidate,path,digest):
 before_owned(role_name)
 from aeris_runtime.release_plan_h13 import require_execution
 return require_execution(role_name,candidate,path,digest)

def _held_source(path,graph,repo):
 need(path.is_relative_to(repo)and path.is_file()and not any(p.is_symlink()for p in[path,*path.parents]),'SOURCE_ORIGIN')
 raw=path.read_bytes();need(0<len(raw)<=2**20 and graph.get('pins',{}).get(str(path.relative_to(repo)))==hashlib.sha256(raw).hexdigest(),'EXACT_HELD_HELPER');return raw

def _code_members(code):
 result={}
 for value in code.co_consts:
  if isinstance(value,types.CodeType):result[value.co_qualname,value.co_firstlineno]=value;result.update(_code_members(value))
 return result

def verified_loader(graph):
 from aeris_runtime.paths import repository
 from aeris_runtime.integrated_release import config
 repo=repository();area=Path(config()['profileSpec']).parent;name='.'.join(area.parts)+'.reader_contract';reader=sys.modules.get(name);reader_path=repo/area/'reader_contract.py'
 need(type(reader)is types.ModuleType and Path(reader.__file__).absolute()==reader_path,'PRELOADED_CURRENT_READER')
 raw=_held_source(reader_path,graph,repo);codes=_code_members(compile(raw,str(reader_path),'exec',dont_inherit=True))
 for function_name in('_verify_loaded','_authored_functions','_code_map'):
  function=vars(reader).get(function_name);need(inspect.isfunction(function)and function.__globals__ is vars(reader)and codes.get((function.__qualname__,function.__code__.co_firstlineno))==function.__code__,'ACTUAL_READER_CALLABLE')
 reader._verify_loaded(reader,name,reader_path,raw)
 own=Path(__file__).absolute();current=sys.modules.get(__name__);own_raw=_held_source(own,graph,repo);reader._verify_loaded(current,__name__,own,own_raw)
 for node in ast.parse(own_raw).body:
  if isinstance(node,ast.FunctionDef):need(vars(current)[node.name].__globals__ is vars(current),'ACTUAL_INTEGRATION_GLOBALS')
 package='.'.join(own.relative_to(repo).parent.parts);need(__package__==package,'ACTUAL_INTEGRATION_PACKAGE')
 parent=sys.modules.get(package);need(type(parent)is types.ModuleType and getattr(parent,'__file__',None)is None and {Path(x).resolve()for x in parent.__path__}=={own.parent.resolve()},'INTEGRATION_NAMESPACE_ORIGIN')
 loader_name=package+'.driver_loader';loader_path=own.with_name('driver_loader.py');loader_raw=_held_source(loader_path,graph,repo)
 loader=sys.modules.get(loader_name)
 if loader is None:
  spec=importlib.util.find_spec(loader_name);need(spec is not None and type(spec.loader)is importlib.machinery.SourceFileLoader and Path(spec.origin).absolute()==loader_path,'ACTUAL_LOADER_SPEC')
  loader=importlib.import_module(loader_name)
 # Verify the object actually called, never a pristine sibling or file alone.
 reader._verify_loaded(loader,loader_name,loader_path,loader_raw)
 for node in ast.parse(loader_raw).body:
  if isinstance(node,ast.FunctionDef):need(vars(loader)[node.name].__globals__ is vars(loader),'ACTUAL_LOADER_GLOBALS')
 return loader

def dispatch(role_name,argv,graph):
 return verified_loader(graph).execute_driver(role_name,argv,graph)

def integration_delta():
 return {'oldStatement':"sys.argv = argv; runpy.run_path(driver, run_name='__main__')",'newStatement':'entry_delta.dispatch(args.role, argv, graph)','driverKinds':('forensic','sdk','native','maintenance','owner','observe'),'allOriginalPreconditionsRemainBeforeDispatch':True,'scopeEnforcedBySelectedRolePlanBeforePreparation':True,'candidateCreated':False,'actorsStarted':False}


def supervisor_build_argv(args, planned, selected, cap):
    before_owned(args.role)
    from aeris_runtime.release_plan_h13 import role
    need(planned==role(args.role),'EXACT_SOURCE_DECLARED_ROLE')
    argv = [sys.executable, '-I', '-S', '-B', str(controller_source()), '--mode', 'owned', '--candidate', str(selected), '--candidate-sha', args.candidate, '--role', args.role, '--execute-authorization', cap['path'], '--execute-authorization-sha', cap['sha256']]
    if planned['driver'] in ('native', 'maintenance', 'owner'):
        import shutil
        node = args.node or shutil.which('node')
        need(node is not None and Path(node).is_absolute() and Path(node).is_file(), 'NATIVE_NODE_REQUIRED')
        argv += ['--node', node]
    if planned['driver'] in ('maintenance', 'owner', 'observe'):
        for name in ('storage-anchor', 'storage-anchor-sha'):
            value = getattr(args, name.replace('-', '_'))
            need(bool(value), 'REQUIRED_' + name)
            argv += ['--' + name, value]
    if planned['driver'] in ('owner', 'observe'):
        need(bool(args.image), 'REQUIRED_IMAGE')
        argv += ['--image', args.image]
    if planned['driver'] == 'owner':
        for value in args.gate_proof:
            argv += ['--gate-proof', value]
        if planned['kind'] == 'integrated':
            need(bool(args.accepted_short) and bool(args.accepted_short_sha), 'REQUIRED_ORIGINAL_SHORT_PROOF')
            argv += ['--accepted-short', args.accepted_short, '--accepted-short-sha', args.accepted_short_sha]
    if planned['driver'] == 'maintenance':
        for value in args.approved_source:
            argv += ['--approved-source', value]
    if planned['driver'] == 'observe':
        need(bool(args.old_fault) and bool(args.old_fault_sha), 'REQUIRED_ORIGINAL_OLD_FAULT')
        argv += ['--old-fault', args.old_fault, '--old-fault-sha', args.old_fault_sha]
    return argv
