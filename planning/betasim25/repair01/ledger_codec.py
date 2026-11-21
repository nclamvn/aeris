"""Pure proposed R1 ledger representation, not installed in any runtime.

Hash paths are factored losslessly, not compressed. Physical bounds are measured
on the resulting canonical bytes. A semantic digest is integrity DATA, not a
writer permit. Every old row remains present; counters and credits are untouched.
"""
import base64,hashlib,json,re

PHYSICAL_MAX=65536
SEMANTIC_MAX=262144
FORMAT='aeris-metadata-ledger-path-factoring'
PATH=re.compile(r'(sessions/[A-Za-z0-9_-]{1,64}/lifecycle-proofs/)([a-f0-9]{64})\.json\.pending')

def need(ok,code):
    if not ok:raise ValueError('LEDGER_CODEC_'+code)

def canonical(value):
    return json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()+b'\n'

def _uint(value,code):
    need(type(value)is int and 0<=value<2**63,code)
    return value

def _unique(pairs):
    value={}
    for key,item in pairs:
        need(key not in value,'DUPLICATE_JSON_FIELD');value[key]=item
    return value

def _strict(raw):
    def constant(value):raise ValueError('LEDGER_CODEC_NONFINITE:'+value)
    value=json.loads(raw,object_pairs_hook=_unique,parse_constant=constant)
    need(type(value)is dict and canonical(value)==raw,'CANONICAL_ORIGINAL')
    return value

def _row(row):
    need(type(row)is dict and set(row)=={'owner','bytes'}and type(row['owner'])is str and re.fullmatch('[a-z_]{1,32}',row['owner'])is not None,'HIGHWATER_ROW')
    _uint(row['bytes'],'HIGHWATER_EXACT_INTEGER')

def encode_semantic(value):
    need(type(value)is dict and value.get('format')=='aeris-metadata-budget'and type(value.get('version'))is int and value['version']==3,'SEMANTIC_SCHEMA')
    original=canonical(value);need(len(original)<=SEMANTIC_MAX,'SEMANTIC_BOUND')
    hwm=value.get('fileHighWater');need(type(hwm)is dict,'HIGHWATER_MAPPING')
    groups={};plain={}
    for path,row in sorted(hwm.items()):
        need(type(path)is str and 0<len(path)<=512 and not path.startswith('/')and '..'not in path.split('/')and '\x00'not in path,'HIGHWATER_PATH')
        _row(row);match=PATH.fullmatch(path)
        if match is None:
            plain[path]=dict(row);continue
        prefix,digest=match.groups();group=groups.setdefault(prefix,[])
        token=base64.urlsafe_b64encode(bytes.fromhex(digest)).rstrip(b'=').decode('ascii')
        group.append([token,row['owner'],row['bytes']])
    data={k:v for k,v in value.items()if k!='fileHighWater'}
    physical={'format':FORMAT,'version':1,'semanticBytes':len(original),
        'semanticSHA256':hashlib.sha256(original).hexdigest(),'data':data,
        'highWaterGroups':[{'prefix':prefix,'suffix':'.json.pending','rows':rows}for prefix,rows in sorted(groups.items())],
        'plainHighWater':plain}
    raw=canonical(physical);need(len(raw)<=PHYSICAL_MAX,'PHYSICAL_64K_BOUND')
    return raw

def decode_original(raw):
    need(type(raw)is bytes and len(raw)<=PHYSICAL_MAX,'PHYSICAL_64K_BOUND')
    value=_strict(raw)
    if value.get('format')=='aeris-metadata-budget':
        need(type(value.get('version'))is int and value['version']==3,'LEGACY_VERSION')
        return value
    need(set(value)=={'format','version','semanticBytes','semanticSHA256','data','highWaterGroups','plainHighWater'}and value['format']==FORMAT and type(value['version'])is int and value['version']==1,'PHYSICAL_SCHEMA')
    n=_uint(value['semanticBytes'],'SEMANTIC_EXACT_INTEGER');need(n<=SEMANTIC_MAX,'SEMANTIC_BOUND')
    need(type(value['semanticSHA256'])is str and re.fullmatch('[a-f0-9]{64}',value['semanticSHA256'])is not None,'SEMANTIC_SHA')
    data=value['data'];need(type(data)is dict and data.get('format')=='aeris-metadata-budget'and type(data.get('version'))is int and data['version']==3 and 'fileHighWater'not in data,'SEMANTIC_DATA_SCHEMA')
    plain=value['plainHighWater'];need(type(plain)is dict and type(value['highWaterGroups'])is list,'HIGHWATER_CONTAINERS')
    hwm={}
    for path,row in plain.items():
        need(type(path)is str and 0<len(path)<=512 and not path.startswith('/')and '..'not in path.split('/')and '\x00'not in path and PATH.fullmatch(path)is None,'PLAIN_PATH_CANONICAL_DOMAIN')
        _row(row);hwm[path]=dict(row)
    prefixes=[]
    for group in value['highWaterGroups']:
        need(type(group)is dict and set(group)=={'prefix','suffix','rows'}and group['suffix']=='.json.pending'and type(group['prefix'])is str and re.fullmatch('sessions/[A-Za-z0-9_-]{1,64}/lifecycle-proofs/',group['prefix'])is not None,'GROUP_SCHEMA_PREFIX')
        prefix=group['prefix'];need(prefix not in prefixes,'DUPLICATE_PREFIX');prefixes.append(prefix)
        need(type(group['rows'])is list and group['rows'],'NONEMPTY_ROWS')
        digests=[]
        for row in group['rows']:
            need(type(row)is list and len(row)==3 and type(row[0])is str and re.fullmatch('[A-Za-z0-9_-]{43}',row[0])is not None,'GROUP_ROW_SCHEMA')
            try:digest=base64.b64decode(row[0]+'=',altchars=b'-_',validate=True)
            except (ValueError,TypeError)as error:raise ValueError('LEDGER_CODEC_DIGEST_ENCODING')from error
            need(len(digest)==32 and base64.urlsafe_b64encode(digest).rstrip(b'=').decode()==row[0],'CANONICAL_DIGEST_ENCODING')
            path=prefix+digest.hex()+'.json.pending';need(path not in hwm,'DUPLICATE_FULL_PATH')
            entry={'owner':row[1],'bytes':row[2]};_row(entry);hwm[path]=entry;digests.append(digest.hex())
        need(digests==sorted(digests),'SORTED_ORIGINAL_PATHS')
    need(prefixes==sorted(prefixes),'SORTED_PREFIXES')
    semantic={**data,'fileHighWater':hwm};original=canonical(semantic)
    need(len(original)==n and hashlib.sha256(original).hexdigest()==value['semanticSHA256'],'SEMANTIC_ORIGINAL_LENGTH_SHA')
    return semantic
