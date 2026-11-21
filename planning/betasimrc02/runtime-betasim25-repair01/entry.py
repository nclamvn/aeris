from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[3]
SOURCE_ROOT=ROOT
_ATTEMPT_READY:dict|None=None
_TERMINAL_HANDLED:bool=False
if not __package__:
    sys.path.insert(0, str(ROOT))
    __package__ = 'planning.betasimrc02.runtime-betasim25-repair01'
from pathlib import Path
import hashlib, json, os, shutil, sys, time
os.environ['AERIS_REPOSITORY_ROOT'] = str(ROOT)
def _runtime_source_before_import():
    values=[]
    for index,arg in enumerate(sys.argv[1:],1):
        if arg=='--candidate':
            if index+1>=len(sys.argv):raise ValueError('UNIFIED_CANDIDATE_VALUE')
            values.append(sys.argv[index+1])
        elif arg.startswith('--candidate='):values.append(arg.split('=',1)[1])
    if len(values)>1:raise ValueError('UNIFIED_DUPLICATE_CANDIDATE')
    if not values:return ROOT/'planning/betasimrc02/runtime-betasim25-repair01/runtime/source'
    text=values[0];fixed=ROOT/'evidence/nativejournal17/candidates'
    if len(text)==64 and all(c in'0123456789abcdef'for c in text):selected=fixed/text
    else:selected=Path(text).absolute()
    if selected.parent!=fixed or len(selected.name)!=64 or not all(c in'0123456789abcdef'for c in selected.name)or any(p.is_symlink()for p in[selected,*selected.parents]):raise ValueError('UNIFIED_EXACT_SELECTED_SOURCE_PATH')
    return selected/'source'
sys.path[:0]=[str(_runtime_source_before_import()),str(ROOT)]
from aeris_runtime.integrated_release import config, roles, ASSET
from aeris_runtime.metadata_budget import OWNERS, CLOSURE, LEDGER, CAP
from aeris_runtime.metadata_campaign import CONTROL, future_plan
from aeris_runtime.candidate import allocated_artifact_union,artifact_reserve_cut

def admission__whole_release(role_name='fresh-install'):
    from aeris_runtime.policy import case_budget
    from aeris_runtime.inventory import Inventory,avd_allocations
    v=config();declared=roles(v)
    if type(role_name)is not str or role_name not in declared:raise ValueError('UNIFIED_DECLARED_ROLE')
    slot=declared[role_name]['slot'];short=case_budget(maximum_seconds=180);long=case_budget(maximum_seconds=760)
    keys=('APRaw','clockJournalQuota','hostMainJournalQuota','transport');lane=lambda b:sum(b['categories'][k]for k in keys)
    n=sum(step['seconds']==180 for step in v['steps']);shared=short['taskHardPeakBytes']-lane(short)
    required=short['floorBytes']+short['reserveBytes']+shared+(6144+32-512)*2**20+(n+2)*lane(short)+lane(long)
    free=shutil.disk_usage(ROOT).free;artifacts=allocated_artifact_union(ROOT/'evidence/nativejournal17/candidates')
    current=None;future=None;failure=None;proof=None;obligation=None
    before=os.environ.get('AERIS_CANDIDATE_DIR');before_sha=os.environ.get('AERIS_CANDIDATE_SHA256')
    try:
        if not before:os.environ.update(AERIS_CANDIDATE_DIR=str(ROOT/'evidence/nativejournal17/candidates'/('0'*64)),AERIS_CANDIDATE_SHA256='0'*64)
        from .early_epoch import read_selected_cut,selected_avd_data
        avd,baseline=selected_avd_data(role_name)
        inventory=Inventory(ROOT/'evidence/betarc01'/slot,ROOT/'planning/betarc01',avd,baseline,artifact_root=ROOT/'evidence/nativejournal17/candidates',preview=True)
        from aeris_runtime.handoff_registry import REGISTRY_REL,REGISTRY_CHARGE,source_projection_owner
        if not (ROOT/REGISTRY_REL).exists():
            from aeris_runtime.metadata_campaign import _read_cut
            result=_read_cut(inventory,role_name,handoff_owner=source_projection_owner(),registry_future=REGISTRY_CHARGE)
        else:result=read_selected_cut(inventory,role_name)
        full_cut=result['cut'].as_dict();proof={k:full_cut[k]for k in('format','version','actualBytes','regularRemainingBytes','regularHeldBytes','emergencyRemainingBytes','unfulfilledFileBytes','projectedBytes','capBytes','blockers','admitted','actorAuthorityGranted','inventoryCutSHA256')};proof['fullCutSHA256']=hashlib.sha256(json.dumps(full_cut,sort_keys=True,separators=(',',':')).encode()).hexdigest();current=result['currentBytes'];future=result['futureBytes'];obligation=result['futurePlan']
    except Exception as error:failure=type(error).__name__+':'+str(error)
    finally:
        for key,value in(('AERIS_CANDIDATE_DIR',before),('AERIS_CANDIDATE_SHA256',before_sha)):
            if value is None:os.environ.pop(key,None)
            else:os.environ[key]=value
    from aeris_runtime.integrated_release import bound_candidate
    source_projection=before==str(ROOT/'evidence/nativejournal17/candidates'/('0'*64)) and before_sha=='0'*64
    selected=bound_candidate()[2] if (before or before_sha) and not source_projection else None
    artifact=artifact_reserve_cut(artifacts,selected)
    return {'format':'aeris-unified-whole-release-readonly-admission','role':role_name,'previewSlot':slot,'plannedSteps':len(v['steps']),
      'currentHostMetadataBytes':current,'futureSharedMetadataBytes':future,'metadataModelCut':proof,'metadataFutureProof':'ONE_SOURCE_BOUND_MODEL_AT_IDENTICAL_COLD_FILESYSTEM_CUT',
      'metadataSourceInventoryAdmitted':proof is not None and proof['admitted']is True,'metadataInventoryFailure':failure,'metadataCapBytes':CAP,'ledgerControlObligations':obligation,
      'actualFreeBytes':free,'requiredWholeFreeBytes':required,'diskWholeAdmitted':free>=required,'remainingDeficitBytes':max(0,required-free),
      'artifactCurrentBytes':artifacts,'artifactCapBytes':v['artifactCapBytes'],**artifact,
      'sourceCandidateSignatureAdmission':'REQUIRED_NOT_PROVED_BY_SOURCE_ONLY_AUDIT','metadataPoolChargedOnce':True,'perOwnerCountersUnchanged':True,
      'profileCreated':False,'AndroidStarted':False,'SITLStarted':False,'status':'SOURCE_MODEL_FORECAST_ONLY_NOT_ACTOR_QUALIFICATION'}

def admission_assess(role_name='fresh-install'):
    from . import lifecycle
    closed = lifecycle.closed_writers()
    lifecycle.verify_retained_history()
    value = admission__whole_release(role_name)
    from aeris_runtime.startup_budget import assess as startup_assess
    startup = startup_assess(role_name)
    value['sourceEnforcedStorageProfile'] = startup
    value['metadataSourceInventoryAdmitted'] = value['metadataSourceInventoryAdmitted'] is True and startup['admitted'] is True
    actual = lifecycle.physical(lifecycle.ENVELOPE_ROOT)
    if actual > lifecycle.LIMIT:
        raise ValueError('LIFE_DIAGNOSTIC_CAP')
    from .history_phase import support_contract
    from .diagnostic_pack import full_campaign_budget
    graph = json.loads((Path(__file__).parent / 'runtime/source/aeris_runtime/assets/product-input-closure.json').read_bytes())
    phase = support_contract(graph)
    diagnostic = full_campaign_budget(allocated=actual, cap=lifecycle.LIMIT, source_eligibility=phase)
    value.update(diagnosticNextDispatchBudget=diagnostic, diagnosticBudgetScope='PRE_DISPATCH_FULL_CAMPAIGN_RESERVATION_CURRENT_ROOT_USES_ORIGINAL_CLAIM')
    row = {'root': 'evidence/betasim-g3-life', 'allocatedBytes': actual, 'capBytes': lifecycle.LIMIT, 'remainingReserveBytes': diagnostic['futurePhysicalBoundBytes']}
    current = value['currentHostMetadataBytes']
    future = value['futureSharedMetadataBytes']
    if type(current) is not int or type(future) is not int or current < 0 or (future < 0) or (value['metadataCapBytes'] != 101 * 2 ** 20):
        value.update(metadataSourceInventoryAdmitted=False, diagnosticReservations=[row], completedDiagnosticWriters=closed, wholeMetadataWithGateReserveBytes=None)
        return value
    projected = current + future + row['remainingReserveBytes']
    admitted = value['metadataSourceInventoryAdmitted'] is True and diagnostic['admitted'] is True and projected <= value['metadataCapBytes']
    value.update(originalMetadataInventoryAdmitted=value['metadataSourceInventoryAdmitted'], metadataSourceInventoryAdmitted=admitted, diagnosticReservations=[row], completedDiagnosticWriters=closed, wholeMetadataWithGateReserveBytes=projected, preservedRetainedSlots=['m2601', 'm2701', 'm2801', 'm3001', 'm3002'], historicalQualifiedColdInstallSlot='m3001', retainedSlotsChargedAsCurrentMetadata=True, completedCommandDiagnostics='ACTUAL_CURRENT_ONLY_NO_FUTURE_WRITER', finitePreparationAccounting='ALREADY_IN_ACTUAL_FREE_NO_QUOTA_CREDIT_NOT_AN_ACTIVE_WRITER', candidatePayloadStillChargedToArtifact=True, runtimeSafetyGuardsUnchanged=True, authorizedDiagnosticEnvelopeAmendment=__import__(__package__+'.funding_scope',fromlist=['permission_provenance']).permission_provenance())
    return value
