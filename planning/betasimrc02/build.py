"""Derive a small set of adapters; never copies a project, creates AVD or signs."""
from pathlib import Path
import hashlib,json

ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
S=ROOT/'planning/betaandroid01/runtime/source/aeris_runtime'
def write(p,raw):
 p.parent.mkdir(parents=True,exist_ok=True)
 with p.open('x')as f:f.write(raw)
def replace(raw,a,b):
 if raw.count(a)!=1:raise ValueError('RC02_DERIVE_EXACT:'+a[:80])
 return raw.replace(a,b,1)
def main():
 old=json.loads((ROOT/'planning/betasimrc01/campaign.json').read_bytes());rows={s['id']:s for s in old['steps']}
 ids=['install','cold-first','cold-second','native-journey','archive-native','short-polygon','short-corridor','polygon-1','archive-auto-first','polygon-2','polygon-3','corridor-1','archive-auto-second','corridor-2','corridor-3','archive-auto-third','link-loss','ap-reboot','app-restart','integrated-600']
 slots=['m2601','m2602','m2603','g501','m2604','g511','g512','g521','m2605','g522','g523','g524','m2606','g525','g526','m2607','g531','g532','g533','g541']
 steps=[]
 for name,slot in zip(ids,slots):
  base=rows.get(name,dict(id=name,gate='G2',kind='archive-unused',seconds=180,generations=0))
  row={**base,'slot':slot,'run':'beta-rc01-rc02-'+name}
  if row['kind']=='archive-unused':row['selectedCount']=2 if name=='archive-native'else 6 if name in('archive-auto-first','archive-auto-second')else 4
  if name.startswith(('polygon-','corridor-'))and name[-1].isdigit():row['corpus']='planning/betasimrc02/corpus/'+name+'.json'
  steps.append(row)
 v=dict(format='aeris-integrated-runtime-release',version=2,steps=steps,
  metadataRoot='evidence/betarc01/release-rc02',profileHome='.local/betaintegrated01/betasimrc02',
  profileSpec='planning/betasimrc02/fresh-emulator-spec.json',guards=old['guards'],
  artifactCapBytes=32*2**20,metadataCapBytes=100*2**20,repairReserve=2,
  automaticRetries=False,automaticArchive=False,authorityRestorable=False)
 write(S/'assets/integrated-release.json',json.dumps(v,sort_keys=True,separators=(',',':'))+'\n')
 # Future profile definition only. This does not create the data directory.
 spec=json.loads((ROOT/'planning/betaandroid01/runtime/fresh-emulator-spec.json').read_bytes())
 home=ROOT/v['profileHome'];avd=home/'avd/aeris-beta-m1.avd'
 spec['ANDROID_USER_HOME']=str(home);spec['AVD']=str(avd)
 index=f'avd.ini.encoding=UTF-8\npath={avd}\ntarget=android-33\n'.encode()
 spec['prerequisites']['avdIndex']={'path':str(avd.parent/'aeris-beta-m1.ini'),'sha256':hashlib.sha256(index).hexdigest()}
 write(HERE/'fresh-emulator-spec.json',json.dumps(spec,indent=2)+'\n')
 # Reuse original protocol/replay; derive only the profile-specific transport.
 raw=(ROOT/'planning/betaandroid01/fresh/avd_gate.py').read_text().replace('.local/betaintegrated01/fresh-registry17','.local/betaintegrated01/betasimrc02')
 write(HERE/'fresh/avd_gate.py',raw)
 raw=(ROOT/'planning/betaandroid01/fresh/admission.py').read_text().replace('SLOT = "m1905"','SLOT = "m2601"').replace('22 * MIB','32 * MIB').replace('OVER_22_MIB','OVER_32_MIB')
 write(HERE/'fresh/admission.py',raw)
 raw=(ROOT/'planning/betaandroid01/fresh/guarded_transport.py').read_text()
 raw=replace(raw,'from . import runner as protocol','from planning.betaandroid01.fresh import runner as protocol')
 raw=replace(raw,'from .runner import Contract, FreshInstallRunner, Original','from planning.betaandroid01.fresh.runner import Contract, FreshInstallRunner, Original')
 raw=replace(raw,'from .replay import read_index','from planning.betaandroid01.fresh.replay import read_index')
 raw=replace(raw,'for name in ("admission.py", "avd_gate.py", "guarded_transport.py", "runner.py", "replay.py"):', 'for name in ("admission.py", "avd_gate.py", "guarded_transport.py"):')
 raw=raw.replace('.local/betaintegrated01/fresh-registry17','.local/betaintegrated01/betasimrc02')
 write(HERE/'fresh/guarded_transport.py',raw)
 raw=(ROOT/'planning/betaandroid01/runtime/fresh.py').read_text().replace('planning.betaandroid01.fresh.guarded_transport','planning.betasimrc02.fresh.guarded_transport')
 write(HERE/'runtime/fresh.py',raw)
 raw=(ROOT/'planning/betarc01/active/owner.py').read_text()
 raw=replace(raw,"choices=('g201','g202','g203','g204','g301','g302','g303','g304','g401','g402')","choices=None")
 raw=replace(raw,"'corridor'if args.campaign_slot in('g203','g204')else'polygon'","'corridor'if KINDS[args.campaign_slot]=='corridor'else'polygon'")
 raw=replace(raw,"KINDS[args.campaign_slot]if args.campaign_slot.startswith('g3')else None","KINDS[args.campaign_slot]if KINDS[args.campaign_slot]in('link-loss','ap-reboot','native-restart')else None")
 write(HERE/'runtime/owner.py',raw)
 write(HERE/'runtime/scenario.py',(ROOT/'planning/betarc01/active/scenario.py').read_text())
 raw=(ROOT/'planning/betaandroid01/runtime/companion.mjs').read_text()
 write(HERE/'runtime/companion.mjs',raw)
 raw=(ROOT/'planning/betaandroid01/product/server-codec09c.mjs').read_text()
 raw=replace(raw,"from'./main-session-codec09c.mjs'","from'../../betaandroid01/product/main-session-codec09c.mjs'")
 raw=replace(raw,"import http from'node:http';","import{releaseFixture}from'../corpus.mjs';import http from'node:http';")
 raw=replace(raw,"input:sitlFixture(q.kind??'polygon')","input:releaseFixture(options.descriptor,q.kind??'polygon',sitlFixture)")
 write(HERE/'product/server-codec09c.mjs',raw)
 print(json.dumps({'roles':len(steps),'guardRepairReserve':2,'AVDCreated':False,'APKCreated':False}))
if __name__=='__main__':main()
