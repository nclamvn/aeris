"""Final reserved revision: unified ZIP identity, failed-owner and role lifecycle."""
import json
from pathlib import Path
import model15
from source_delta import exact
AREA=Path(__file__).resolve().parent
PREFIX='beta-sim-integrated02-r2'
RUNTIME='runtime-r2'
SLOTS=('m5401','m5402','m5403','r924','m5404','r925','r926','m5405','r927','r928','m5406','m5407','r929','m5408','r930')

def apply(parent,base):
 before=(model15.PREFIX,model15.RUNTIME,model15.SLOTS)
 try:
  model15.PREFIX,model15.RUNTIME,model15.SLOTS=PREFIX,RUNTIME,SLOTS
  source=model15.apply(parent,base)
 finally:model15.PREFIX,model15.RUNTIME,model15.SLOTS=before
 def get(n):
  key='aeris_runtime/'+n+'.py';return source[key]if key in source else(base/'source'/key).read_bytes()
 def edit(n,a,b):source['aeris_runtime/'+n+'.py']=exact(get(n),a,b)
 # Campaign has exactly the same selected ZIP identity as Workbench and drivers.
 edit('campaign','def selected_attempt_allocation():','def selected_attempt_allocation(candidate=None):')
 edit('campaign'," path = repository() / 'evidence/nativejournal17/candidates' / digest", " path = repository() / 'evidence/nativejournal17/candidates' / digest if candidate is None else Path(candidate)")
 edit('campaign',"   expected=repository()/'evidence/nativejournal17/candidates'/digest", "   if resolved.suffix=='.zip':\n    from .runtime_zip import archive_identity,selected_candidate\n    expected=archive_identity();selected_candidate(resolved,digest)\n   else:expected=repository()/'evidence/nativejournal17/candidates'/digest")
 edit('campaign','   allocation=selected_attempt_allocation()','   allocation=selected_attempt_allocation(resolved)')
 # Authoritative read still verifies the original sponsor before checking R1.
 edit('admission_supervisor','    return raw, head, sorted(pids)',"    from .failed_owner import predecessor\n    return predecessor(base, manifest, (raw, head, sorted(pids)))")
 text=get('polygon_admission').decode();a=text.index('def cold_owner(');b=text.index('\n\nclass AdmissionWriter',a)
 text=text[:a]+'''def cold_owner(ledger_raw, escrow_head, registry_charge):
    from .failed_owner import handoff_owner
    return handoff_owner(ledger_raw, escrow_head, registry_charge)
'''+text[b:]
 # Continuation already starts counters for its newly declared role. Apply
 # that same scope at the first owner handoff. Original counters remain in the
 # SHA-bound predecessor and explicit lineage; byte funds are never refunded.
 text=text.replace("('normalLogicalRemaining', 'counters', 'failureRecords', 'writes', 'fileHighWater')", "('normalLogicalRemaining', 'failureRecords', 'writes', 'fileHighWater')")
 assert "('normalLogicalRemaining', 'counters', 'failureRecords', 'writes', 'fileHighWater')" not in text
 source['aeris_runtime/polygon_admission.py']=text.encode()
 edit('inventory',"'release-runtime-betasim25-repair05')","'release-runtime-betasim25-repair05','release-runtime-beta-sim-integrated02')")
 edit('inventory',"'m5201'}))","'m5201','m5301'}))")
 # Charge every original failed capsule and complete console, including R1.
 edit('launch_namespace','    return result\n',"""    area = repo / 'planning/beta-sim-integrated02/runtime-r1'
    capsule, item = read_regular(area / 'polygon-capsule.zip', 52*1024, immutable=True)
    require(sha(capsule)=='5be822c706b1fced0083a07a8b5b5b5b9d9b0edaa4646f7ac223a9edee88cf87','EXACT_RETAINED_R1')
    with ZipFile(BytesIO(capsule)) as package:
        bootstrap=json.loads(package.read('manifest.json'))['bootstrap']
    charged=item.st_blocks*512
    for name,pin in bootstrap.items():
        wrapper,item=read_regular(area/name,16384,immutable=False)
        require(name in ('launcher.py','polygon_capsule.py')and sha(wrapper)==pin,'RETAINED_R1_BOOTSTRAP')
        charged+=item.st_blocks*512
    prefix=repo/'evidence/betarc01/reports/beta-sim-integrated02-supervisor'
    terminal,item=read_regular(prefix.with_suffix('.terminal'),4096,immutable=False)
    value=json.loads(terminal)
    require(sha(terminal)=='59e9e54536144441890f47107e9efd454d6976829d11e7795d2644f59d039a18'and value['captureComplete']is True and value['rootExit']==1,'RETAINED_R1_COMPLETE_FAILURE')
    diagnostic=sum(prefix.with_suffix('.'+n).stat().st_blocks*512 for n in ('control','stdout','stderr','terminal'))
    result.append({'name':'integrated02-r1','sha256':sha(capsule),'artifactBytes':charged,'diagnosticActualBytes':diagnostic,'spentAttempts':1,'failedOwnerRefundBytes':0})
    return result
""")
 source['aeris_runtime/failed_owner.py']=(AREA/'failed_owner.py').read_bytes()
 source['aeris_runtime/assets/failed-owner-proof.json']=(AREA/'failed-owner-sealed-proof.json').read_bytes()
 source['aeris_runtime/assets/failed-owner-plan.json']=(AREA/'failed-owner-plan.json').read_bytes()
 for name,raw in source.items():
  if name.endswith('.py'):compile(raw,name,'exec',dont_inherit=True)
 return source
