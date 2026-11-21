"""Authorized finite release model. Produces a new overlay; never edits its parents."""
import ast
import json
from pathlib import Path
import re
from source_delta import apply as admission_delta
from schedule import ORDER

AREA=Path(__file__).resolve().parent
REPO=AREA.parents[1]
SLOTS=('m5301','m5302','m5303','r917','m5304','r918','r919','m5305','r920','r921','m5306','m5307','r922','m5308','r923')
PREFIX='beta-sim-integrated02'
RUNTIME='runtime-r1'
ARTIFACT_CAP=40*2**20+404*1024
DIAGNOSTICS=3*148*1024


def canonical(value):return(json.dumps(value,sort_keys=True,separators=(',',':'))+'\n').encode()

def exact(raw,before,after):
    if raw.count(before)!=1:raise ValueError('MODEL15_PREIMAGE:'+before[:96])
    return raw.replace(before,after,1)


def apply(parent,base):
    source=admission_delta(parent)
    def get(module):
        key='aeris_runtime/'+module+'.py'
        return source[key].decode() if key in source else (base/'source'/key).read_text()
    def put(module,text):
        compile(text,module,'exec',dont_inherit=True)
        source['aeris_runtime/'+module+'.py']=text.encode()
    def edit(module,before,after):put(module,exact(get(module),before,after))
    cfg=json.loads(source['aeris_runtime/assets/integrated-release.json'])
    aliases={'install':'fresh-install','cold-first':'sdk-first','cold-second':'sdk-second',
      'native-journey':'native-gate','archive-native':'unused-maintenance','short-polygon':'polygon',
      'short-corridor':'corridor','app-restart':'native-restart','integrated-600':'integrated',
      'ap-reboot-observation':'ap-observation'}
    indexed={aliases.get(row['id'],row['id']):row for row in cfg['steps']}
    cfg['steps']=[dict(indexed[name],slot=slot,run='beta-rc01-'+PREFIX+'-'+indexed[name]['id'])
                  for name,slot in zip(ORDER,SLOTS,strict=True)]
    active=0
    for row in cfg['steps']:
        if row['kind']=='archive-unused':row['selectedCount']=active;active=0
        else:active+=row['generations']
        assert active+2<=8
    assert active==2
    cfg['metadataRoot']='evidence/betarc01/release-runtime-'+PREFIX
    cfg['profileHome']='.local/betaintegrated01/betasim-runtime-'+PREFIX
    cfg['profileSpec']='planning/beta-sim-integrated02/'+RUNTIME+'/emulator-spec.json'
    # The original 40-MiB base-pool cap remains separate from the authorized
    # aggregate wrapper/overlay cap. Both are enforced by their existing gates.
    source['aeris_runtime/assets/integrated-release.json']=canonical(cfg)
    text=get('integrated_release')
    text=exact(text,'len(steps)==21','len(steps)==15')
    start=text.index(' expected=');end=text.index(" need([s['id']",start)
    text=text[:start]+' expected='+repr([row['id']for row in cfg['steps']])+'\n'+text[end:]
    text=exact(text,'and active==6','and active==2')
    put('integrated_release',text)
    # Schema cardinalities follow the authorized exact catalogue, retaining the
    # existing codec and allocation upper bounds wherever they are physical caps.
    substitutions={
      'control_publications':{'==21':'==15','<=21':'<=15','[0]*21':'[0]*15'},
      'escrow_codec':{"len(plan['steps'])==21":"len(plan['steps'])==15",'len(set(slots))==21':'len(set(slots))==15','len(c.slots)==21':'len(c.slots)==15',"integer(v['sequence'],42":"integer(v['sequence'],30","integer(v['completed'],21":"integer(v['completed'],15","v['completed']<21":"v['completed']<15",'index<21':'index<15'},
      'metadata_campaign':{"len(plan['steps'])==21":"len(plan['steps'])==15",'at<21':'at<15','at==21':'at==15','min(at,20)':'min(at,14)','range(43)':'range(31)',"prior['completed']<21":"prior['completed']<15"},
      'resource_model':{'==21':'==15','<=21':'<=15','<=43':'<=31','range(21)':'range(15)','21-completed':'15-completed','43-snapshots':'31-snapshots','remaining_roles=21':'remaining_roles=15'},
    }
    for name,swaps in substitutions.items():
        text=get(name)
        for old,new in swaps.items():
            if old not in text:raise ValueError('MODEL15_MISSING_CARDINALITY:'+name+':'+old)
            text=text.replace(old,new)
        put(name,text)
    # Retained escrows use their original 21-slot typed context. Reading those
    # byte streams must remain valid while new write authority uses exact15.
    text=get('escrow_codec')
    for old,new in {
        "len(plan['steps'])==15":"len(plan['steps'])in(15,21)",
        'len(set(slots))==15':'len(set(slots))==len(slots)',
        'len(c.slots)==15':'len(c.slots)in(15,21)',
        "integer(v['sequence'],30":"integer(v['sequence'],2*len(c.slots)",
        "integer(v['completed'],15":"integer(v['completed'],len(c.slots)",
        "v['completed']<15":"v['completed']<len(c.slots)",
        'index<15':'index<len(c.slots)',
    }.items():text=exact(text,old,new)
    put('escrow_codec',text)
    text=get('polygon_admission')
    text=re.sub(r'^ROLES = .*$', 'ROLES = '+repr(ORDER),text,flags=re.M)
    text=re.sub(r'^SLOTS = .*$', 'SLOTS = '+repr(SLOTS),text,flags=re.M)
    text=exact(text,'rows[:6] == tuple(zip(ROLES, SLOTS)) and len(rows) == 21','rows == tuple(zip(ROLES, SLOTS)) and len(rows) == 15')
    put('polygon_admission',text)
    text=get('storage_profile')
    tree=ast.parse(text)
    value=next(node for node in tree.body if isinstance(node,ast.Assign)and any(isinstance(t,ast.Name)and t.id=='GUARDIAN_NORMAL_KIB'for t in node.targets))
    original=ast.literal_eval(value.value);selected={role:original[role]for role in ORDER}
    lines=text.splitlines(keepends=True);text=''.join(lines[:value.lineno-1])+ 'GUARDIAN_NORMAL_KIB='+repr(selected)+'\n'+''.join(lines[value.end_lineno:])
    text=exact(text,'len(GUARDIAN_NORMAL_KIB)==21 and sum(GUARDIAN_NORMAL_KIB.values())==2192','len(GUARDIAN_NORMAL_KIB)==15 and sum(GUARDIAN_NORMAL_KIB.values())==1472')
    put('storage_profile',text)
    put('raw_retention',re.sub(r'^ROLE_RUNS = .*$', 'ROLE_RUNS = '+repr({r['slot']:r['run']for r in cfg['steps']}),get('raw_retention'),flags=re.M))
    # Publish consistent model paths. The renamed scopes are all new and must
    # be absent before actor admission. Historical identities stay unmodified.
    for key,data in list(source.items()):
        if key.startswith('aeris_runtime/')or key in('emulator-spec.json','avd-index.ini'):
            data=data.replace(b'betasim25-repair05',PREFIX.encode()).replace(b'planning/beta-clean-01/a9/emulator-spec.json',cfg['profileSpec'].encode())
            source[key]=data
    from driver_delta import apply as driver_delta
    source['aeris_runtime/runtime_zip.py']=driver_delta(source['aeris_runtime/runtime_zip.py'])
    text=get('inventory')
    text=exact(text, 'role not in tuple(rows)[:6]', 'role not in tuple(rows)')
    text=exact(text,"'release-runtime-betasim25-repair04')","'release-runtime-betasim25-repair04','release-runtime-betasim25-repair05')")
    text=exact(text,"'m5101'}))","'m5101','m5201'}))")
    put('inventory',text)
    for name,count in(('admission_supervisor',1),('runtime_zip',1),('fresh_transport',4)):
        text=get(name);old='84 * 1024'
        if text.count(old)!=count:raise ValueError('MODEL15_CAP_PREIMAGE:'+name)
        put(name,text.replace(old,'404 * 1024'))
    text=get('launch_namespace')
    text=exact(text,"('a8', 'betasim25-repair04', PARENT,","('a8', 'betasim25-repair04', '762c57d46eaf15ede9bc6dc1a7da830f08d3b471a91e604a2f736146b27670a6',")
    text=exact(text,"    )\n    repo = repository()","        ('a9', 'betasim25-repair05', '8b466a64e6a32f6eda692240b2c4e9fb9027efda5d15bc7e2e7de5e50421e1b8',\n         '7b1c90092bb97a8cc59eee0fd24e2cc6cd52cbad7c3e48220e8b72989fcfdedf'),\n    )\n    repo = repository()")
    # The first capsule failed readonly schema qualification before any slot.
    # Retain and charge those exact bytes, without inventing a runtime receipt.
    text=exact(text,'    return result\n',"""    draft = repo / 'planning/beta-sim-integrated02/runtime'
    raw, item = read_regular(draft / 'polygon-capsule.zip', 52 * 1024, immutable=True)
    require(sha(raw) == 'de6bd86c63633bd3e2b1ea17d5f1d133a78791836ace262870af97d9b488ce85', 'EXACT_RETAINED_PREACTOR_V0')
    with ZipFile(BytesIO(raw)) as archive:
        bootstrap = json.loads(archive.read('manifest.json'))['bootstrap']
    allocated = item.st_blocks * 512
    for filename, pin in bootstrap.items():
        require(filename in ('launcher.py','polygon_capsule.py'), 'RETAINED_V0_BOOTSTRAP')
        wrapper, item = read_regular(draft / filename, 16384, immutable=False)
        require(sha(wrapper) == pin, 'EXACT_RETAINED_V0_WRAPPER')
        allocated += item.st_blocks * 512
    result.append({'name':'integrated02-v0', 'sha256':sha(raw), 'artifactBytes':allocated,
                   'diagnosticActualBytes':0, 'spentAttempts':0, 'failedOwnerRefundBytes':0,
                   'status':'READONLY_SCHEMA_REFUSED_NO_RUNTIME_SLOT'})
    return result
""")
    put('launch_namespace',text)
    # Reflect the selected profile's own index pin after all path substitutions.
    import hashlib
    spec=json.loads(source['emulator-spec.json']);spec['prerequisites']['avdIndex']['sha256']=hashlib.sha256(source['avd-index.ini']).hexdigest()
    source['emulator-spec.json']=canonical(spec)
    # compatibility plan is created by the actual selected module in seal.py.
    return source
