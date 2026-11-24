"""Finite read-only product input graph, separate from native APK/Python closure.
No copies, installs or actors. Asset reads must be explicitly declared; runtime
Node loader checks every file module before load against this held graph.
"""
from pathlib import Path
import hashlib,json,os,re,stat
from .paths import repository,PACKAGE_ROOT
ALIASES={'planning/betarc01/runtime/product-companion-rc01.mjs':'planning/betaandroid01/runtime/companion.mjs','planning/nativejournal17/runtime/verified-loader.mjs':'planning/betarc01/node_alias_h9/verified-loader.mjs','planning/betasim-integrated01/product/raw-receiver.mjs':'planning/betarc01/tar_profile_h7/raw-receiver-h7.mjs','planning/nativejournal17/native-tar17.mjs':'planning/betarc01/tar_profile_h7/native-tar.mjs','planning/betasim-integrated01/product/native-tar.mjs':'planning/betarc01/tar_profile_h7/native-tar.mjs','planning/nativejournal17/native-cold17.mjs':'planning/betarc01/active/native-current08.mjs','pilot/apstream40/definitions.mjs':'pilot/field02/flight/vendor/apstream40-definitions.mjs','planning/nativejournal17/native-unused17.mjs':'planning/betaandroid02/native-unused.mjs','planning/betarc01/active/native-unused08.mjs':'planning/betaandroid02/native-unused.mjs'}
ALIASES['planning/betarc01/runtime/product-companion-rc01.mjs']='planning/betasimrc02/runtime-betasim25-repair02/node/companion.mjs'
ALIASES['planning/nativejournal17/runtime/verified-loader.mjs']='planning/betasimrc02/runtime-betasim25-repair02/node/verified-loader.mjs'
# New profile has no legacy g107/g108 inheritance; use the generic original-byte verifier.
ALIASES.pop('planning/nativejournal17/native-cold17.mjs',None)
_GRAPH_FILE = PACKAGE_ROOT / 'assets/product-input-closure.json'
GRAPH_PATH = 'source/aeris_runtime/assets/product-input-closure.json'
R1_GRAPH = 'evidence/nativejournal17/candidates/bf9139b37d36a773cf4403f6f392b4035a5554a37a615e541d354042629ea9f3/' + GRAPH_PATH
R1_GRAPH_SHA = '1251c64456698e81f8a5d80df9e404ca83d28fa075362acbf48e174f81ed6d3e'
GRAPH_DELTA_FORMAT = 'aeris-r2-product-input-delta'
GRAPH_LISTS = ('entrypoints', 'readInputs', 'moduleInputs')
GRAPH_MAPS = ('pins', 'aliases')
GRAPH_MAX = 128 * 1024
PATTERN=re.compile(r'''(?:\bfrom\s*|\bimport\s*\(\s*|\bimport\s*)(["'])([^"']+)\1''')
def need(v,name):
 if not v:raise ValueError('PRODUCT_INPUT_'+name)
def safe(name):
 need(type(name)is str and not Path(name).is_absolute()and'..'not in Path(name).parts and'\\'not in name,'RELATIVE_PATH');return name
def digest(path):
 h=hashlib.sha256()
 with path.open('rb')as f:
  for b in iter(lambda:f.read(2**20),b''):h.update(b)
 return h.hexdigest()


def graph_bytes(value):
 return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()


def graph_original(path, expected=None):
 path = Path(path).absolute()
 def identity(info):
  return (info.st_dev, info.st_ino, info.st_mode, info.st_size, info.st_mtime_ns, info.st_ctime_ns)
 need(not any(part.is_symlink() for part in (path, *path.parents)), 'GRAPH_ORIGINAL_NO_ALIAS')
 descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
 with os.fdopen(descriptor, 'rb') as stream:
  before = os.fstat(stream.fileno())
  need(stat.S_ISREG(before.st_mode) and before.st_size <= GRAPH_MAX, 'GRAPH_ORIGINAL_BOUND')
  raw = stream.read(GRAPH_MAX + 1)
  after = os.fstat(stream.fileno())
 need(len(raw) == before.st_size and identity(before) == identity(after) == identity(path.lstat()), 'GRAPH_ORIGINAL_STABLE')
 need(expected is None or hashlib.sha256(raw).hexdigest() == expected, 'GRAPH_ORIGINAL_SHA')
 return raw


