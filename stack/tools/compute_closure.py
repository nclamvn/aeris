import sys,os,re,json,hashlib
R=sys.argv[1];FLAT=sys.argv[2]
PFX=('pilot','planning','native','tools','services','app','evidence','media','payload','handoff')
imp=re.compile(r"^\s*(?:from|import)\s+((?:%s)\.[\w.-]+)"%'|'.join(PFX),re.M)
imp2=re.compile(r"import_module\(\s*['\"]((?:%s)\.[\w.-]+)"%'|'.join(PFX))
rel=re.compile(r"^\s*from\s+(\.+)([\w.]*)\s+import\s+([\w, ()]+)",re.M)
lit=re.compile(r"['\"]((?:pilot|planning|native|evidence|tools|reference|geodata|app|services|hardware|sot|research|runtime|delivery)/[A-Za-z0-9_./-]+)['\"]")
def modfile(mod):
    p=os.path.join(R,*mod.split('.'))
    for c in (p+'.py',os.path.join(p,'__init__.py')):
        if os.path.isfile(c):return os.path.relpath(c,R)
    return None
files=set();missing=set();lits=set();queue=[]
def scan(path,base):
    src=open(os.path.join(base,path),errors='replace').read()
    mods=set(imp.findall(src))|set(imp2.findall(src))
    for m in lits_in(src):lits.add(m)
    if base==R:
        pkg=os.path.dirname(path).replace('/','.')
        for dots,name,names in rel.findall(src):
            parts=pkg.split('.');up=len(dots)-1;b=parts[:len(parts)-up] if up else parts
            base_mod='.'.join(b+([name] if name else []))
            mods.add(base_mod)
            for n in re.split(r'[,()\s]+',names):
                if n and n!='as':mods.add(base_mod+'.'+n)
    out=set()
    for m in mods:
        parts=m.split('.')
        for k in range(len(parts),1,-1):
            f=modfile('.'.join(parts[:k]))
            if f:
                out.add(f)
                for j in range(2,k):  # package __init__s
                    g=modfile('.'.join(parts[:j]))
                    if g:out.add(g)
                break
        else:missing.add(m)
    return out
def lits_in(src):return set(lit.findall(src))
for root,d,fs in os.walk(FLAT):
    for f in fs:
        if f.endswith(('.py','.mjs')):
            queue+= [ (p,'R') for p in scan(os.path.relpath(os.path.join(root,f),FLAT),FLAT)]
seen=set()
while queue:
    p,_=queue.pop()
    if p in seen:continue
    seen.add(p)
    if p.endswith('.py'):queue+=[(q,'R') for q in scan(p,R)-seen]
missing={m for m in missing if not any(s.replace('/','.').startswith(m) for s in seen)}
lit_files=sorted(l for l in lits if os.path.isfile(os.path.join(R,l)));lit_dirs=sorted(l for l in lits if os.path.isdir(os.path.join(R,l.rstrip('/'))))
lit_absent=sorted(l for l in lits if not os.path.exists(os.path.join(R,l.rstrip('/'))))
json.dump({'pythonClosure':sorted(seen),'unresolvedImports':sorted(missing),'literalFiles':lit_files,'literalDirs':lit_dirs,'literalAbsent':lit_absent},open('closure.json','w'),indent=1)
print('python closure',len(seen),'unresolved',len(missing),'literal files',len(lit_files),'dirs',len(lit_dirs),'absent',len(lit_absent))
from collections import Counter
print(Counter('/'.join(p.split('/')[:2]) for p in seen).most_common(30))
print('unresolved',sorted(missing)[:20])
