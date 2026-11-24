import sys,os,importlib,json,traceback
root=sys.argv[1];sys.path[:0]=[root];sys.dont_write_bytecode=True
mods=sorted(p[:-3].replace('/','.') for p in (os.path.relpath(os.path.join(r,f),root) for r,d,fs in os.walk(root+'/aeris_runtime') for f in fs) if p.endswith('.py'))
ok=[];fail={}
for m in mods:
    try:importlib.import_module(m);ok.append(m)
    except BaseException as e:fail[m]=type(e).__name__+': '+str(e)[:110]
from collections import Counter
print('modules',len(mods),'import ok',len(ok),'fail',len(fail))
print(Counter(v.split(':')[0]+':'+v.split(':')[1][:40] for v in fail.values()).most_common(12))
outside=sorted({os.path.relpath(getattr(sys.modules[k],'__file__','') or '',root) for k in list(sys.modules) if k.startswith(('aeris_runtime','pilot','planning')) and getattr(sys.modules[k],'__file__',None) and not os.path.realpath(sys.modules[k].__file__).startswith(os.path.realpath(root))})
print('modules loaded from OUTSIDE stack:',outside[:5])
os.makedirs('/tmp/flat',exist_ok=True);json.dump({'ok':ok,'fail':fail},open('/tmp/flat/import-result.json','w'),indent=1)
