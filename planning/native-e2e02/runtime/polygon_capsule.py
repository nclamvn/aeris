from pathlib import Path as _Path
import os as _os,stat as _stat,hashlib as _hash

def _engine_read(path,pin):
 if path.resolve()!=path.absolute():raise ValueError('ENGINE_SOURCE_PATH')
 fd=_os.open(path,_os.O_RDONLY|_os.O_NOFOLLOW|_os.O_NONBLOCK)
 try:
  a=_os.fstat(fd)
  if not _stat.S_ISREG(a.st_mode)or not 0<a.st_size<=16384:raise ValueError('ENGINE_SOURCE_BOUND')
  raw=_os.read(fd,16385);b=_os.fstat(fd);c=path.lstat()
  key=lambda s:(s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns,s.st_blocks)
  if key(a)!=key(b)or key(a)!=key(c)or len(raw)!=a.st_size or _hash.sha256(raw).hexdigest()!=pin:raise ValueError('ENGINE_SOURCE_SHA_OR_DRIFT')
  return raw
 finally:_os.close(fd)

_ENGINE_HERE=_Path(__file__).resolve().parent

def _engine_bootstrap_charge():
 seen=set();total=0
 for name in('launcher.py','polygon_capsule.py'):
  p=_ENGINE_HERE/name
  if p.resolve()!=p.absolute():raise ValueError('BOOTSTRAP_CHARGE_PATH')
  s=p.stat();key=s.st_dev,s.st_ino
  if not _stat.S_ISREG(s.st_mode)or not 0<s.st_size<=16384:raise ValueError('BOOTSTRAP_CHARGE_BOUND')
  if key not in seen:seen.add(key);total+=s.st_blocks*512
 return total

def _engine_spec_charge():
 current=_ENGINE_HERE/'emulator-spec.json'
 _engine_read(current,'04e1da7660d733f7773a2c0a0feb52bd7d9dc64dcba0a1bd563381d6a2de6d88')
 item=current.stat()
 if item.st_nlink!=1:raise ValueError('SPEC_EXCLUSIVE_INODE')
 return item.st_blocks*512

_ENGINE_RECORDS={'launcher.py': {'parentSHA256': '3833e97f4c314234820602e0444bc7bff5891e461e4457347eb6917c6c36d34b', 'effectiveSHA256': '71a303c505ae296a39505417cf06070e627087405f1a26c9226fda384f3457ad', 'edits': [[107, 109, '    allocated += _engine_spec_charge()\n    allocated += _engine_bootstrap_charge()\n']], 'effectiveBytes': 16269}, 'polygon_capsule.py': {'parentSHA256': 'e94c69f8c21b89899fb4ee77973609097cd583729134c04b2b65dbcc46e362cd', 'effectiveSHA256': 'd0dc3a7d74bf6b638f3f171661c592379bd3c344d7bb1cecf0065341d2214581', 'edits': [[19, 20, "PARENT = 'e23325f97829dc4905fce3f7f60d4a6b20fcb32083ea1b9e0367f3e3afa85e69'\n"], [22, 23, "SLOTS = ('m7101', 'm7102', 'm7103', 'r993', 'm7104', 'r994')\n"], [99, 100, "    area = Path(__file__).resolve().parents[3] / 'planning/native-e2e01r4/runtime'\n"], [102, 103, "    need(sha(raw) == 'db4b47899d647c7d715b53d4e2317452bffeeb122cb43d19c405f9d70a08d6f9', 'RETAINED_A8_LOADER_SHA')\n"]], 'effectiveBytes': 15025}}
_name=_Path(__file__).name
if _name not in _ENGINE_RECORDS:raise ValueError('EXACT_BOOTSTRAP_ENTRY_NAME')
_record=_ENGINE_RECORDS[_name];_parent=_Path(__file__).resolve().parents[2]/'native-e2e01r3/runtime'/_name
_raw=_engine_read(_parent,_record['parentSHA256']);_lines=_raw.splitlines(keepends=True);_out=bytearray();_cursor=0
for _start,_stop,_text in _record['edits']:
 if not 0<=_cursor<=_start<=_stop<=len(_lines):raise ValueError('ENGINE_PATCH_RANGE')
 _out.extend(b''.join(_lines[_cursor:_start]));_out.extend(_text.encode());_cursor=_stop
_out.extend(b''.join(_lines[_cursor:]));_raw=bytes(_out)
if len(_raw)!=_record['effectiveBytes']or _hash.sha256(_raw).hexdigest()!=_record['effectiveSHA256']:raise ValueError('ENGINE_EFFECTIVE_SOURCE_SHA')
exec(compile(_raw,__file__,'exec',dont_inherit=True),globals())