def graph_base():
 raw = graph_original(repository() / R1_GRAPH, R1_GRAPH_SHA)
 return json.loads(raw.replace(b'runtime-betasim25-repair01', b'runtime-betasim25-repair02'))


def pack_graph(graph):
 """Represent the new graph as changes to one pinned R1 artifact."""
 base = graph_base()
 fixed = set(base) - set(GRAPH_LISTS) - set(GRAPH_MAPS)
 need(set(graph) == set(base) and all(base[key] == graph[key] for key in fixed), 'GRAPH_DELTA_FIXED_FIELDS')
 lists = {key: {'add': sorted(set(graph[key]) - set(base[key])),
                'remove': sorted(set(base[key]) - set(graph[key]))} for key in GRAPH_LISTS}
 maps = {key: {'set': {name: item for name, item in graph[key].items() if base[key].get(name) != item},
               'remove': sorted(set(base[key]) - set(graph[key]))} for key in GRAPH_MAPS}
 return graph_bytes({'format': GRAPH_DELTA_FORMAT, 'version': 1, 'lists': lists, 'maps': maps,
                     'logicalSHA256': hashlib.sha256(graph_bytes(graph)).hexdigest()}) + b'\n'


def read_graph(path=_GRAPH_FILE, expected_raw_sha256=None):
 raw = graph_original(path, expected_raw_sha256)
 value = json.loads(raw)
 if value.get('format') != GRAPH_DELTA_FORMAT:
  return value
 need(set(value) == {'format', 'version', 'lists', 'maps', 'logicalSHA256'}
      and type(value['version']) is int and value['version'] == 1
      and set(value['lists']) == set(GRAPH_LISTS) and set(value['maps']) == set(GRAPH_MAPS)
      and raw == graph_bytes(value) + b'\n', 'GRAPH_DELTA_SCHEMA')
 graph = graph_base()
 for key in GRAPH_LISTS:
  delta = value['lists'][key]
  need(set(delta) == {'add', 'remove'}, 'GRAPH_DELTA_LIST_SCHEMA')
  graph[key] = sorted((set(graph[key]) - set(delta['remove'])) | set(delta['add']))
 for key in GRAPH_MAPS:
  delta = value['maps'][key]
  need(set(delta) == {'set', 'remove'}, 'GRAPH_DELTA_MAP_SCHEMA')
  graph[key] = {**{name: item for name, item in graph[key].items() if name not in delta['remove']}, **delta['set']}
 logical = graph_bytes(graph)
 need(graph['pins'].get(R1_GRAPH) == R1_GRAPH_SHA and len(logical) <= GRAPH_MAX
      and hashlib.sha256(logical).hexdigest() == value['logicalSHA256']
      and raw == pack_graph(graph), 'GRAPH_DELTA_EXACT_RECONSTRUCTION')
 return graph


class LogicalGraph:
 """Existing runtime consumers read the canonical logical closure."""

 def read_bytes(self):
  return graph_bytes(read_graph()) + b'\n'


CONTRACT = LogicalGraph()
def code_positions(source):
 # Only keyword starts outside comments/quoted projection strings count. The
 # runtime module loader still rejects every actually loaded unheld module.
 out=bytearray(len(source));state=None;i=0
 while i<len(source):
  c=source[i];n=source[i:i+2]
  if state in("'",'"','`'):
   if c=='\\':i+=2;continue
   if c==state:state=None
  elif state=='line':
   if c=='\n':state=None
  elif state=='block':
   if n=='*/':state=None;i+=2;continue
  elif n=='//':state='line';i+=2;continue
  elif n=='/*':state='block';i+=2;continue
  elif c in("'",'"','`'):state=c
  else:out[i]=1
  i+=1
 return out