from pathlib import Path
import argparse
import hashlib
import json
import os
import re
import runpy
import selectors
import subprocess
import sys
import time
owned_IDENTITY = {'--candidate', '--candidate-sha', '--role', '--inspect', '--execute-authorization', '--execute-authorization-sha'}

def owned_need(value, reason):
    if not value:
        raise ValueError('G3DRAIN_ROOT_' + reason)

def owned_digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def owned_unique(pairs):
    result = {}
    for name, value in pairs:
        owned_need(name not in result, 'DUPLICATE_JSON_KEY')
        result[name] = value
    return result

def owned_resource_admission(role_name):
        return admission_assess(role_name=role_name)

def owned_historical_gate(graph,role_name):
    from .history_phase import session
    return session().verify_audit()

def owned_preserved_startup_failure(graph):
    """Cold original preservation, outside all live Inventory/Budget locks."""
    from aeris_runtime.integrated_release import config
    from aeris_runtime.inventory import verify_retained_startup_failure
    row = config()['retainedStartupFailure']
    for key in ('candidateManifest', 'finalReport'):
        ref = row[key]
        owned_need(graph['pins'].get(ref['path']) == ref['sha256'], 'RETAINED_STARTUP_SOURCE_REF')
    return verify_retained_startup_failure()

def owned_preserved_boot08(graph):
 from aeris_runtime.audit_receipt import boundary_contract
 domains=boundary_contract()['retainedRuntimeDomains'];observed={}
 for slot,row in domains.items():
  root=ROOT/'evidence/betarc01'/slot;rows={}
  for path in root.rglob('*'):
   owned_need(not path.is_symlink(),'RETAINED_OWNER_ALIAS')
   if path.is_file():rows[str(path.relative_to(ROOT))]=owned_digest(path)
  body=(json.dumps(rows,sort_keys=True,separators=(',',':'))+'\n').encode()
  owned_need(len(rows)==row['files']and hashlib.sha256(body).hexdigest()==row['exactPathSHAMapSHA256'],'CURRENT_RETAINED_OWNER_MEMBERSHIP_AND_SHA')
  observed[slot]=len(rows)
 return {'currentFailedOwnershipDomains':observed,'historicalSourceCompleteness':'AS_OF_RECEIPT_ONLY','oldEngineExecuted':False,'failedOwnershipRefunded':False}

def owned_preserved_store10(graph):
 from aeris_runtime.audit_receipt import boundary_contract
 rows=boundary_contract()['retiredNamespaces']
 for row in rows:
  for name in(row['profileHome'],row['metadataRoot']):
   path=ROOT/name;owned_need(not path.exists()and not path.is_symlink(),'RETIRED_UNUSED_NAMESPACE_MUST_STAY_UNUSED')
  for slot in row['slots']:
   path=ROOT/'evidence/betarc01'/slot;owned_need(not path.exists()and not path.is_symlink(),'RETIRED_UNUSED_SLOT_MUST_STAY_UNUSED')
 return {'retiredUnusedNamespaces':len(rows),'oldEngineExecuted':False,'historicalCompleteness':'AS_OF_RECEIPT_ONLY'}

def owned_preserved_g0(graph):
 from aeris_runtime.audit_receipt import boundary_contract
 for name,expected in boundary_contract()['retainedFailedControlFiles'].items():
  path=ROOT/name;owned_need(not any(p.is_symlink()for p in[path,*path.parents])and path.is_file()and owned_digest(path)==expected,'CURRENT_FAILED_CONTROL_ORIGINAL')
 return {'currentFailedControlFiles':len(boundary_contract()['retainedFailedControlFiles']),'historicalSourceCompleteness':'AS_OF_RECEIPT_ONLY','oldEngineExecuted':False,'failedLeaseRefund':False}

def owned_no_old_engines():
    result=subprocess.run(['/bin/ps','-axo','pid=,ppid=,command='],stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=2)
    owned_need(result.returncode==0 and not result.stderr and len(result.stdout)<=2**20,'OLD_ENGINE_PROCESS_OBSERVATION')
    names=['planning/betasimrc02/g0qualify12/'+n for n in('root.py','run_role.py','fresh.py')]+['planning/betasimrc02/runtime-unified/entry.py','planning/betasimrc02/g3store10/root.py','planning/betasimrc02/runtime-boundary14/entry.py','planning/betasimrc02/runtime-loader16/entry.py','planning/betasimrc02/runtime-genesis17/entry.py','planning/betasimrc02/runtime-budget20/entry.py']
    for line in result.stdout.decode('utf-8','strict').splitlines():
        for name in names:owned_need(re.search(r'(?:^|\s)'+re.escape(str(ROOT/name))+r'(?:\s|$)',line)is None,'OLD_ENGINE_STILL_RUNNING')
    return {'oldActiveEngines':False,'observation':'CURRENT_PROCESS_COMMANDS_NOT_ARCHIVE_COMPLETENESS'}

def owned_preserved_failed_slot(graph):
    """Bind all retained slots; qualified historical data is not new execution credit."""
    name = 'evidence/betasim-g3-life/drain06/retained-slots01.json'
    expected = '51819bf2abc6aafa9536404b8064f703f229acbe30f63d6cdae2cf072fa5fa77'
    path = ROOT / name
    owned_need(not any((p.is_symlink() for p in [path, *path.parents])) and path.is_file() and (0 < path.stat().st_size <= 32768) and (graph['pins'].get(name) == expected) and (owned_digest(path) == expected), 'FAILED_SLOT_BASELINE')
    prior = json.loads(path.read_bytes(), object_pairs_hook=owned_unique)
    owned_need(prior.get('format') == 'aeris-drain06-retained-slots' and type(prior.get('version')) is int and (prior['version'] == 1) and (prior.get('scope') == 'RETAINED_ORIGINAL_DATA_NOT_NEW_EXECUTION_CREDIT') and (prior.get('normalColdInstallSlot') == 'm3001') and (prior.get('authorityRestorable') is False) and (prior.get('retryArchiveResetAuthorized') is False), 'FAILED_SLOT_BASELINE_SCOPE')
    slots = prior.get('slots')
    owned_need(type(slots) is dict and set(slots) == {'m2601', 'm2701', 'm2801', 'm3001', 'm3002'}, 'FAILED_SLOT_EXACT_THREE')
    counts = {}
    for slot, rows in slots.items():
        owned_need(type(rows) is dict and len(rows) == {'m2601': 38, 'm2701': 38, 'm2801': 46, 'm3001': 45, 'm3002': 42}[slot], 'FAILED_SLOT_EXACT_MEMBERS')
        for relative, expected_sha in rows.items():
            owned_need(type(relative) is str and relative.startswith('evidence/betarc01/' + slot + '/') and ('..' not in Path(relative).parts) and (type(expected_sha) is str) and re.fullmatch('[a-f0-9]{64}', expected_sha), 'FAILED_SLOT_PATH')
            target = ROOT / relative
            owned_need(not any((p.is_symlink() for p in [target, *target.parents])) and target.is_file() and (owned_digest(target) == expected_sha), 'FAILED_SLOT_CHANGED:' + relative)
        observed = set()
        for target in (ROOT / 'evidence/betarc01' / slot).rglob('*'):
            owned_need(not target.is_symlink(), 'FAILED_SLOT_MEMBER_ALIAS')
            if target.is_file():
                observed.add(str(target.relative_to(ROOT)))
        owned_need(observed == set(rows), 'FAILED_SLOT_MEMBERSHIP_CHANGED:' + slot)
        counts[slot] = len(rows)
    startup = owned_preserved_startup_failure(graph)
    boot08 = owned_preserved_boot08(graph)
    store10 = owned_preserved_store10(graph)
    return {'retainedStartupFailure': startup, 'retainedBoot08': boot08, 'retainedHistoricalStore10': store10, 'slots': counts, 'files': sum(counts.values()), 'source': 'RETAINED_ORIGINALS_NOT_NEW_EXECUTION_CREDIT', 'archiveAuthorized': False, 'retryAuthorized': False, 'authorityRestorable': False}

