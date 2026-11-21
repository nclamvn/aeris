"""Early current-epoch ingress. Draft composition, no standalone execution."""
from pathlib import Path
import os,sys
_supervisor=None
_owned=None
def acquire_supervisor():
 global _supervisor
 if _supervisor is not None:raise ValueError('R1_ONE_SUPERVISOR_FENCE')
 from aeris_runtime.handoff_registry import _asset
 from aeris_runtime.fence_component import SupervisorFence
 asset,_=_asset();locks=asset['locks']
 _supervisor=SupervisorFence.acquire(locks[0]['path'],locks[1]['path'],expected=locks)
 return _supervisor
def prepare_registry(role):
 from aeris_runtime.handoff_registry import publish_registry,REGISTRY_REL
 from aeris_runtime.inventory import Inventory,observe_fresh_avd_absence
 from aeris_runtime.integrated_release import roles
 from aeris_runtime.paths import repository
 if _supervisor is None:raise ValueError('R1_MISSING_SUPERVISOR_BEFORE_PUBLICATION')
 _supervisor.check_ingress();home=repository()
 if role=='fresh-install':
  if (home/REGISTRY_REL).exists():raise ValueError('R1_REGISTRY_ALREADY_PRESENT_NO_RETRY')
  proof=observe_fresh_avd_absence()
  inventory=Inventory(home/'evidence/betarc01'/roles()[role]['slot'],home/'planning/betarc01',proof.path,proof,artifact_root=home/'evidence/nativejournal17/candidates',preview=True)
  return publish_registry(_supervisor,inventory)
 return None
def root_spawn_kwargs(role,environment):
 from aeris_runtime.handoff_registry import supervisor_spawn_kwargs
 from aeris_runtime.integrated_release import roles
 from aeris_runtime.paths import repository
 if _supervisor is None:raise ValueError('R1_ROOT_SPAWN_WITHOUT_SUPERVISOR_FENCE')
 root=repository()/'evidence/betarc01'/roles()[role]['slot']/'metadata-budget'
 return supervisor_spawn_kwargs(_supervisor,environment,root=root)
def read_selected_cut(inventory, role):
 from aeris_runtime.metadata_campaign import read_cut,read_supervisor_cut
 if _supervisor is not None:
  return read_supervisor_cut(inventory,role,_supervisor)
 return read_cut(inventory,role)
def attach_owned():
 global _owned
 from aeris_runtime.metadata_campaign import attach_handoff_epoch
 from aeris_runtime.integrated_release import roles
 from aeris_runtime.paths import repository
 args=sys.argv[1:];indexes=[i for i,x in enumerate(args)if x=='--role']
 if len(indexes)!=1 or indexes[0]+1>=len(args):raise ValueError('R1_EXACT_OWNED_ROLE')
 role=args[indexes[0]+1];row=roles().get(role)
 if row is None:raise ValueError('R1_FOREIGN_OWNED_ROLE')
 _owned=attach_handoff_epoch(repository()/'evidence/betarc01'/row['slot']/'metadata-budget')
 return _owned
def selected_avd_data(role):
 from aeris_runtime.integrated_release import config,roles
 from aeris_runtime.inventory import observe_fresh_avd_absence,observe_avd_baseline
 from aeris_runtime.paths import repository
 from .entry import profile_data_screen
 if role not in roles():raise ValueError('R1_FOREIGN_AVD_ROLE')
 spec=profile_data_screen()['spec'];home=repository()/config()['profileHome'];avd=Path(spec['AVD']).absolute()
 if avd!=home/'avd/aeris-beta-m1.avd' or any(p.is_symlink() for p in(avd,*avd.parents)):raise ValueError('R1_EXACT_SELECTED_AVD_PATH')
 if not avd.exists():
  if role!='fresh-install':raise ValueError('R1_SUBSEQUENT_ROLE_AVD_MISSING_NO_WAIVER')
  proof=observe_fresh_avd_absence();return proof.path,proof
 if not avd.is_dir():raise ValueError('R1_SELECTED_AVD_NOT_DIRECTORY')
 baseline,_=observe_avd_baseline(avd)
 return avd,baseline

def check_ingress():
 if _supervisor is not None:return _supervisor.check_ingress()
 if _owned is None:raise ValueError('R1_NO_CURRENT_EPOCH_INGRESS')
 _owned[0].check_ingress();return _owned[1].check(ingress=True)
def close_supervisor():
 global _supervisor
 if _supervisor is not None:_supervisor.close();_supervisor=None
