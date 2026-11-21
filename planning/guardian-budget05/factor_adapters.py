"""Keep immutable leaf implementations; use typed adapters in existing modules."""
from pathlib import Path
from selected import AREA
root=AREA/'source'
# Only SDK output changes accounting. Generic Root/companion OwnedOutput is unchanged.
owned=(root/'owned_output.py').read_text();start=owned.index(' def __init__(');end=owned.index(' def failure_reserved_request',start)
constructor=owned[start:end]
header="""\nfrom .owned_output import OwnedOutput as _SDKOutputBase
from .metadata_budget import BoundedCapture
import threading,re

class SDKConsoleOutput(_SDKOutputBase):
 \"\"\"Exact SDK pipe producer; a Guardian writer with child-output funding.\"\"\"
"""
constructor=constructor.replace("  self.lease=lease;", "  if owner!='guardian'or maximum_each!=500*1024 or paths!={'stdout':budget.evidence/'guardian/console.txt'}:raise ValueError('SDK_CONSOLE_FIXED_SOURCE_DOMAIN')\n  self.lease=lease;",1)
adapter=header+constructor+" def close(self,timeout=2):\n  with self.budget.use_lease(self.lease):return super().close(timeout)\n\n"
t=(root/'emulator.py').read_text();pos=t.index('STOP=False');t=t[:pos]+adapter+t[pos:];t=t.replace("output=OwnedOutput(budget,'guardian',child,{'stdout':root/'console.txt'}", "output=SDKConsoleOutput(budget,'guardian',child,{'stdout':root/'console.txt'}")
(root/'emulator.py').write_text(t)
t=(root/'metadata_budget.py').read_text();t=t.replace('from .owned_output import OwnedOutput','from .emulator import SDKConsoleOutput as OwnedOutput')
# A source factory selects funding before the old, immutable serializer ctor.
pos=t.index(' def reserve_lease(self,claims):')
factory=''' def _create_member_stage(self,name):
  from .member_stage import MemberStage
  from .storage_profile import MEMBER_LOGICAL_CAP
  maximum=min(128*1024 if name in('admission.json','closure.json','phase-timing.json')else 4096,MEMBER_LOGICAL_CAP[name])
  plan={'member':name,'maximum':maximum,'funding':((maximum+4095)//4096)*4096+4096,'owner':'lifecycle'if name in('closure.json','phase-timing.json')else'guardian','consumed':False}
  if getattr(self.local,'stage_funding_plan',None)is not None:raise ValueError('STAGE_FUNDING_ONE_FACTORY')
  self.local.stage_funding_plan=plan
  try:return MemberStage(self,name)
  finally:self.local.stage_funding_plan=None
'''
t=t[:pos]+factory+t[pos:]
needle=' def reserve_lease(self,claims):\n'
t=t.replace(needle,needle+'''  plan=getattr(self.local,'stage_funding_plan',None)
  if plan is not None:
   original=132*1024 if plan['member']in('admission.json','closure.json','phase-timing.json')else 8*1024
   if plan['consumed']or claims!={'guardian':original}:raise ValueError('STAGE_FUNDING_EXACT_FACTORY_CLAIM')
   plan['consumed']=True;claims={plan['owner']:plan['funding']}
''',1)
needle="  funding_owner=('child_output'"
pos=t.index(needle)
t=t[:pos]+'''  if kind=='member-stage':
   plan=getattr(self.local,'stage_funding_plan',None)
   if plan is None or plan['member']!=producer.name or not plan['consumed']or producer.raw is not None:raise ValueError('STAGE_FUNDING_EXACT_CONSTRUCTOR_SCOPE')
   producer.maximum=plan['maximum'];producer.funding=plan['funding'];producer.funding_owner=plan['owner'];maximum=producer.maximum
'''+t[pos:]
t=t.replace('stage=MemberStage(self,name);primary=None','stage=self._create_member_stage(name);primary=None')
(root/'metadata_budget.py').write_text(t)
# These are prototypes produced by implement.py, not frozen source or candidate.
# Remove them from the overlay; immutable versions remain the inherited leaves.
for name in ('member_stage.py','owned_output.py'):
 (root/name).unlink()
for p in root.glob('*.py'):compile(p.read_bytes(),str(p),'exec')