def owned__main():
    seen = set()
    for arg in sys.argv[1:]:
        key = arg.split('=')[0]
        if key in owned_IDENTITY:
            owned_need(key not in seen, 'DUPLICATE_IDENTITY')
            seen.add(key)
    parser = argparse.ArgumentParser(allow_abbrev=False)
    for name in ('candidate', 'candidate-sha', 'role'):
        parser.add_argument('--' + name, required=True)
    parser.add_argument('--inspect', action='store_true')
    parser.add_argument('--execute-authorization')
    parser.add_argument('--execute-authorization-sha')
    args, rest = parser.parse_known_args()
    if not args.inspect:
        require_whole_objective()
    from aeris_runtime.release_plan_h13 import require_funded_execution_role
    require_funded_execution_role(args.role)
    selected = Path(args.candidate).absolute()
    os.environ.update(AERIS_REPOSITORY_ROOT=str(ROOT), AERIS_CANDIDATE_DIR=str(selected), AERIS_CANDIDATE_SHA256=args.candidate_sha, PYTHONDONTWRITEBYTECODE='1')
    sys.dont_write_bytecode = True
    sys.path[:0] = [str(selected / 'source'), str(ROOT)]
    from aeris_runtime.candidate import load
    from aeris_runtime.entry import module_origin_receipt
    from aeris_runtime.product_inputs import validate
    from aeris_runtime.pipeline_contract import require_closed_contract
    from aeris_runtime.integrated_release import config
    from aeris_runtime.release_plan_h13 import role, plan, require_execution
    manifest = load(selected, args.candidate_sha)
    module_origin_receipt(selected)
    graph = validate(manifest['productInputClosure'])
    entry = Path(__file__).resolve()
    owned_need(graph['pins'].get(str(entry.relative_to(ROOT))) == owned_digest(entry), 'HELD_ROOT')
    if not args.inspect:
        from .history_phase import session
        session().bind(graph)
    planned = role(args.role)
    forbidden = owned_IDENTITY | {'--slot', '--campaign-slot', '--run', '--seconds', '--remaining-generations', '--scenario', '--spec'}
    owned_need(not any((arg.split('=')[0] in forbidden for arg in rest)), 'NO_ROLE_OVERRIDE')
    if manifest.get('label') == 'betasim-rc02-code-mock-hold':
        raise SystemExit('CODE_MOCK_PACKAGE_NOT_RUNTIME_QUALIFIED_NO_ACTORS')
    require_closed_contract()
    prior_slot = owned_preserved_failed_slot(graph)
    prior_slot["oldEngineProcesses"]=owned_no_old_engines()
    prior_slot["g0FrozenBaseline"]=owned_preserved_g0(graph)
    from types import SimpleNamespace
    from .reader_contract import rehearse
    spec_path = ROOT / config()['profileSpec']
    spec_raw = spec_path.read_bytes()
    reader_proof = rehearse(SimpleNamespace(repo=ROOT, manifest=manifest, spec_path=spec_path, specSHA256=hashlib.sha256(spec_raw).hexdigest(), spec=json.loads(spec_raw)))
    drivers = {'forensic': entry.with_name('fresh.py'), 'sdk': ROOT / 'planning/betaandroid02/runtime/sdk.py', 'native': ROOT / 'planning/betaandroid02/runtime/native.py', 'maintenance': ROOT / 'planning/betasimrc02/runtime/archive.py', 'owner': ROOT / 'planning/betasimrc02/g3live/owner.py', 'observe': ROOT / 'planning/betasimrc02/g3live/reboot_owner.py'}
    owned_need(planned['driver'] in drivers, 'FINITE_DRIVER_KIND')
    driver = drivers[planned['driver']]
    owned_need(graph['pins'].get(str(driver.relative_to(ROOT))) == owned_digest(driver), 'HELD_DRIVER')
    admission = owned_resource_admission(args.role)
    admitted = all((admission[k] is True for k in ('diskWholeAdmitted', 'artifactWholeAdmitted', 'metadataSourceInventoryAdmitted')))
    if not admitted:
        if args.inspect:
            print(json.dumps({'role': args.role, 'planned': planned, 'historicalGate': 'NOT_RUN_RESOURCE_REFUSED', 'admission': admission, 'actorsStarted': False, 'flightAcceptance': False}))
            return
        raise ValueError('G3DRAIN_ROOT_WHOLE_RELEASE_ADMISSION_BEFORE_HISTORY_WRITE')
    if args.inspect:
        print(json.dumps({'role': args.role, 'planned': planned, 'historicalGate': 'NOT_RUN_READONLY_INSPECTION_NOT_ACTOR_ELIGIBILITY', 'readerRehearsal': reader_proof, 'preservedPriorSlot': prior_slot, 'admission': admission, 'actorsStarted': False, 'flightAcceptance': False}))
        return
    history = owned_historical_gate(graph, args.role)
    admission = owned_resource_admission(args.role)
    admitted = all((admission[k] is True for k in ('diskWholeAdmitted', 'artifactWholeAdmitted', 'metadataSourceInventoryAdmitted')))
    owned_need(admitted, 'WHOLE_RELEASE_ADMISSION_NO_SLOT')
    from .administrative import require_consumer
    require_consumer(args.role,args.candidate_sha)
    require_execution(args.role, args.candidate_sha, args.execute_authorization, args.execute_authorization_sha)
    os.environ['AERIS_H13_EXECUTION_AUTH'] = args.execute_authorization
    os.environ['AERIS_H13_EXECUTION_SHA'] = args.execute_authorization_sha
    from .history_phase import session
    session().consume()
    if args.role == 'fresh-install':
        profile_provision()
    argv = [str(driver), '--candidate', str(selected), '--candidate-sha', args.candidate_sha, '--spec', str(SOURCE_ROOT / config()['profileSpec']), *rest]
    if planned['driver'] == 'sdk':
        argv += ['--role', args.role]
    if planned['driver'] == 'native':
        argv += ['--slot', planned['slot'], '--run', planned['run']]
    if planned['driver'] == 'maintenance':
        argv += ['--campaign-slot', planned['slot'], '--run', planned['run']]
    if planned['driver'] == 'owner':
        argv += ['--campaign-slot', planned['slot'], '--run', planned['run'], '--seconds', str(planned['seconds']), '--remaining-generations', str(planned['remainingGenerations']), '--scenario', str(ROOT / plan()['sourceScenario'])]
    if planned['driver'] in ('forensic', 'sdk'):
        argv += ['--execute-authorization', args.execute_authorization, '--execute-authorization-sha', args.execute_authorization_sha]
    owned_driver_dispatch(args.role, argv, graph)

def owned_code_members(code):
    import types
    result={}
    for value in code.co_consts:
        if isinstance(value,types.CodeType):result[value.co_qualname,value.co_firstlineno]=value;result.update(owned_code_members(value))
    return result

def owned_driver_dispatch(role_name,argv,graph):
    """Actual Root boundary: attest the ACTUAL reader before its callback."""
    import ast,importlib,inspect,types
    reader_name=__package__+'.reader_contract';reader=sys.modules.get(reader_name);reader_path=Path(__file__).with_name('reader_contract.py')
    owned_need(type(reader)is types.ModuleType and reader is sys.modules.get(reader_name)and Path(reader.__file__).absolute()==reader_path,'ACTUAL_SOURCE_READER_ORIGIN')
    reader_raw=reader_path.read_bytes();owned_need(graph['pins'].get(str(reader_path.relative_to(ROOT)))==hashlib.sha256(reader_raw).hexdigest(),'HELD_SOURCE_READER')
    owned_need(type(reader)is types.ModuleType,'PROFILE_READER_MODULE_TYPE')
    codes=owned_code_members(compile(reader_raw,str(reader_path),'exec',dont_inherit=True))
    for name in('_verify_loaded','_authored_functions','_code_map','need'):
        function=vars(reader).get(name);owned_need(inspect.isfunction(function)and function.__globals__ is vars(reader)and codes.get((function.__qualname__,function.__code__.co_firstlineno))==function.__code__,'ACTUAL_READER_CALLBACK_CODE')
    owned_need(all(vars(reader).get(k)is v for k,v in{'Path':Path,'ast':ast,'inspect':inspect,'types':types,'sys':sys}.items()),'ACTUAL_READER_STDLIB_GLOBALS')
    reader._verify_loaded(reader,reader_name,reader_path,reader_raw)
    module_name=__package__+'.entry_delta';module=importlib.import_module(module_name);path=Path(__file__).with_name('entry_delta.py');raw=path.read_bytes()
    owned_need(graph['pins'].get(str(path.relative_to(ROOT)))==owned_digest(path),'HELD_ACTUAL_DISPATCH_BRIDGE')
    reader._verify_loaded(module,module_name,path,raw)
    for node in ast.parse(raw).body:
        if isinstance(node,ast.FunctionDef):owned_need(vars(module)[node.name].__globals__ is vars(module),'ACTUAL_BRIDGE_GLOBALS')
    return module.dispatch(role_name,argv,graph)

