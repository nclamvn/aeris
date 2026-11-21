"""Same full writer-site set and bytes, measured through actual source path."""
import ast,hashlib,json,tempfile,time,types
from pathlib import Path
from sealed_selection import AREA,selection
from writer_scan import optimized
with selection()as(base,s):
 from aeris_runtime import pipeline_contract as pc
 raw=s['aeris_runtime/pipeline_contract.py'];new=optimized(raw)
 code=next(c for c in compile(new,'pipeline_contract.py','exec',dont_inherit=True).co_consts if isinstance(c,types.CodeType)and c.co_name=='sites')
 after=types.FunctionType(code,dict(vars(pc)));after.__defaults__=pc.sites.__defaults__
 rows=[]
 with tempfile.TemporaryDirectory(prefix='.writer-scan-',dir=AREA)as tmp:
  root=Path(tmp)
  fixtures=["def f():\n    print('Tiếng Việt')\n    with open('r', 'rb') as x: pass\n    with open('w', 'wb') as x: x.write(b'x')\n", "class C:\r\n def f(self):\r\n  def inner():\r\n   print(\r\n     'đa dòng'\r\n   )\r\n  return inner\r\n", "def f():\n\tprint('tab')\n\topen('x', mode=unknown)\n\tos.open('f', flags)\n", "async def go():\n await sendall('đ')\n\nprint('top')\n", "x='\\f'\nprint(x)\n"]
  for i,v in enumerate(fixtures):(root/(str(i)+'.py')).write_bytes(v.encode())
  fixture_records=lambda root,python_only:[('aeris_runtime/'+p.name,p.read_bytes())for p in sorted(root.glob('*.py'))]
  namespace=dict(vars(pc),records=fixture_records);before_fixture=types.FunctionType(pc.sites.__code__,namespace);before_fixture.__defaults__=pc.sites.__defaults__
  after_fixture=types.FunctionType(code,namespace);after_fixture.__defaults__=pc.sites.__defaults__
  for source_sha in (False,True):
   a=before_fixture(root,include_source_sha=source_sha);b=after_fixture(root,include_source_sha=source_sha);assert a==b
  rows.append({'case':'unicode_crlf_tabs_nested_async_modes_multiline','siteCount':len(a),'exactRows':True})
  (root/'0.py').write_text("print('changed input')\n")
  assert before_fixture(root,include_source_sha=True)==after_fixture(root,include_source_sha=True)
  leaked=after_fixture(root,include_source_sha=True);leaked[0]['line']=-1
  assert before_fixture(root,include_source_sha=True)==after_fixture(root,include_source_sha=True)
  rows.append({'case':'changed_byte_sha_invalidates_cache_returned_row_mutation_cannot_taint','exactRows':True})
 start=time.perf_counter();original=pc.sites(pc.PACKAGE_ROOT,include_source_sha=False);before=time.perf_counter()-start
 start=time.perf_counter();current=after(pc.PACKAGE_ROOT,include_source_sha=False);duration=time.perf_counter()-start
 assert original==current
 start=time.perf_counter();warm=after(pc.PACKAGE_ROOT,include_source_sha=False);warm_duration=time.perf_counter()-start;assert warm==original
 rows.append({'case':'actual_complete_writer_package','siteCount':len(current),'exactRows':True,'beforeSeconds':before,'afterSeconds':duration,'ratio':before/duration,'warmSeconds':warm_duration,'warmRatio':before/warm_duration})
 result={'status':'PASS_EXACT_WRITER_ROWS','cases':rows,'sitesExcluded':0,'actorsStarted':False,'newSourceSHA256':hashlib.sha256(new).hexdigest(),'guardChanges':False}
 (AREA/'writer-scan-mock.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
