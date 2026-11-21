"""Finite four-entry consolidation; build-time AST only, no actors or source mutation."""
from pathlib import Path
import ast,json
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).parent;BASE=ROOT/'planning/betasimrc02/g0qualify12'
UNITS=(('admission.py','admission_'),('root.py','owned_'),('profile.py','profile_'),('run_role.py','supervisor_'))
HEADER="from pathlib import Path\nimport sys\nROOT=Path(__file__).resolve().parents[3]\nif not __package__:\n sys.path.insert(0,str(ROOT));__package__='planning.betasimrc02.runtime-unified'\n"
def convert_import(node,level=1):
 if isinstance(node,ast.ImportFrom)and(node.module or'').startswith('planning.betasimrc02.g0qualify12'):
  node.module=node.module.removeprefix('planning.betasimrc02.g0qualify12').lstrip('.')or None;node.level=level
 return node
class Prefix(ast.NodeTransformer):
 def __init__(self,m):self.m=m
 def visit_Name(self,n):n.id=self.m.get(n.id,n.id);return n
 def visit_FunctionDef(self,n):n.name=self.m.get(n.name,n.name);return self.generic_visit(n)
 def visit_ImportFrom(self,n):return convert_import(n)
def text_of(tree):return ast.unparse(ast.fix_missing_locations(tree))+'\n'
def consolidate():
 body=ast.parse(HEADER).body
 for filename,prefix in UNITS:
  tree=ast.parse((BASE/filename).read_bytes());mapping={n.name:prefix+n.name for n in tree.body if isinstance(n,(ast.FunctionDef,ast.ClassDef))}
  for n in tree.body:
   if isinstance(n,ast.Assign):
    for target in n.targets:
     if isinstance(target,ast.Name)and target.id!='ROOT':mapping[target.id]=prefix+target.id
  for n in tree.body:
   if isinstance(n,ast.Expr)and isinstance(n.value,ast.Constant)and type(n.value.value)is str:continue
   if isinstance(n,ast.If)and isinstance(n.test,ast.Compare)and isinstance(n.test.left,ast.Name)and n.test.left.id=='__name__':continue
   if isinstance(n,ast.Assign)and any(isinstance(x,ast.Name)and x.id=='ROOT'for x in n.targets):continue
   if isinstance(n,ast.ImportFrom)and(n.module or'').endswith('.admission')or(isinstance(n,ast.ImportFrom)and filename=='profile.py'and n.module=='admission'):continue
   body.append(Prefix(mapping).visit(n))
 text=text_of(ast.Module(body=body,type_ignores=[])).replace('planning/betasimrc02/g0qualify12','planning/betasimrc02/runtime-unified').replace('qualify12','unified13')
 text=text.replace('return assess(role_name=role_name)','return admission_assess(role_name=role_name)').replace('admission = assess(args.role)','admission = admission_assess(args.role)').replace("q = assess(role_name='fresh-install')","q = admission_assess(role_name='fresh-install')")
 text=text.replace('from .admission import assess\n','').replace('from .profile import provision\n        provision()','profile_provision()').replace('from .root import preserved_failed_slot\n','').replace('preserved = preserved_failed_slot(','preserved = owned_preserved_failed_slot(')
 text=text.replace("str(ROOT / 'planning/betasimrc02/runtime-unified/root.py')","str(Path(__file__).resolve())")
 text+='''\ndef main():
    p=argparse.ArgumentParser(add_help=False,allow_abbrev=False);p.add_argument('--mode',choices=('supervise','owned','history-readonly'),required=True)
    a,rest=p.parse_known_args();sys.argv=[sys.argv[0],*rest]
    if a.mode=='supervise':return supervisor_main()
    if a.mode=='owned':return owned_main()
    from .history import child
    return child()
if __name__=='__main__':raise SystemExit(main())
'''
 (HERE/'entry.py').write_text(text)
 for name in ('history_phase.py','history.py','lifecycle.py','administrative.py','diagnostic_pack.py','reader_contract.py','fresh.py','bootstrap/admission.py','bootstrap/avd_gate.py','bootstrap/guarded_transport.py'):
  t=ast.parse((BASE/name).read_bytes())
  for n in ast.walk(t):convert_import(n,2 if name.startswith('bootstrap/')else 1)
  raw=text_of(t).replace('planning/betasimrc02/g0qualify12','planning/betasimrc02/runtime-unified').replace('planning.betasimrc02.g0qualify12','planning.betasimrc02.runtime-unified').replace('qualify12','unified13')
  p=HERE/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(raw)
 (HERE/'fresh-emulator-spec.json').write_text((BASE/'fresh-emulator-spec.json').read_text().replace('g0qualify12','runtime-unified').replace('g0-qualify12','runtime-unified'))
 print(json.dumps({'entryBytes':len(text.encode()),'sourceOnly':True}))
if __name__=='__main__':consolidate()