def owned_main():
    if '--inspect' in sys.argv[1:]:
        return owned__main()
    sys.path.insert(0, str(ROOT))
    from .early_epoch import attach_owned
    attach_owned()
    from .history_phase import run_root
    return run_root(owned__main)
from pathlib import Path
import hashlib, json, os
from .bootstrap.avd_gate import expected_config, expected_index, verify_pre_guardian

PROFILE_NATIVE_PINS = {'adb': '1811e253b21b12cbfda7201ebaf86c10e7ddcb5c606a7a81f7c82b4c429c2d3b', 'emulator': '5e2249e94368759aabd8fa942d2961cfef07b980a44639a2ec9b7ced3fbe2281', 'systemImage': 'a2a5eccce9411da7a286c86f38d9cc2c9a071c8c52c6f350e0811a48975b591a', 'systemImageProperties': 'd916d95dd126aa9e98f9a7af054a0d4c893cdaf7c8b009748c6b2dc8354b8d2b', 'userdataSeed': '30e14955ebf1352266dc2ff8067e68104607e750abb9d3b36582b8af909fcb58'}

def profile_bound_modules(graph):
    """Attest the actual callbacks and finite globals, never a pristine sibling."""
    import ast,copy,contextlib,hashlib,importlib,inspect,os,re,stat,time,types
    area=Path(__file__).parent
    reader_name=__package__+'.reader_contract';reader=importlib.import_module(reader_name);reader_path=area/'reader_contract.py';reader_raw=reader_path.read_bytes()
    owned_need(graph['pins'].get(str(reader_path.relative_to(ROOT)))==hashlib.sha256(reader_raw).hexdigest(),'PROFILE_HELD_READER')
    codes=owned_code_members(compile(reader_raw,str(reader_path),'exec',dont_inherit=True))
    for name in('_verify_loaded','_authored_functions','_code_map','need'):
        function=vars(reader).get(name);owned_need(inspect.isfunction(function)and function.__globals__ is vars(reader)and codes.get((function.__qualname__,function.__code__.co_firstlineno))==function.__code__,'PROFILE_ACTUAL_READER_CODE')
    owned_need(all(vars(reader).get(k)is v for k,v in{'Path':Path,'ast':ast,'inspect':inspect,'types':types,'sys':sys}.items()),'PROFILE_READER_STDLIB')
    reader._verify_loaded(reader,reader_name,reader_path,reader_raw)
    modules={}
    for relative in('profile_contract','bootstrap.avd_gate'):
        name=__package__+'.'+relative;module=importlib.import_module(name);path=area/(relative.replace('.','/')+'.py');raw=path.read_bytes()
        owned_need(type(module)is types.ModuleType,'PROFILE_HELPER_MODULE_TYPE')
        owned_need(graph['pins'].get(str(path.relative_to(ROOT)))==hashlib.sha256(raw).hexdigest(),'PROFILE_HELD_HELPER')
        reader._verify_loaded(module,name,path,raw)
        for function in reader._authored_functions(module,ast.parse(raw)):
            owned_need(function.__globals__ is vars(module),'PROFILE_HELPER_GLOBALS')
        modules[relative]=(module,raw)
    contract,_=modules['profile_contract'];gate,gate_raw=modules['bootstrap.avd_gate']
    original=inspect.unwrap(gate._directory);template=contextlib.contextmanager(original)
    owned_need(gate._directory.__code__==template.__code__ and gate._directory.__globals__ is vars(contextlib)and type(gate._directory.__closure__)is tuple and len(gate._directory.__closure__)==1 and gate._directory.__closure__[0].cell_contents is original and gate._directory.__wrapped__ is original,'PROFILE_GATE_CONTEXT_WRAPPER')
    owned_need(expected_config is gate.expected_config and expected_index is gate.expected_index and verify_pre_guardian is gate.verify_pre_guardian,'PROFILE_ACTUAL_PROVISIONER_ALIASES')
    owned_need(all(vars(contract).get(k)is v for k,v in{'deepcopy':copy.deepcopy,'Path':Path,'hashlib':hashlib,'re':re}.items()),'PROFILE_CONTRACT_STDLIB')
    owned_need(all(vars(gate).get(k)is v for k,v in{'ExitStack':contextlib.ExitStack,'contextmanager':contextlib.contextmanager,'hashlib':hashlib,'os':os,'Path':Path,'re':re,'stat':stat,'time':time}.items()),'PROFILE_GATE_STDLIB')
    # Two finite source-authored tuples include NAME/f-string expressions and
    # are intentionally outside generic literal_eval. Bind their actual values.
    assignments={n.targets[0].id:n.value for n in ast.parse(gate_raw).body if isinstance(n,ast.Assign)and len(n.targets)==1 and isinstance(n.targets[0],ast.Name)}
    expected_name=ast.literal_eval(assignments['NAME']);owned_need(gate.NAME==expected_name,'PROFILE_GATE_NAME')
    expected_argv=tuple(expected_name if isinstance(n,ast.Name)and n.id=='NAME'else ast.literal_eval(n)for n in assignments['ARGV_TAIL'].elts)
    config=[]
    for node in assignments['CONFIG_LINES'].elts:
        if isinstance(node,ast.JoinedStr):
            owned_need(len(node.values)==2 and isinstance(node.values[0],ast.Constant)and node.values[0].value=='avd.name = 'and isinstance(node.values[1],ast.FormattedValue)and isinstance(node.values[1].value,ast.Name)and node.values[1].value.id=='NAME'and node.values[1].conversion==-1 and node.values[1].format_spec is None,'PROFILE_SOURCE_CONFIG_SHAPE')
            config.append('avd.name = '+expected_name)
        else:config.append(ast.literal_eval(node))
    owned_need(type(gate.ARGV_TAIL)is tuple and gate.ARGV_TAIL==expected_argv and type(gate.CONFIG_LINES)is tuple and gate.CONFIG_LINES==tuple(config),'PROFILE_GATE_COMPUTED_CONSTANT_DRIFT')
    return contract,gate

def profile_validate_data(spec,graph):
    """Same source-bound DATA contract for assembler and live prewrite screen."""
    import ast,hashlib
    area=Path(__file__).parent;entry_raw=Path(__file__).read_bytes()
    owned_need(graph['pins'].get(str(Path(__file__).relative_to(ROOT)))==hashlib.sha256(entry_raw).hexdigest(),'PROFILE_HELD_CONTROLLER')
    assignment=next(n for n in ast.parse(entry_raw).body if isinstance(n,ast.Assign)and len(n.targets)==1 and isinstance(n.targets[0],ast.Name)and n.targets[0].id=='PROFILE_NATIVE_PINS')
    expected=ast.literal_eval(assignment.value)
    owned_need(type(PROFILE_NATIVE_PINS)is dict and PROFILE_NATIVE_PINS==expected,'PROFILE_NATIVE_SOURCE_CONSTANTS')
    contract,gate=profile_bound_modules(graph)
    proof=contract.validate_spec(spec,ROOT,gate)
    owned_need(type(spec['prerequisites'])is dict and set(spec['prerequisites'])==set(expected)|{'avdIndex'},'PROFILE_EXACT_PREREQUISITES')
    owned_need(all(spec['prerequisites'][key]['sha256']==value for key,value in expected.items()),'PROFILE_NATIVE_PINS_MUST_BE_INHERITED')
    return {'spec':spec,'proof':proof,'actorsAuthorized':False}

def profile_data_screen():
    """Held read-only screen used before any profile or diagnostic publication."""
    import hashlib
    from aeris_runtime.pipeline_contract import require_closed_contract
    from aeris_runtime.product_inputs import CONTRACT
    require_closed_contract();graph=json.loads(CONTRACT.read_bytes());area=Path(__file__).parent
    path=area/'fresh-emulator-spec.json';raw=path.read_bytes()
    owned_need(graph['pins'].get(str(path.relative_to(ROOT)))==hashlib.sha256(raw).hexdigest(),'PROFILE_HELD_SPEC')
    result=profile_validate_data(json.loads(raw),graph);result['specSHA256']=hashlib.sha256(raw).hexdigest();return result

