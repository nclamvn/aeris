"""Proposed pre-seal spec derivation. Pure DATA, never profile/actor authority.
A future assembler calls derive_spec with its actual central avd_gate contract;
then validates again before source closure. Existing sealed spec is never edited.
"""
from copy import deepcopy
from pathlib import Path
import hashlib,re

def need(value,code):
 if not value:raise ValueError('PROFILE_DERIVATION_'+code)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def validate_spec(spec,repo,gate):
 home,avd,sdk,image=gate._paths(repo)
 need(type(spec)is dict and spec.get('ANDROID_USER_HOME')==str(home)and spec.get('AVD')==str(avd)and spec.get('SDK')==str(sdk),'EXACT_PROFILE_PATHS')
 need(spec.get('argv')==gate.expected_argv(repo),'EXACT_ARGV')
 need(spec.get('AVDConfigSHA256')==sha(gate.expected_config(repo)),'CONFIG_DIGEST')
 prerequisites=spec.get('prerequisites');need(type(prerequisites)is dict,'PREREQUISITES')
 need(type(spec.get('ADB'))is str,'ADB_STRING')
 expected={'avdIndex':avd.parent/(gate.NAME+'.ini'),'emulator':sdk/'emulator/emulator','systemImage':image/'system.img','systemImageProperties':image/'source.properties','userdataSeed':image/'userdata.img','adb':Path(spec.get('ADB',''))}
 need(expected['adb'].is_absolute()and '..'not in expected['adb'].parts,'ADB_ABSOLUTE_NO_PARENT_PATH')
 for key,path in expected.items():
  row=prerequisites.get(key);need(type(row)is dict and set(row)=={'path','sha256'}and row['path']==str(path)and type(row['sha256'])is str and re.fullmatch('[a-f0-9]{64}',row['sha256'])is not None,'PIN_PATH_OR_SHAPE_'+key)
 need(prerequisites['avdIndex']['sha256']==sha(gate.expected_index(repo)),'INDEX_DIGEST')
 need(prerequisites['adb']['sha256']==gate.ADB_SHA256,'ADB_DIGEST')
 need(prerequisites['userdataSeed']['sha256']==gate.USERDATA_SEED_SHA256,'USERDATA_SEED_DIGEST')
 return {'status':'PROFILE_DATA_CONTRACT_ONLY_NOT_CANDIDATE_OR_ACTOR_QUALIFICATION','indexSHA256':prerequisites['avdIndex']['sha256'],'configSHA256':spec['AVDConfigSHA256'],'actorsAuthorized':False}

def derive_spec(base,repo,gate):
 """Derive all path-dependent values together; never carry an old index digest."""
 need(type(base)is dict,'BASE_SPEC_OBJECT');spec=deepcopy(base)
 home,avd,sdk,image=gate._paths(repo)
 spec.update(ANDROID_USER_HOME=str(home),AVD=str(avd),SDK=str(sdk),argv=gate.expected_argv(repo),AVDConfigSHA256=sha(gate.expected_config(repo)))
 prerequisites=spec.get('prerequisites');need(type(prerequisites)is dict,'BASE_PREREQUISITES')
 need(type(spec.get('ADB'))is str,'ADB_STRING')
 expected={'avdIndex':avd.parent/(gate.NAME+'.ini'),'emulator':sdk/'emulator/emulator','systemImage':image/'system.img','systemImageProperties':image/'source.properties','userdataSeed':image/'userdata.img','adb':Path(spec.get('ADB',''))}
 for key,path in expected.items():
  need(type(prerequisites.get(key))is dict and set(prerequisites[key])=={'path','sha256'},'BASE_PIN_'+key)
  prerequisites[key]['path']=str(path)
 prerequisites['avdIndex']['sha256']=sha(gate.expected_index(repo))
 # Existing SDK/ADB/image bytes and all unrelated policy/guard values are inherited.
 for key in expected:
  if key!='avdIndex':need(prerequisites[key]['sha256']==base['prerequisites'][key]['sha256'],'NO_NATIVE_PIN_CHANGE')
 validate_spec(spec,repo,gate)
 return spec
