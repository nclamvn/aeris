from pathlib import Path
import importlib.util,json,re,sys
AREA=Path(__file__).resolve().parent;REPO=AREA.parents[1]
sys.path.insert(0,str(REPO/'planning/capture10'))
from sealed_selection import selection,BASE_PATH
ROLES=('fresh-install','sdk-first','sdk-second','native-gate','unused-maintenance','polygon')
SLOTS=('m6101','m6102','m6103','r973','m6104','r974')
with selection()as(base,source):
 def read(name):return source.get('aeris_runtime/'+name)or(BASE_PATH/'source/aeris_runtime'/name).read_bytes()
 def edit(name,fn):
  raw=fn(read(name).decode());compile(raw,name,'exec',dont_inherit=True);(AREA/'source'/name).write_text(raw)
 def exact(t,a,b):assert t.count(a)==1,(a,t.count(a));return t.replace(a,b)
 cfg=json.loads(source['aeris_runtime/assets/integrated-release.json']);cfg['steps']=cfg['steps'][:6]
 cfg.update(qualificationScope='SHORT_NATIVE_SITL_QUALIFICATION_V1',metadataRoot='evidence/betarc01/release-runtime-shortqual12',profileHome='.local/betaintegrated01/betasim-runtime-shortqual12',profileSpec='planning/shortqual12/runtime/emulator-spec.json')
 for step,slot in zip(cfg['steps'],SLOTS,strict=True):step.update(slot=slot,run=step['run'].replace('capture10','shortqual12'))
 (AREA/'source/assets').mkdir(exist_ok=True);(AREA/'source/assets/integrated-release.json').write_text(json.dumps(cfg,sort_keys=True,separators=(',',':'))+'\n')
 def integrated(t):
  t=t.replace('capture10','shortqual12');t=exact(t,"len(steps)==15,'FULL_SEQUENCE'","len(steps)==6 and v.get('qualificationScope')=='SHORT_NATIVE_SITL_QUALIFICATION_V1','EXACT_SHORT_QUALIFICATION_SCOPE'")
  t=re.sub(r'^ expected=.+$'," expected=['install','cold-first','cold-second','native-journey','archive-native','short-polygon']",t,flags=re.M)
  return t
 edit('integrated_release.py',integrated)
 edit('polygon_admission.py',lambda t:re.sub(r'^ROLES = .+$','ROLES = '+repr(ROLES),re.sub(r'^SLOTS = .+$','SLOTS = '+repr(SLOTS),t.replace('capture10','shortqual12'),flags=re.M),flags=re.M).replace('len(rows) == 15','len(rows) == 6'))
 edit('storage_profile.py',lambda t:exact(t,"_need(set(order)==set(GUARDIAN_NORMAL_KIB),'FINITE_ROLE_MEMBERSHIP')","_need(tuple(order)==('fresh-install','sdk-first','sdk-second','native-gate','unused-maintenance','polygon') and set(order)<=set(GUARDIAN_NORMAL_KIB),'EXACT_SHORT_ROLE_MEMBERSHIP')"))
 edit('escrow_codec.py',lambda t:exact(exact(t,"len(c.slots)in(15,21)","(len(c.slots)in(15,21) or c.slots==('m6101','m6102','m6103','r973','m6104','r974'))"),"len(plan['steps'])in(15,21)","(len(plan['steps'])in(15,21) or len(plan['steps'])==6 and plan.get('qualificationScope')=='SHORT_NATIVE_SITL_QUALIFICATION_V1' and tuple(r['id']for r in plan['steps'])==('install','cold-first','cold-second','native-journey','archive-native','short-polygon'))"))
 def metadata(t):
  t=exact(t,"need(len(plan['steps'])==15,'ESCROW_EXACT_21_ROLE_CATALOGUE')","need(len(plan['steps'])==15 or len(plan['steps'])==6 and plan.get('qualificationScope')=='SHORT_NATIVE_SITL_QUALIFICATION_V1','ESCROW_EXACT_SELECTED_ROLE_CATALOGUE')")
  t=exact(t,"return campaign_file_future(completed=completed,","return campaign_file_future(role_count=len(plan['steps']),completed=completed,")
  t=t.replace('at<15','at<len(context.roles)').replace('at==15','at==len(context.roles)')
  return t
 edit('metadata_campaign.py',metadata)
 def resource(t):
  t=t.replace("len(self.roles)==15 and len(set(self.roles))==15 and len({x[0]for x in self.roles})==15 and len({x[1]for x in self.roles})==15", "len(self.roles)in(6,15) and len(set(self.roles))==len(self.roles) and len({x[0]for x in self.roles})==len(self.roles) and len({x[1]for x in self.roles})==len(self.roles)")
  t=exact(t,'def campaign_file_future(*,completed=0,','def campaign_file_future(*,role_count=15,completed=0,')
  start=t.index('def campaign_file_future');end=t.index('def campaign_producer_obligation',start);section=t[start:end]
  section=section.replace('0<=completed<=15','0<=completed<=role_count').replace('0<=snapshots<=31','0<=snapshots<=2*role_count+1').replace('range(15)','range(role_count)').replace('len(authority_hold_blocks)==15','len(authority_hold_blocks)==role_count').replace('remaining=15-completed','remaining=role_count-completed').replace('(31-snapshots)','(2*role_count+1-snapshots)')
  section=section.replace(' need(type(completed)'," need(type(role_count)is int and role_count in(6,15),'CUT_PLAN_SOURCE_ROLE_COUNT')\n need(type(completed)")
  return t[:start]+section+t[end:]
 edit('resource_model.py',resource)
 def publications(t):
  t=t.replace("PREFIX='capture10'","PREFIX='shortqual12'").replace('len(self.required_masks)==15','len(self.required_masks)==len(self.roles)')
  t=t.replace("len(self.roles)==15 and len(set(self.roles))==15 and len({r for r,s in self.roles})==15 and len({s for r,s in self.roles})==15", "tuple(self.roles)==(('fresh-install','m6101'),('sdk-first','m6102'),('sdk-second','m6103'),('native-gate','r973'),('unused-maintenance','m6104'),('polygon','r974'))")
  return t
 edit('control_publications.py',publications)
 print('Scoped source overlay prepared',ROLES)