def profile_provision():
    from .early_epoch import check_ingress
    check_ingress()
    screened=profile_data_screen();spec=screened['spec']
    require_whole_objective()
    from .history_phase import require_consumed
    from aeris_runtime.integrated_release import bound_candidate
    require_consumed('fresh-install', bound_candidate()[1])
    q = admission_assess(role_name='fresh-install')
    if not all((q[k] for k in ('diskWholeAdmitted', 'artifactWholeAdmitted', 'metadataSourceInventoryAdmitted'))):
        raise ValueError('RC02_PROFILE_ADMISSION_REFUSED_NO_CREATION')
    from aeris_runtime.monitor import host_power
    power = host_power()
    if not power['AC'] and power['batteryPercent'] < 30:
        raise ValueError('RC02_PROFILE_POWER_ENTRY_GUARD')
    home = ROOT / '.local/betaintegrated01/betasim-runtime-betasim25-repair01'
    avd = home / 'avd/aeris-beta-m1.avd'
    if spec['AVD'] != str(avd) or spec['ANDROID_USER_HOME'] != str(home):
        raise ValueError('RC02_PROFILE_SOURCE_SCOPE')
    rows = {avd / 'config.ini': expected_config(ROOT), avd.parent / 'aeris-beta-m1.ini': expected_index(ROOT)}
    if hashlib.sha256(rows[avd / 'config.ini']).hexdigest() != spec['AVDConfigSHA256']:
        raise ValueError('RC02_PROFILE_CONFIG_PIN')
    if home.exists():
        return {'profile': str(avd), 'verifiedPreboot': verify_pre_guardian(ROOT, spec), 'AndroidStarted': False, 'userdataCopied': False}
    for p, raw in rows.items():
        from aeris_runtime.metadata_campaign import disk_guard
        disk_guard(ROOT, 32768 + len(raw))
        if any((x.is_symlink() for x in [p, *p.parents])):
            raise ValueError('RC02_PROFILE_NO_ALIAS')
        p.parent.mkdir(parents=True, exist_ok=True)
        if p.exists():
            if not p.is_file() or p.stat().st_nlink != 1 or p.read_bytes() != raw:
                raise ValueError('RC02_PROFILE_NO_OVERWRITE')
        else:
            with p.open('xb') as f:
                f.write(raw)
                f.flush()
                os.fsync(f.fileno())
            fd = os.open(p.parent, os.O_RDONLY | os.O_DIRECTORY)
            try:
                os.fsync(fd)
            finally:
                os.close(fd)
    proof = verify_pre_guardian(ROOT, spec)
    return {'profile': str(avd), 'verifiedPreboot': proof, 'AndroidStarted': False, 'userdataCopied': False}
from pathlib import Path
import argparse, hashlib, json, os, selectors, signal, subprocess, sys, time
sys.path.insert(0, str(ROOT))
from . import lifecycle as L, administrative as A
from .diagnostic_pack import canonical, sha, need, full_campaign_budget, ADMIN_BOUNDS
supervisor_HERE = L.EVIDENCE
supervisor_NORMAL_ROLE_BYTES = 2048
supervisor_FAILURE_ROLE_BYTES = 160 * 1024
supervisor_RAW_CAPTURE_BYTES = 131072
supervisor_SUCCESS_STDOUT_BYTES = 4096
supervisor_FINAL_REPORT_RESERVE = 8192

def supervisor_prefix_budget(order, through, *, allocated, journal_bytes=0, completed=0, normal_allocated=0, source_eligibility=None):
    need(through in order and type(completed) is int and (0 <= completed <= len(order)) and (set(order) == set(ADMIN_BOUNDS)), 'FINITE_EXACT_ROLE_PREFIX')
    need(type(normal_allocated) is int and 0 <= normal_allocated <= 144 * 1024 and (completed > 0 or normal_allocated == 0), 'ORIGINAL_NORMAL_LAYOUT_WITNESS')
    value = full_campaign_budget(allocated=allocated, cap=L.LIMIT, source_eligibility=source_eligibility)
    cut=value.get('diagnosticPublicationCut');actual_normal=0 if cut is None else cut['cohortMaterializedBytes']
    need(actual_normal>=normal_allocated,'SAME_DIAGNOSTIC_CUT_COMPLETED_PREFIX_WITNESS')
    value['normalAlreadyAllocatedBytes'] = actual_normal
    value['projectedBytes'] = allocated + value['futurePhysicalBoundBytes']
    value['admitted'] = not value.get('blockers') and value['projectedBytes'] <= L.LIMIT
    value.update(through=through, completedRoles=completed, snapshotOnlyRuntimeGatesStillRequired=True)
    return value

def supervisor_put_report(path, value, *, kind):
    bound = 8192 if kind == 'host' else 4096 if kind == 'authorization' else 0
    from aeris_runtime.integrated_release import roles
    role_name = value.get('role')
    need(type(role_name) is str and role_name in roles() and (value.get('slot') == roles()[role_name]['slot']), 'SOURCE_AUTHORITY_ROLE')
    expected = 'betasim25-repair01-' + role_name + ('-host01.json' if kind == 'host' else '-authorization01.json')
    raw = canonical(value)
    need(bound and len(raw) <= bound and (path.name == expected), 'SOURCE_AUTHORITY_PAIR_BOUND')
    need(path.parent == ROOT / 'evidence/betarc01/reports' and path.name.startswith('betasim25-repair01-') and (not path.exists()) and (not any((p.is_symlink() for p in [path, *path.parents]))), 'ORIGINAL_AUTHORITY_REPORT_SCOPE')
    from aeris_runtime.metadata_campaign import disk_guard
    disk_guard(ROOT, bound)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
        need(os.fstat(stream.fileno()).st_blocks * 512 <= bound, 'SOURCE_AUTHORITY_PAIR_PHYSICAL_BOUND')
    fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)
    return {'path': str(path), 'bytes': len(raw), 'sha256': sha(raw)}

def supervisor_build_argv(args, planned, selected, cap):
    from aeris_runtime.release_plan_h13 import require_funded_execution_role,role
    require_funded_execution_role(args.role)
    need(planned==role(args.role),'SOURCE_DECLARED_ROLE_BUILDER')
    argv = [sys.executable, '-I', '-S', '-B', str(Path(__file__).resolve()), '--mode', 'owned', '--candidate', str(selected), '--candidate-sha', args.candidate, '--role', args.role, '--execute-authorization', cap['path'], '--execute-authorization-sha', cap['sha256']]
    if planned['driver'] in ('native', 'maintenance', 'owner'):
        import shutil
        node = args.node or shutil.which('node')
        need(node is not None and Path(node).is_absolute() and Path(node).is_file(), 'NATIVE_NODE_REQUIRED')
        argv += ['--node', node]
    if planned['driver'] in ('maintenance', 'owner', 'observe'):
        for name in ('storage-anchor', 'storage-anchor-sha'):
            value = getattr(args, name.replace('-', '_'))
            need(bool(value), 'REQUIRED_' + name)
            argv += ['--' + name, value]
    if planned['driver'] in ('owner', 'observe'):
        need(bool(args.image), 'REQUIRED_IMAGE')
        argv += ['--image', args.image]
    if planned['driver'] == 'owner':
        for value in args.gate_proof:
            argv += ['--gate-proof', value]
        if planned['kind'] == 'integrated':
            need(bool(args.accepted_short) and bool(args.accepted_short_sha), 'REQUIRED_ORIGINAL_SHORT_PROOF')
            argv += ['--accepted-short', args.accepted_short, '--accepted-short-sha', args.accepted_short_sha]
    if planned['driver'] == 'maintenance':
        for value in args.approved_source:
            argv += ['--approved-source', value]
    if planned['driver'] == 'observe':
        need(bool(args.old_fault) and bool(args.old_fault_sha), 'REQUIRED_ORIGINAL_OLD_FAULT')
        argv += ['--old-fault', args.old_fault, '--old-fault-sha', args.old_fault_sha]
    return argv

def require_whole_objective():
    """Same selected, held auditor for every execution ingress; never an actor permit."""
    import ast,importlib
    from aeris_runtime.product_inputs import validate,CONTRACT
    from aeris_runtime.pipeline_contract import require_closed_contract
    require_closed_contract()
    graph=validate(json.loads(CONTRACT.read_bytes()))
    profile_bound_modules(graph) # Verifies the actual reader primitive before callbacks.
    reader=importlib.import_module(__package__+'.reader_contract')
    module=importlib.import_module(__package__+'.campaign_admission')
    path=Path(__file__).with_name('campaign_admission.py');raw=path.read_bytes()
    need(graph['pins'].get(str(path.relative_to(ROOT)))==sha(raw),'WHOLE_OBJECTIVE_AUDITOR_HELD_SOURCE')
    reader._verify_loaded(module,module.__name__,path,raw)
    for function in reader._authored_functions(module,ast.parse(raw)):
        need(function.__globals__ is vars(module),'WHOLE_OBJECTIVE_ACTUAL_AUDITOR_GLOBALS')
    return module.require_whole(goal='integrated')

