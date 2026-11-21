"""Actual Mock Budget/Escrow/Inventory; paths rebased, no actor permission."""
from pathlib import Path
from contextlib import contextmanager
from unittest.mock import patch
import json,os,sys,tempfile
AREA=Path(__file__).resolve().parents[1];ROOT=AREA.parents[2]
sys.dont_write_bytecode=True;sys.path[:0]=[str(AREA/'runtime/source'),str(ROOT)]
from aeris_runtime import metadata_campaign as C
from aeris_runtime.metadata_budget import MetadataBudget
from aeris_runtime.integrated_release import config,roles
from aeris_runtime.paths import PACKAGE_ROOT
@contextmanager
def world():
 with tempfile.TemporaryDirectory(prefix='baseline23-',dir=AREA/'qa')as name:
  home=Path(name);cases=home/'cases';cases.mkdir();avd=home/'avd';avd.mkdir();planning=home/'planning';planning.mkdir()
  history=json.loads((PACKAGE_ROOT/'assets/history-storage.json').read_bytes())
  for slot in history['roots']:(cases/slot).mkdir()
  env={'AERIS_REPOSITORY_ROOT':str(ROOT),'AERIS_CANDIDATE_DIR':str(ROOT/'evidence/nativejournal17/candidates'/('0'*64)),'AERIS_CANDIDATE_SHA256':'0'*64}
  release=cases/Path(config()['metadataRoot']).name
  with patch.dict(os.environ,env),patch.object(C,'metadata_root',return_value=release):
   yield {'home':home,'cases':cases,'avd':avd,'planning':planning,'release':release,'artifact':ROOT/'evidence/nativejournal17/candidates','scope':'MOCK_REBASED_NAMESPACE_NOT_HOST_ADMISSION_OR_NATIVE_AUTHORITY'}
def budget_for(w,role):
 slot=roles()[role]['slot'];case=w['cases']/slot;case.mkdir()
 return MetadataBudget(case/'metadata-budget',mock=True)
