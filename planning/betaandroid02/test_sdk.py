"""Mock boot/command observations; actual genesis bytes remain source-bound."""
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import copy,json,os,sys,unittest
R=Path(__file__).resolve().parents[2];S=R/'planning/betaandroid01/runtime/source';os.environ['AERIS_REPOSITORY_ROOT']=str(R);sys.path[:0]=[str(S),str(R)]
from aeris_runtime.fresh_qualification import anchor,verify_sdk,original
from aeris_runtime.status15_reader import command
from planning.betaandroid01.fresh import runner as p
from planning.betaandroid01.fresh.replay import replay_private_tar
from aeris_runtime.release_plan_h13 import role
class SDK(unittest.TestCase):
 def setUp(self):
  self.a=anchor();doc=json.loads((R/self.a['coldReport']).read_bytes());tarref=next(x['ref']for x in doc['originals']if x['name']=='initial-private-tar');_,_,_,self.raw=command(R/self.a['store'],tarref)
  self.boot='11111111-1111-4111-8111-111111111111';self.facts=f'directory {self.a["privateUID"]} {self.a["privateUID"]} 99\n'.encode()
  self.owner=SimpleNamespace(root=R/'evidence/betarc01'/role('sdk-first')['slot'],digest='c'*64,manifest={'native':{'APK_SHA256':self.a['APK_SHA256']}},case={'device':SimpleNamespace(root=R/self.a['store'],adb='/opt/homebrew/share/android-commandlinetools/platform-tools/adb')})
  self.v={'candidateSHA256':'c'*64,'APK_SHA256':self.a['APK_SHA256'],'nativeSourceSHA256':self.a['nativeSourceSHA256'],'role':'sdk-first','kernelBootUUID':self.boot,'activityStarted':False,'APStarted':False,'authorityRestorable':False,'privateTARRef':'tar','coldAfterRef':'cold',
   'replay':replay_private_tar(self.raw,self.a['privateTARSHA256'],self.a['authorizationSHA256'],self.a['registryHead']),
   'samples':[{'offsetSeconds':o,'targetHostNs':1000+o*10**9,'refs':{k:f'{o}:{k}'for k in('boot','cold','user','profile','path','apk','stat')}}for o in(0,30)]}
 def observed(self,owner,ref,args):
  key=ref.split(':')[-1];at=1000+(30*10**9 if ref.startswith('30:')else 0)
  values={'boot':(self.boot+'\n').encode(),'cold':b'ABSENT\n','user':b'0\n','profile':b'aeris-beta-m1\n','path':('package:'+self.a['baseAPK']+'\n').encode(),'apk':(self.a['APK_SHA256']+'  '+self.a['baseAPK']+'\n').encode(),'stat':self.facts,'tar':self.raw}
  return{'startedHostNs':at},values[key]
 def verify(self):
  with patch('aeris_runtime.fresh_qualification.original',self.observed):return verify_sdk(self.owner,{'freshSDK':self.v})
 def test_mock_valid_bound_to_real_genesis(self):self.assertTrue(self.verify()['originalPrivateBytesConserved'])
 def test_wrong_uid(self):
  self.facts=b'directory 10141 10141 99\n'
  with self.assertRaises(ValueError):self.verify()
 def test_wrong_candidate(self):
  self.v['candidateSHA256']='d'*64
  with self.assertRaises(ValueError):self.verify()
 def test_authority_restore_refused(self):
  self.v['authorityRestorable']=True
  with self.assertRaises(ValueError):self.verify()
 def test_activity_refused(self):
  self.v['activityStarted']=True
  with self.assertRaises(ValueError):self.verify()
 def test_ap_refused(self):
  self.v['APStarted']=True
  with self.assertRaises(ValueError):self.verify()
 def test_reused_boot_refused(self):
  self.boot=self.a['kernelBootUUID'];self.v['kernelBootUUID']=self.boot
  with self.assertRaises(ValueError):self.verify()
 def test_shortened_sample_interval_refused(self):
  self.v['samples'][1]['targetHostNs']-=1
  with self.assertRaises(ValueError):self.verify()
 def test_real_original_join(self):
  doc=json.loads((R/self.a['coldReport']).read_bytes());ref=next(x['ref']for x in doc['originals']if x['name']=='boot');_,raw=original(self.owner,ref,['shell','cat','/proc/sys/kernel/random/boot_id']);self.assertEqual(raw.decode().strip(),self.a['kernelBootUUID'])
 def test_real_command_cannot_be_relabelled(self):
  doc=json.loads((R/self.a['coldReport']).read_bytes());ref=next(x['ref']for x in doc['originals']if x['name']=='boot')
  with self.assertRaises(ValueError):original(self.owner,ref,['shell','am','start','bad'])
if __name__=='__main__':unittest.main()