def supervisor_main():
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument('--candidate')
    parser.add_argument('--role', default='fresh-install')
    parser.add_argument('--through')
    parser.add_argument('--inspect-prefix-budget', action='store_true')
    for name in ('node', 'image', 'storage-anchor', 'storage-anchor-sha', 'accepted-short', 'accepted-short-sha', 'old-fault', 'old-fault-sha'):
        parser.add_argument('--' + name)
    parser.add_argument('--gate-proof', action='append', default=[])
    parser.add_argument('--approved-source', action='append', default=[])
    args = parser.parse_args()
    supervisor_validate_dispatch_input(args)
    sys.dont_write_bytecode = True
    stage = ROOT / 'planning/betasimrc02/runtime-betasim25-repair01/runtime/source'
    selected = ROOT / 'evidence/nativejournal17/candidates' / args.candidate if args.candidate else None
    os.environ.update(AERIS_REPOSITORY_ROOT=str(ROOT), PYTHONDONTWRITEBYTECODE='1')
    if selected is not None:
        os.environ.update(AERIS_CANDIDATE_DIR=str(selected), AERIS_CANDIDATE_SHA256=args.candidate)
    sys.path[:0] = [str(selected / 'source' if selected else stage), str(ROOT)]
    from aeris_runtime.integrated_release import roles, config
    from . import lifecycle as L
    need(supervisor_HERE == L.EVIDENCE and A.PACK.parent == L.EVIDENCE and all((p.parent == L.EVIDENCE for p in A.RAW.values())), 'SINGLE_DIAGNOSTIC_SCOPE_BEFORE_REPORT_OR_DISPATCH')
    declared = roles()
    from aeris_runtime.release_plan_h13 import require_funded_execution_role,FUNDED_EXECUTION_ROLES
    require_funded_execution_role(args.role)
    profile_data_screen()
    order=list(FUNDED_EXECUTION_ROLES)
    through=args.through or order[-1]
    require_funded_execution_role(through)
    need(through in order and order.index(through) >= order.index(args.role), 'REQUESTED_PREFIX_COVERS_ROLE')
    from .early_epoch import acquire_supervisor
    if not args.inspect_prefix_budget:
        acquire_supervisor()
        require_whole_objective()
    journal = A.open_journal()
    completed = A.progress(journal)
    rows = []
    pending = None
    from aeris_runtime.product_inputs import CONTRACT
    from .history_phase import support_contract
    source_eligibility = support_contract(json.loads(CONTRACT.read_bytes()))
    q = supervisor_prefix_budget(order, through, allocated=L.physical(L.ENVELOPE_ROOT), journal_bytes=0, completed=len(completed), normal_allocated=A.normal_layout_allocated(journal), source_eligibility=source_eligibility)
    if args.inspect_prefix_budget:
        print(json.dumps(q))
        return
    need(selected is not None and args.role == order[len(completed)], 'EXACT_NEXT_SINGLE_ROLE')
    need(q['admitted'], 'REQUESTED_ADMIN_PREFIX_CANNOT_FIT_UNCHANGED_ENVELOPE')
    from aeris_runtime.candidate import load
    from aeris_runtime.entry import module_origin_receipt
    from aeris_runtime.pipeline_contract import require_closed_contract
    from aeris_runtime.release_plan_h13 import role, case_root
    from aeris_runtime.monitor import host_power
    from .reader_contract import rehearse
    from types import SimpleNamespace
    manifest = load(selected, args.candidate)
    module_origin_receipt(selected)
    contract = require_closed_contract()
    planned = role(args.role)
    need(not case_root(args.role).exists(), 'EXISTING_SLOT_NO_RETRY')
    preserved = owned_preserved_failed_slot(manifest['productInputClosure'])
    spec = ROOT / config()['profileSpec']
    raw = spec.read_bytes()
    reader = rehearse(SimpleNamespace(repo=ROOT, manifest=manifest, spec_path=spec, specSHA256=sha(raw), spec=json.loads(raw)))
    admission = admission_assess(args.role)
    power = host_power()
    need(all((admission[k] is True for k in ('diskWholeAdmitted', 'artifactWholeAdmitted', 'metadataSourceInventoryAdmitted'))), 'ORIGINAL_WHOLE_ADMISSION_REFUSED')
    need(power['AC'] or power['batteryPercent'] >= 30, 'ORIGINAL_POWER_REFUSED')
    if planned['driver'] in ('native', 'maintenance', 'owner') and args.node is None:
        import shutil
        args.node = shutil.which('node')
    return supervisor_publish_continuation(args,planned,selected,contract=contract,reader=reader,preserved=preserved,admission=admission,power=power,q=q,source_eligibility=source_eligibility)

def supervisor_validate_dispatch_input(args):
    """Bound untrusted CLI DATA before any cohort or authority publication."""
    fields={'candidate','role','through','inspect_prefix_budget','node','image','storage_anchor','storage_anchor_sha','accepted_short','accepted_short_sha','old_fault','old_fault_sha','gate_proof','approved_source'}
    values=vars(args);need(set(values)==fields,'EXACT_SOURCE_DISPATCH_FIELDS')
    need(type(args.inspect_prefix_budget)is bool,'DISPATCH_INSPECT_TYPE')
    need(args.candidate is None and args.inspect_prefix_budget or type(args.candidate)is str and re.fullmatch('[a-f0-9]{64}',args.candidate)is not None,'DISPATCH_CANDIDATE')
    from aeris_runtime.integrated_release import roles
    declared=roles();need(type(args.role)is str and args.role in declared and(args.through is None or type(args.through)is str and args.through in declared),'DISPATCH_ROLE')
    need(type(args.inspect_prefix_budget)is bool,'DISPATCH_INSPECT_TYPE')
    for name in('node','image','storage_anchor','accepted_short','old_fault'):
        value=values[name];need(value is None or type(value)is str and 0<len(value.encode('utf-8'))<=4096,'DISPATCH_PATH_BOUND')
    for name in('storage_anchor_sha','accepted_short_sha','old_fault_sha'):
        value=values[name];need(value is None or type(value)is str and re.fullmatch('[a-f0-9]{64}',value)is not None,'DISPATCH_SHA')
    for name,maximum in(('gate_proof',7),('approved_source',8)):
        value=values[name];need(type(value)is list and len(value)<=maximum and all(type(v)is str and 0<len(v.encode('utf-8'))<=4096 for v in value),'DISPATCH_FINITE_REFS')
        need(len(set(value))==len(value),'DISPATCH_DUPLICATE_REFS')
    for value in args.gate_proof:
        need('#'in value,'DISPATCH_GATE_REF_SCHEMA');path,digest=value.rsplit('#',1)
        need(bool(path)and '\0'not in path and '..'not in Path(path).parts and re.fullmatch('[a-f0-9]{64}',digest)is not None,'DISPATCH_GATE_REF_SCHEMA')
    for value in args.approved_source:
        ref=json.loads(value,object_pairs_hook=owned_unique)
        need(type(ref)is dict and set(ref)=={'path','bytes','sha256'}and type(ref['path'])is str and 0<len(ref['path'].encode('utf-8'))<=4096 and '\0'not in ref['path']and '..'not in Path(ref['path']).parts and type(ref['bytes'])is int and 0<ref['bytes']<=32768 and type(ref['sha256'])is str and re.fullmatch('[a-f0-9]{64}',ref['sha256'])is not None,'DISPATCH_APPROVED_SOURCE_REF_SCHEMA')
    need(len(canonical(values))<=8192,'DISPATCH_ORIGINAL_BOUND_BEFORE_GENESIS')
    return values

def supervisor_host_document(args,planned,*,contract,reader,preserved,admission,power,q,source_sha):
    """Same exact original document used for pre-genesis proof and publication."""
    supervisor_validate_dispatch_input(args)
    need(type(args.candidate)is str and re.fullmatch('[a-f0-9]{64}',args.candidate)is not None,'PUBLISH_EXACT_CANDIDATE')
    host = {'format': 'aeris-betasim25-root-host-qualification', 'version': 1, 'candidateSHA256': args.candidate, 'role': args.role, 'slot': planned['slot'], 'status': 'SOURCE_AND_HOST_SCREEN_ONLY_RUNTIME_GATES_STILL_REQUIRED', 'selectedModuleOriginVerified': True, 'dispatchInput': vars(args), 'sourceContractSHA256': sha(canonical(contract)), 'readerRehearsalSHA256': sha(canonical(reader)), 'preservedRetainedSlotsSHA256': sha(canonical(preserved)), 'verifiers': {str(p.relative_to(SOURCE_ROOT)): sha(p.read_bytes()) for p in (Path(__file__), Path(__file__), SOURCE_ROOT / 'planning/betasimrc02/runtime-betasim25-repair01/reader_contract.py', Path(__file__))}, 'admission': {k: admission[k] for k in ('diskWholeAdmitted', 'artifactWholeAdmitted', 'metadataSourceInventoryAdmitted', 'actualFreeBytes', 'requiredWholeFreeBytes', 'currentHostMetadataBytes', 'futureSharedMetadataBytes', 'metadataCapBytes', 'artifactCurrentBytes')}, 'admissionFullResultSHA256': sha(canonical(admission)), 'hostPower': power, 'adminPrefixBudget': q, 'adminSourceSHA256': source_sha, 'flightAcceptance': False, 'automaticRetry': False, 'authorityRestorable': False}
    need(len(canonical(host))<=8192,'HOST_DOCUMENT8K_BEFORE_GENESIS')
    return host

