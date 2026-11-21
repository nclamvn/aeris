"""Real command/receipt/ledger path, synthetic ADB process bytes only."""
import gc,json,os,sys,time,subprocess,tempfile
from pathlib import Path
from contextlib import ExitStack
from unittest.mock import patch
from selected import AREA,selection
REAL_POPEN=subprocess.Popen

def run(patched):
 with tempfile.TemporaryDirectory(prefix='.capture10-',dir=AREA)as temp,ExitStack()as stack:
  home=Path(temp);case=home/'m5901';case.mkdir();stack.enter_context(selection(patched))
  from aeris_runtime import metadata_budget as mb,metadata_campaign as mc,android
  stack.enter_context(patch.object(mb.MetadataBudget,'source_identity',lambda self:'1'*64))
  stack.enter_context(patch.object(mc,'metadata_root',lambda:home/'release'))
  budget=mb.MetadataBudget(case/'metadata-budget',inventory=lambda:{'metadataBytes':0},mock=True);assert budget.admit()['admitted']
  device=android.AndroidDevice('/mock/adb','emulator-5582',case/'sessions/capture10/android-api',budget=budget,observer_tag='AERIS_PRODUCT_STATUS')
  collisions=[];real_register=budget.register_failure_producer
  def register(producer):
   try:return real_register(producer)
   except ValueError as e:
    if str(e)=='FAILURE_RESERVED_NO_REENROLLMENT':
     old=budget._failure_producers.get(id(producer));collisions.append({'sameID':old is not None,'oldWeakrefDead':old is not None and old['producer']()is None,'sameLease':any(v['lease']==producer.lease for v in budget._failure_producers.values()),'oldLeaseStillInFlight':old is not None and old['lease']in budget.snapshot()['inFlight'],'newLease':producer.lease,'priorLease':None if old is None else old['lease']})
    raise
  budget.register_failure_producer=register
  calls=[]
  def popen(argv,**kw):
   calls.append(argv);return REAL_POPEN([sys.executable,'-B','-c',"import os;os.write(1,b'2000\\n')"],**kw)
  stack.enter_context(patch.object(android.subprocess,'Popen',popen))
  error=None
  for n in range(80):
   try:assert device.command(['shell','id','-u'],deadline_ns=time.monotonic_ns()+5_000_000_000,maximum_bytes=2048)==b'2000\n'
   except Exception as e:error=type(e).__name__+':'+str(e);break
   gc.collect()
  return {'patched':patched,'commandsDispatched':len(calls),'commandCount':device.sequence,'registryEntries':len(budget._failure_producers),'heldLeases':len(budget.snapshot()['inFlight']),'failure':error,'collisions':collisions,'scope':'ACTUAL_ANDROID_COMMAND_PIPES_ONCESTORE_MOCK_LEDGER_SYNTHETIC_ADB_OUTPUT'}
if __name__=='__main__':
 results=[run(False),run(True)];(AREA/'diagnosis.json').write_text(json.dumps(results,indent=2)+'\n');print(json.dumps(results))
