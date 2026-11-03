"""Cold finite storage ownership, separate from executable role admission.
Baselines bind the declaration; Root's independent preservation audit verifies
all historical bytes. No history hashing or glob-discount in health hot paths.
"""
from pathlib import Path
import hashlib,json,stat
from .paths import PACKAGE_ROOT,repository
ASSET=PACKAGE_ROOT/'assets/history-storage.json'
def history_roots(parent):
 value=json.loads(ASSET.read_bytes())
 if set(value)!={'format','version','executionAuthority','roots'}or value['format']!='aeris-finite-readonly-history-storage'or type(value['version'])is not int or value['version']!=1 or value['executionAuthority']is not False or type(value['roots'])is not dict or len(value['roots'])!=24:raise ValueError('FINITE_STORAGE_DECLARATION')
 parent=Path(parent);out=[]
 from .mission16 import SLOTS
 for name,row in value['roots'].items():
  if name in SLOTS or Path(name).name!=name or name in ('.','..')or set(row)!={'baseline','sha256'}or row['baseline']!='evidence/betarc01/'+name.upper()+'-CLOSED-BASELINE01.json.gz':raise ValueError('HISTORY_NOT_EXECUTION_ROLE')
  root=parent/name;baseline=repository()/row['baseline']
  if any(p.is_symlink()for p in[root,*root.parents])or not root.is_dir()or baseline.is_symlink()or not baseline.is_file()or baseline.stat().st_size>2**20 or hashlib.sha256(baseline.read_bytes()).hexdigest()!=row['sha256']:raise ValueError('MISSING_ALIAS_OR_CHANGED_HISTORY_DECLARATION')
  out.append(root)
 return tuple(out)