def supervisor_publish_control(args,planned,*,contract,reader,preserved,admission,power,q,source_sha,prepared_host=None):
    """Actual no-replace publisher for host and capsule; no actor or consume."""
    host=supervisor_host_document(args,planned,contract=contract,reader=reader,preserved=preserved,admission=admission,power=power,q=q,source_sha=source_sha)
    need(prepared_host is None or canonical(prepared_host)==canonical(host),'PREPARED_HOST_EXACT_BEFORE_PUBLICATION')
    host_ref = supervisor_put_report(ROOT / 'evidence/betarc01/reports' / ('betasim25-repair01-' + args.role + '-host01.json'), host, kind='host')
    from aeris_runtime.control_publications import authorization_document
    capsule=authorization_document(args.candidate,args.role,planned['slot'],sha((__import__('aeris_runtime.paths',fromlist=['PACKAGE_ROOT']).PACKAGE_ROOT/'assets/release-plan-h13.json').read_bytes()),host_ref)
    cap = supervisor_put_report(ROOT / 'evidence/betarc01/reports' / ('betasim25-repair01-' + args.role + '-authorization01.json'), capsule, kind='authorization')
    return host_ref,cap

def supervisor_publish_continuation(args,planned,selected,*,contract,reader,preserved,admission,power,q,source_eligibility):
    """The actual main's publication path, after genuine screening.
    Actor-inert tests may supply validator DATA at this exact continuation;
    fixture data is neither a packaged candidate nor execution qualification.
    """
    global _ATTEMPT_READY,_TERMINAL_HANDLED
    require_whole_objective()
    from aeris_runtime.release_plan_h13 import require_funded_execution_role,role
    from aeris_runtime.pipeline_contract import require_closed_contract
    require_funded_execution_role(args.role)
    need(planned==role(args.role)and contract==require_closed_contract(),'CURRENT_SCREENED_SOURCE_CONTINUATION')
    need(reader.get('status')=='PASS_REAL_READERS_NOT_ANDROID_QUALIFICATION'and reader.get('actorStarted')is False and reader.get('executionAuthorized')is False,'GENUINE_READER_DATA_BEFORE_GENESIS')
    need(all(admission[k]is True for k in('diskWholeAdmitted','artifactWholeAdmitted','metadataSourceInventoryAdmitted'))and q['admitted']is True,'ORIGINAL_RESOURCE_GATES_BEFORE_GENESIS')
    need(power['AC']or power['batteryPercent']>=30,'ORIGINAL_POWER_BEFORE_GENESIS')
    need(_ATTEMPT_READY is None,'ONE_SCREENED_ATTEMPT_NO_RETRY')
    source_sha=sha(Path(__file__).read_bytes())
    prepared_host=supervisor_host_document(args,planned,contract=contract,reader=reader,preserved=preserved,admission=admission,power=power,q=q,source_sha=source_sha)
    _ATTEMPT_READY={'candidate':args.candidate,'role':args.role,'pid':os.getpid(),'sourceSHA256':sha(Path(__file__).read_bytes())}
    from .early_epoch import prepare_registry
    prepare_registry(args.role)
    L.arm_attempt(args.candidate)
    L.initialize_cohort(args.candidate)
    journal=A.open_journal()
    source_sha = sha(Path(__file__).read_bytes())
    host_ref,cap=supervisor_publish_control(args,planned,contract=contract,reader=reader,preserved=preserved,admission=admission,power=power,q=q,source_sha=source_sha,prepared_host=prepared_host)
    argv = supervisor_build_argv(args, planned, selected, cap)
    maximum = 1200 if planned['kind'] == 'integrated' else 600
    raw_start = A.offsets()
    intent = dispatch_intent(argv,role=args.role,candidate=args.candidate,host_ref=host_ref,authorization_ref=cap,source_sha=source_sha,maximum=maximum,source_eligibility=source_eligibility,raw_start=raw_start)
    journal.append('intent', canonical(intent), role=args.role, encoded_limit=supervisor_NORMAL_ROLE_BYTES)
    result = supervisor_capture_root(argv, role=args.role, candidate=args.candidate, maximum=maximum, raw_start=raw_start, spawn=subprocess.Popen)
    if not result['status'].startswith('ROOT_EXIT0'):
        terminal={'format':'aeris-betasim25-qualified-child-failure','version':1,'status':'FAILED_STOP_NO_RETRY_NOT_ACCEPTANCE','candidateSHA256':args.candidate,'role':args.role,'originalCaptureResult':result,'rawDurabilityScope':'ORIGINAL_CAPTURE_OBSERVATION_NOT_CURRENT_REVALIDATION','flightAcceptance':False,'resultAppendRetried':False}
        try:
            ref=A.final_record_once(terminal);result={**result,'terminalRef':ref}
        except BaseException as terminal_error:
            result={'status':'FAILED_FINAL_PUBLICATION_UNCERTAIN_NO_RETRY','originalCaptureResult':result,'terminalFailure':A.source_failure(terminal_error),'flightAcceptance':False,'resultAppendRetried':False}
        _TERMINAL_HANDLED=True
    raw=canonical(result);need(len(raw)<=8192,'BOUNDED_SUPERVISOR_RESULT8K');sys.stdout.write(raw.decode('utf-8'))
    raise SystemExit(0 if result['status'].startswith('ROOT_EXIT0') else 1)

def dispatch_intent(argv,*,role,candidate,host_ref,authorization_ref,source_sha,maximum,source_eligibility,raw_start):
    need(type(argv)is list and argv[:7]==[sys.executable,'-I','-S','-B',str(Path(__file__).resolve()),'--mode','owned'],'CANONICAL_OWNED_ENTRY_ARGV')
    need(role in ADMIN_BOUNDS and type(candidate)is str and len(candidate)==64 and maximum in(600,1200),'SOURCE_INTENT_ROLE_AND_BOUND')
    need(source_sha==sha(Path(__file__).read_bytes()),'SOURCE_INTENT_SAME_CANONICAL_ENTRY')
    need(set(raw_start)=={'stdout','stderr'}and all(type(v)is int and v>=0 for v in raw_start.values()),'SOURCE_INTENT_RAW_PREFIX')
    return {'kind':'intent','version':1,'role':role,'candidate':candidate,'argvSHA256':sha(canonical(argv)),'argvSourceRef':host_ref,'authorizationRef':authorization_ref,'adminSourceSHA256':source_sha,'maximumSeconds':maximum,'captureBoundBytes':supervisor_RAW_CAPTURE_BYTES,'phaseEligibility':source_eligibility,'rawStart':raw_start,'startedHostNs':time.monotonic_ns()}