def discover(entrypoints,read_inputs):
 repo=repository();todo=list(entrypoints);seen={};modules=[];reads=sorted(set(map(safe,read_inputs)));need(0<len(todo)<=8 and len(reads)<=512,'FINITE_ENTRY_ASSET_SET')
 while todo:
  name=safe(todo.pop());name=ALIASES.get(name,name)
  if name in seen:continue
  need(len(seen)<1024,'MODULE1024_BOUND');path=repo/name;need(not any(p.is_symlink()for p in(path,*path.parents))and path.is_file(),'MISSING_OR_SYMLINK:'+name);seen[name]=digest(path);modules.append(name)
  if path.suffix not in('.mjs','.js'):continue
  need(path.stat().st_size<=2**20,'MODULE1MIB');source=path.read_text();positions=code_positions(source)
  for match in PATTERN.finditer(source):
   if not positions[match.start()]:continue
   spec=match[2]
   if spec.startswith('node:'):continue
   if spec.startswith('.'):
    actual=(path.parent/spec).resolve();need(actual.is_relative_to(repo),'IMPORT_OUTSIDE_REPO');todo.append(str(actual.relative_to(repo)))
   elif spec.startswith('file:'):raise ValueError('PRODUCT_INPUT_DYNAMIC_FILE_URL_REQUIRES_DECLARATION:'+name)
   elif spec.startswith('data:'):raise ValueError('PRODUCT_INPUT_DATA_MODULE_NOT_ALLOWED:'+name)
   else:raise ValueError('PRODUCT_INPUT_EXTERNAL_IMPORT_NOT_DECLARED:'+name+':'+spec)
 for name in reads:
  path=repo/name;need(not any(p.is_symlink()for p in(path,*path.parents))and path.is_file(),'ASSET_MISSING_OR_SYMLINK:'+name);seen[name]=digest(path)
 charged=charged_artifacts(repo,reads,seen)
 return {'format':'aeris-betasim-product-readonly-closure','version':1,'entrypoints':sorted(set(entrypoints)),'readInputs':reads,'aliases':dict(ALIASES),'moduleInputs':sorted(modules),'pins':dict(sorted(seen.items())),'outsideArtifactReadOnly':not bool(charged),'newChargedArtifacts':charged,'dynamicDataModulesAllowed':False,'claimsActualAcceptance':False}
def charged_artifacts(repo,reads,pins):
 """New helper bytes are immutable charged artifacts, never old input credit.

 Portable manifests retain names/hash/length only. Physical CAS identity and
 the existing cumulative32MiB cap are checked from the current host originals.
 """
 prefix='planning/betasimrc02/g3live/native/'
 names=(prefix+'native-g3.jar',prefix+'helper-build.json')
 present=[(repo/name).exists()for name in names]
 if not any(present):return {}
 need(all(present),'NEW_HELPER_PUBLICATION_INCOMPLETE_NO_SEAL')
 need(all(name in reads and name in pins for name in names),'NEW_HELPER_BOTH_ARTIFACTS_EXPLICITLY_HELD')
 result={}
 for name in names:
  source=repo/name;st=source.stat();h=pins[name];relative='evidence/nativejournal17/candidates/objects/'+h;cas=repo/relative
  need(source.is_file()and not source.is_symlink()and stat.S_ISREG(st.st_mode)and not st.st_mode&0o222,'NEW_HELPER_IMMUTABLE_ARTIFACT:'+name)
  need(cas.is_file()and not any(q.is_symlink()for q in[cas,*cas.parents])and digest(cas)==h,'NEW_HELPER_CAS_EXACT_SHA:'+name)
  target=cas.stat();need((st.st_dev,st.st_ino)==(target.st_dev,target.st_ino)and not target.st_mode&0o222,'NEW_HELPER_ALREADY_CHARGED_CAS_IDENTITY:'+name)
  result[name]={'sha256':h,'bytes':st.st_size,'CASObjectPath':relative,'classification':'NEW_CUMULATIVE_ARTIFACT32M_ALREADY_CHARGED_NOT_READONLY_EXEMPTION'}
 from .candidate import allocated_artifact_union
 need(allocated_artifact_union(repo/'evidence/nativejournal17/candidates')<=40*2**20,'NEW_HELPER_CUMULATIVE_ARTIFACT40M')
 return result

def validate(value=None):
 value=read_graph()if value is None else value
 need(type(value)is dict and value.get('format')=='aeris-betasim-product-readonly-closure'and value.get('version')==1,'SCHEMA');actual=discover(value['entrypoints'],value['readInputs']);need(value==actual,'EXACT_TRANSITIVE_GRAPH_OR_ASSET_DRIFT');return actual