def supervisor_capture_root(argv, *, role, candidate, maximum, raw_start=None, spawn=subprocess.Popen):
    """Exact raw streams are durably appended as observed, without per-read framing.
 A runtime traceback/nonzero consumes the already funded failure disposition.
 Normal packing is assessed only after natural exit, never a reason to kill.
 """
    need(maximum in (600, 1200) and role in ADMIN_BOUNDS, 'ORIGINAL_DEADLINE_AND_ROLE')
    journal = A.open_journal()
    raw_start = A.offsets() if raw_start is None else raw_start
    need(raw_start == A.offsets(), 'RAW_START_EXACT_PREFIX')
    row = [x for x in journal.state['rows'] if x['role'] == role]
    need(len(row) == 1 and row[0]['kind'] == 'intent' and (not row[0]['failure']), 'EXACT_DURABLE_INTENT_BEFORE_SPAWN')
    from aeris_runtime.product_inputs import CONTRACT
    from .history_phase import support_contract, child_environment
    eligibility = support_contract(json.loads(CONTRACT.read_bytes()))
    need(eligibility['supported'], 'UNKNOWN_SOURCE_ADDITIVE_PROFILE_REFUSED_BEFORE_ROOT_SPAWN')
    intent = json.loads(row[0]['raw'])
    need(intent.get('phaseEligibility') == eligibility, 'ORIGINAL_ELIGIBILITY_CHANGED_BEFORE_DISPATCH')
    need(len(argv) >= 5 and argv[0] == sys.executable and (argv[1:4] == ['-I', '-S', '-B']) and (argv[4] == str(Path(__file__).resolve())), 'ISOLATED_HELD_ROOT_STARTUP_REQUIRED')
    need(intent.get('role') == role and intent.get('candidate') == candidate and (intent.get('argvSHA256') == sha(canonical(argv))), 'ORIGINAL_DISPATCH_ARGV_SOURCE_JOIN')
    role_encoded = row[0]['encodedBytes']
    observed = {k:0 for k in ('stdout','stderr')}
    observed_sha = {k:hashlib.sha256()for k in observed}
    output = {k:bytearray()for k in observed}
    durable_output = {k:bytearray()for k in observed}
    pipe_eof={k:False for k in observed};result_committed=False
    def observation():
        streams={k:{'observedBytes':observed[k],'observedSHA256':observed_sha[k].hexdigest(),'capturedPrefixBytes':len(output[k]),'capturedPrefixSHA256':sha(output[k]),'durableBytes':len(durable_output[k]),'durableSHA256':sha(durable_output[k]),'durableComplete':observed[k]==len(durable_output[k])}for k in observed}
        A.record_capture_observation(role,journal.context,streams,pipe_eof,result_committed,raw_start)
    observation()
    from .raw_arena import Arena
    arena=Arena(journal);arena.ensure()
    from .early_epoch import root_spawn_kwargs
    process = spawn(argv, cwd=ROOT, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, **root_spawn_kwargs(role, child_environment()))
    journal.child_started(process.pid)
    sel = selectors.DefaultSelector()
    start = time.monotonic_ns()
    failure = None
    complete = False
    stop_deadline = None
    runtime_failure = False
    try:
        for label, stream in [('stdout', process.stdout), ('stderr', process.stderr)]:
            os.set_blocking(stream.fileno(), False)
            sel.register(stream, selectors.EVENT_READ, label)
        while sel.get_map():
            now = time.monotonic_ns()
            if failure is None and now - start > maximum * 10 ** 9:
                failure = 'OWNED_ROOT_TIMEOUT'
            if failure is not None and stop_deadline is None:
                if process.poll() is None:
                    process.send_signal(signal.SIGTERM)
                stop_deadline = now + 60 * 10 ** 9
            if stop_deadline is not None and now > stop_deadline:
                raise TimeoutError('OWNED_ROOT_CLOSE_STILL_PENDING')
            for key, _ in sel.select(0.2):
                if arena.capacity()==0:
                    failure='RAW_GLOBAL_OR_ROLE_QUOTA_REACHED_EOF_NOT_OBSERVED'
                    raise ValueError(failure)
                ticket=arena.reserve_read(key.data,8192)
                block=os.read(key.fd,ticket.maximum)
                if not block:
                    pipe_eof[key.data]=True;observation()
                    arena.accept(ticket,b'')
                    sel.unregister(key.fileobj)
                    continue
                observed[key.data]+=len(block);observed_sha[key.data].update(block)
                output[key.data].extend(block)
                observation()
                try:arena.accept(ticket,block)
                except BaseException:
                    counts=arena.durable_counts
                    if counts is not None and counts[key.data]==raw_start[key.data]+len(durable_output[key.data])+len(block):durable_output[key.data].extend(block)
                    observation();raise
                durable_output[key.data].extend(block)
                observation()
                if key.data == 'stderr':
                    runtime_failure = True
            observed_exit = process.poll()
            if observed_exit is not None and observed_exit != 0:
                runtime_failure = True
        complete = True
        code = process.wait(timeout=5)
    except BaseException as error:
        failure = failure or A.source_failure(error)
        A.remember_capture_failure(role,candidate,failure)
        if process.poll() is None:
            process.send_signal(signal.SIGTERM)
            try:
                process.wait(timeout=60)
            except subprocess.TimeoutExpired:
                # rootExit=None records pending natural/forced closure. Keep
                # the original transport cause rather than replacing it.
                pass
        code = process.poll()
    finally:
        sel.close()
        process.stdout.close()
        process.stderr.close()
    typed = False
    try:
        value = json.loads(bytes(output['stdout']))
        typed = type(value) is dict and len(output['stdout']) <= supervisor_SUCCESS_STDOUT_BYTES and (not output['stderr']) and (type(value.get('status')) is str) and bool(value['status']) and ('FAIL' not in value['status'])
    except (ValueError, UnicodeError):
        pass
    status = 'ROOT_EXIT0_TYPED_OUTPUT_NOT_ACCEPTANCE' if code == 0 and failure is None and complete and typed else 'FAILED_STOP_NO_RETRY_NOT_ACCEPTANCE'
    result = {'runtimeFailureObserved': runtime_failure or code not in (None, 0), 'kind': 'result', 'version': 1, 'role': role, 'candidate': candidate, 'status': status, 'rootPID': process.pid, 'rootExit': code, 'durationNs': time.monotonic_ns() - start, 'wrapperFailure': failure, 'originalCaptureComplete': complete and output == durable_output, 'flightAcceptance': False, 'raw': A.raw_reference(raw_start,durable_output,arena=arena)}
    if not result['status'].startswith('ROOT_EXIT0'):
        result['observedRaw'] = {k: {'observedBytes': observed[k], 'observedSHA256': observed_sha[k].hexdigest(), 'capturedPrefixBytes': len(v), 'capturedPrefixSHA256': sha(v), 'durableBytes': len(durable_output[k]), 'durableSHA256':sha(durable_output[k]), 'durableComplete': observed[k] == len(durable_output[k])} for k, v in output.items()}
        result['physicalArena']={'path':str(arena.path),'sparseLogicalBytes':131072,'observedBytesNotSparseEOF':sum(observed.values()),'durableCounts':arena.durable_counts or {'stdout':journal.cursor['stdout'],'stderr':journal.cursor['stderr']},'countsUncertain':bool(arena.failed or journal.cursor['pending']is not None)}
    A.remember_capture(result)
    if failure is not None:A.remember_capture_failure(role,candidate,failure)
    journal = A.open_journal()
    normal = A.failure_result_bytes(result)
    normal_size = journal.encoded_size('result', normal, role=role, failure=not status.startswith('ROOT_EXIT0'))
    admin_size = role_encoded + normal_size + sum(map(len, output.values()))
    if status.startswith('ROOT_EXIT0'):
        if admin_size > min(supervisor_NORMAL_ROLE_BYTES, ADMIN_BOUNDS[role]):
            result.update(status='FAILED_STOP_NO_RETRY_NOT_ACCEPTANCE', wrapperFailure='NORMAL_SOURCE_ADMIN_PROFILE_BOUND')

    encoded_result = A.failure_result_bytes(result) if not result['status'].startswith('ROOT_EXIT0') else canonical(result)
    need(len(encoded_result) <= 8192, 'BOUNDED_RESULT8K_OR_PENDING_NO_RETRY')
    result=json.loads(encoded_result)
    journal.append('result', encoded_result, role=role, failure=not result['status'].startswith('ROOT_EXIT0'))
    result_committed=True;observation()
    return result

def supervisor_failure(error):
    ready=type(_ATTEMPT_READY)is dict and _ATTEMPT_READY.get('pid')==os.getpid()and _ATTEMPT_READY.get('role') in __import__('planning.betasimrc02.runtime-betasim25-repair01.funding_scope',fromlist=['funded_roles']).funded_roles()and _ATTEMPT_READY.get('sourceSHA256')==sha(Path(__file__).read_bytes())
    if not ready:
        record={'status':'SCREENING_REFUSED_NO_PUBLICATION','failure':A.source_failure(error),'publicationAttempted':False,'flightAcceptance':False}
        raw=canonical(record);need(len(raw)<=8192,'EARLY_BOUNDED_REFUSAL');sys.stdout.write(raw.decode('utf-8'));return 1
    try:record=A.final_failure_once(error,role=_ATTEMPT_READY['role'])
    except BaseException as uncertain:
        record={'status':'FAILED_FINAL_PUBLICATION_UNCERTAIN_NO_RETRY','rawDurability':'UNVERIFIED_OR_PARTIAL_SEE_ORIGINALS','failure':A.source_failure(error),'finalFailure':A.source_failure(uncertain),'flightAcceptance':False,'resultAppendRetried':False}
    raw=canonical(record);need(len(raw)<=8192,'SOURCE_FINAL_EMISSION8K');sys.stdout.write(raw.decode('utf-8'));return 1

def main():
    global _ATTEMPT_READY,_TERMINAL_HANDLED
    _ATTEMPT_READY=None;_TERMINAL_HANDLED=False
    from aeris_runtime.release_plan_h13 import UnfundedExecutionRole
    p=argparse.ArgumentParser(add_help=False,allow_abbrev=False);p.add_argument('--mode',choices=('supervise','owned'),required=True)
    a,rest=p.parse_known_args();sys.argv=[sys.argv[0],*rest]
    if a.mode=='supervise':
        try:return supervisor_main()
        except UnfundedExecutionRole:
            sys.stdout.write(canonical({'status':'ROLE_OUTSIDE_FUNDED_FRESH_ONLY_SCOPE_NO_PUBLICATION','actorsStarted':False,'publicationAttempted':False,'flightAcceptance':False}).decode('utf-8'));return 2
        except SystemExit as error:
            if error.code==0:return 0
            if error.code==1 and _TERMINAL_HANDLED:return 1
            if _ATTEMPT_READY is not None:return supervisor_failure(error)
            raise
        except BaseException as error:return supervisor_failure(error)
    if a.mode=='owned':return owned_main()
    raise ValueError('NO_OFFLINE_AUDIT_MODE_IN_ACTOR_ENTRY')
if __name__=='__main__':
    try:raise SystemExit(main())
    finally:
        from .early_epoch import close_supervisor
        close_supervisor()
