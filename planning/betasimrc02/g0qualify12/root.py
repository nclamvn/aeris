"""Single source-held G3LIVE release dispatcher with a fresh historical gate.

No old candidate is relabeled; each role still needs the original execution
capsule and all independent same-candidate prerequisites. Cold checking happens
before profile creation, never on the live input/Guardian path.
"""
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

ROOT = Path(__file__).resolve().parents[3]
IDENTITY = {'--candidate', '--candidate-sha', '--role', '--inspect',
            '--execute-authorization', '--execute-authorization-sha'}


def need(value, reason):
    if not value:
        raise ValueError('G3DRAIN_ROOT_' + reason)


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def unique(pairs):
    result = {}
    for name, value in pairs:
        need(name not in result, 'DUPLICATE_JSON_KEY')
        result[name] = value
    return result


def resource_admission(role_name):
    from planning.betasimrc02.g0qualify12.admission import assess
    return assess(role_name=role_name)


def historical_gate(graph,role_name):
    """Fresh bounded history observation; completed original roots stay sealed."""
    from planning.betasimrc02.g0qualify12.history import run
    return run(graph,role_name)


def preserved_startup_failure(graph):
    """Cold original preservation, outside all live Inventory/Budget locks."""
    from aeris_runtime.integrated_release import config
    from aeris_runtime.inventory import verify_retained_startup_failure
    row=config()['retainedStartupFailure']
    for key in('candidateManifest','finalReport'):
        ref=row[key];need(graph['pins'].get(ref['path'])==ref['sha256'],'RETAINED_STARTUP_SOURCE_REF')
    return verify_retained_startup_failure()


def preserved_boot08(graph):
    """Exact prior selected source and three actual attempts, never new credit."""
    ref='planning/betasimrc02/g3pipeline09/source-manifest.json'
    expected='2f51fdf0bb4190ab917c9b9ae61f086bdb6a6c13527926f407d570ab08027039'
    need(graph['pins'].get(ref)==expected and digest(ROOT/ref)==expected,'PIPELINE09_IMMUTABLE_MANIFEST')
    baseline=json.loads((ROOT/ref).read_bytes(),object_pairs_hook=unique)
    candidate=ROOT/'evidence/nativejournal17/candidates'/baseline['baseCandidateSHA256']
    from aeris_runtime.candidate import load
    old=load(candidate,baseline['baseCandidateSHA256'])
    for name,expected_sha in old['sourceSHA256'].items():need(digest(candidate/'source'/name)==expected_sha,'BOOT08_SOURCE_CHANGED')
    for name,expected_sha in old['productInputClosure']['pins'].items():need(digest(ROOT/name)==expected_sha,'BOOT08_PRODUCT_CHANGED')
    domains=baseline['preservedOriginals']['domains'];observed={}
    for slot,row in domains.items():
        scope=ROOT/'evidence/betarc01'/slot;rows={}
        for path in scope.rglob('*'):
            need(not path.is_symlink(),'BOOT08_RETAINED_ALIAS')
            if path.is_file():rows[str(path.relative_to(ROOT))]=digest(path)
        encoded=(json.dumps(rows,sort_keys=True,separators=(',',':'))+'\n').encode()
        need(len(rows)==row['files']and hashlib.sha256(encoded).hexdigest()==row['exactPathSHAMapSHA256'],'BOOT08_EXACT_MEMBERSHIP_AND_SHA')
        observed[slot]=len(rows)
    return {'candidateSHA256':baseline['baseCandidateSHA256'],'sourceFiles':len(old['sourceSHA256']),'productPins':len(old['productInputClosure']['pins']),'domains':observed,'executionCredit':False,'failedOwnershipRefunded':False}


def preserved_store10(graph):
    name='planning/betasimrc02/g3store10/source-manifest-revision01.json';expected='f2584be6621e763b30c48ea0d842fb44a4e404f82f884f8da60c780b331d0bb0'
    need(graph['pins'].get(name)==expected and digest(ROOT/name)==expected,'STORE10_HISTORICAL_MANIFEST')
    value=json.loads((ROOT/name).read_bytes(),object_pairs_hook=unique);stage=ROOT/'planning/betasimrc02/g3store10/runtime/source'
    rows=value['sourceSHA256'];actual={}
    for path in stage.rglob('*'):
        need(not path.is_symlink(),'STORE10_SOURCE_ALIAS')
        if path.is_file():actual[str(path.relative_to(stage))]=digest(path)
    need(actual==rows and len(actual)==186,'STORE10_EXACT186_HISTORICAL_BYTES')
    prior=json.loads((stage/'aeris_runtime/assets/product-input-closure.json').read_bytes());need(len(prior['pins'])==350,'STORE10_ORIGINAL350')
    for relative,h in prior['pins'].items():
        path=ROOT/relative;need(not any(q.is_symlink()for q in[path,*path.parents])and path.is_file()and digest(path)==h,'STORE10_ORIGINAL_PIN')
    plan=json.loads((stage/'aeris_runtime/assets/integrated-release.json').read_bytes())
    for row in plan['steps']:
        p=ROOT/'evidence/betarc01'/row['slot'];need(not p.exists()and not p.is_symlink(),'STORE10_NEVER_CREATED_NAMESPACE')
    for relative in(plan['profileHome'],plan['metadataRoot']):
        p=ROOT/relative;need(not p.exists()and not p.is_symlink(),'STORE10_NEVER_CREATED_PROFILE_OR_ESCROW')
    result=subprocess.run(['/bin/ps','-axo','pid=,ppid=,command='],stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=2)
    need(result.returncode==0 and not result.stderr and len(result.stdout)<=2**20,'STORE10_PROCESS_OBSERVATION')
    root=str(ROOT/'planning/betasimrc02/g3store10/root.py')
    need(not any(re.search(r'(?:^|\s)'+re.escape(root)+r'(?:\s|$)',line)for line in result.stdout.decode('utf-8','strict').splitlines()),'STORE10_NO_OLD_RUNTIME_PROCESS')
    return {'manifestSHA256':expected,'historicalSourceFiles':186,'oldPins':350,'oldEngineImported':False,'historicalPreservationOnly':True,'failedLeaseCredit':False}


def preserved_failed_slot(graph):
    """Bind all retained slots; qualified historical data is not new execution credit."""
    name='evidence/betasim-g3-life/drain06/retained-slots01.json'
    expected='51819bf2abc6aafa9536404b8064f703f229acbe30f63d6cdae2cf072fa5fa77'
    path=ROOT/name
    need(not any(p.is_symlink() for p in [path,*path.parents]) and path.is_file()
         and 0 < path.stat().st_size <= 32768 and graph['pins'].get(name)==expected
         and digest(path)==expected,'FAILED_SLOT_BASELINE')
    prior=json.loads(path.read_bytes(),object_pairs_hook=unique)
    need(prior.get('format')=='aeris-drain06-retained-slots'
         and type(prior.get('version'))is int and prior['version']==1
         and prior.get('scope')=='RETAINED_ORIGINAL_DATA_NOT_NEW_EXECUTION_CREDIT'
         and prior.get('normalColdInstallSlot')=='m3001'
         and prior.get('authorityRestorable')is False and prior.get('retryArchiveResetAuthorized')is False,
         'FAILED_SLOT_BASELINE_SCOPE')
    slots=prior.get('slots')
    need(type(slots)is dict and set(slots)=={'m2601','m2701','m2801','m3001','m3002'},'FAILED_SLOT_EXACT_THREE')
    counts={}
    for slot,rows in slots.items():
        need(type(rows)is dict and len(rows)=={'m2601':38,'m2701':38,'m2801':46,'m3001':45,'m3002':42}[slot],'FAILED_SLOT_EXACT_MEMBERS')
        for relative,expected_sha in rows.items():
            need(type(relative)is str and relative.startswith('evidence/betarc01/'+slot+'/')
                 and '..'not in Path(relative).parts and type(expected_sha)is str
                 and re.fullmatch('[a-f0-9]{64}',expected_sha),'FAILED_SLOT_PATH')
            target=ROOT/relative
            need(not any(p.is_symlink()for p in[target,*target.parents]) and target.is_file()
                 and digest(target)==expected_sha,'FAILED_SLOT_CHANGED:'+relative)
        observed=set()
        for target in (ROOT/'evidence/betarc01'/slot).rglob('*'):
            need(not target.is_symlink(),'FAILED_SLOT_MEMBER_ALIAS')
            if target.is_file():observed.add(str(target.relative_to(ROOT)))
        need(observed==set(rows),'FAILED_SLOT_MEMBERSHIP_CHANGED:'+slot)
        counts[slot]=len(rows)
    startup=preserved_startup_failure(graph)
    boot08=preserved_boot08(graph)
    store10=preserved_store10(graph)
    return {'retainedStartupFailure':startup,'retainedBoot08':boot08,'retainedHistoricalStore10':store10,'slots':counts,'files':sum(counts.values()),
            'source':'RETAINED_ORIGINALS_NOT_NEW_EXECUTION_CREDIT',
            'archiveAuthorized':False,'retryAuthorized':False,'authorityRestorable':False}


def _main():
    seen=set()
    for arg in sys.argv[1:]:
        key=arg.split('=')[0]
        if key in IDENTITY:
            need(key not in seen,'DUPLICATE_IDENTITY')
            seen.add(key)
    parser=argparse.ArgumentParser(allow_abbrev=False)
    for name in ('candidate','candidate-sha','role'):
        parser.add_argument('--'+name,required=True)
    parser.add_argument('--inspect',action='store_true')
    parser.add_argument('--execute-authorization')
    parser.add_argument('--execute-authorization-sha')
    args,rest=parser.parse_known_args()
    selected=Path(args.candidate).absolute()
    os.environ.update(AERIS_REPOSITORY_ROOT=str(ROOT),AERIS_CANDIDATE_DIR=str(selected),
        AERIS_CANDIDATE_SHA256=args.candidate_sha,PYTHONDONTWRITEBYTECODE='1')
    sys.dont_write_bytecode=True
    sys.path[:0]=[str(selected/'source'),str(ROOT)]
    from aeris_runtime.candidate import load
    from aeris_runtime.entry import module_origin_receipt
    from aeris_runtime.product_inputs import validate
    from aeris_runtime.pipeline_contract import require_closed_contract
    from aeris_runtime.integrated_release import config
    from aeris_runtime.release_plan_h13 import role,plan,require_execution
    manifest=load(selected,args.candidate_sha)
    module_origin_receipt(selected)
    graph=validate(manifest['productInputClosure'])
    entry=Path(__file__).resolve()
    need(graph['pins'].get(str(entry.relative_to(ROOT)))==digest(entry),'HELD_ROOT')
    if not args.inspect:
        from planning.betasimrc02.g0qualify12.history_phase import session
        session().bind(graph)
    planned=role(args.role)
    forbidden=IDENTITY|{'--slot','--campaign-slot','--run','--seconds',
                        '--remaining-generations','--scenario','--spec'}
    need(not any(arg.split('=')[0]in forbidden for arg in rest),'NO_ROLE_OVERRIDE')
    if manifest.get('label')=='betasim-rc02-code-mock-hold':
        raise SystemExit('CODE_MOCK_PACKAGE_NOT_RUNTIME_QUALIFIED_NO_ACTORS')
    require_closed_contract()
    prior_slot=preserved_failed_slot(graph)
    # Actual source_pin/read_index reads happen before historical subprocess,
    # profile creation, WorkbenchRuntime bootstrap or any emulator launch.
    from types import SimpleNamespace
    from planning.betasimrc02.g0qualify12.reader_contract import rehearse
    spec_path=ROOT/config()['profileSpec']
    spec_raw=spec_path.read_bytes()
    reader_proof=rehearse(SimpleNamespace(repo=ROOT,manifest=manifest,
        spec_path=spec_path,specSHA256=hashlib.sha256(spec_raw).hexdigest(),
        spec=json.loads(spec_raw)))
    drivers={'forensic':entry.with_name('fresh.py'),
        'sdk':ROOT/'planning/betaandroid02/runtime/sdk.py',
        'native':ROOT/'planning/betaandroid02/runtime/native.py',
        'maintenance':ROOT/'planning/betasimrc02/runtime/archive.py',
        'owner':ROOT/'planning/betasimrc02/g3live/owner.py',
        'observe':ROOT/'planning/betasimrc02/g3live/reboot_owner.py'}
    need(planned['driver']in drivers,'FINITE_DRIVER_KIND')
    driver=drivers[planned['driver']]
    need(graph['pins'].get(str(driver.relative_to(ROOT)))==digest(driver),'HELD_DRIVER')
    admission=resource_admission(args.role)
    admitted=all(admission[k]is True for k in ('diskWholeAdmitted','artifactWholeAdmitted',
                                             'metadataSourceInventoryAdmitted'))
    if not admitted:
        if args.inspect:
            print(json.dumps({'role':args.role,'planned':planned,'historicalGate':'NOT_RUN_RESOURCE_REFUSED',
                'admission':admission,'actorsStarted':False,'flightAcceptance':False}))
            return
        raise ValueError('G3DRAIN_ROOT_WHOLE_RELEASE_ADMISSION_BEFORE_HISTORY_WRITE')
    if args.inspect:
        print(json.dumps({'role':args.role,'planned':planned,'historicalGate':'NOT_RUN_READONLY_INSPECTION_NOT_ACTOR_ELIGIBILITY','readerRehearsal':reader_proof,'preservedPriorSlot':prior_slot,'admission':admission,'actorsStarted':False,'flightAcceptance':False}))
        return
    history=historical_gate(graph,args.role)
    admission=resource_admission(args.role)
    admitted=all(admission[k]is True for k in ('diskWholeAdmitted','artifactWholeAdmitted','metadataSourceInventoryAdmitted'))
    need(admitted,'WHOLE_RELEASE_ADMISSION_NO_SLOT')
    require_execution(args.role,args.candidate_sha,args.execute_authorization,
                      args.execute_authorization_sha)
    os.environ['AERIS_H13_EXECUTION_AUTH']=args.execute_authorization
    os.environ['AERIS_H13_EXECUTION_SHA']=args.execute_authorization_sha
    from planning.betasimrc02.g0qualify12.history_phase import session
    session().consume() # Durable source eligibility, never replacement H13 authority.
    if args.role=='fresh-install':
        from planning.betasimrc02.g0qualify12.profile import provision
        provision()
    argv=[str(driver),'--candidate',str(selected),'--candidate-sha',args.candidate_sha,
          '--spec',str(ROOT/config()['profileSpec']),*rest]
    if planned['driver']=='sdk':argv+=['--role',args.role]
    if planned['driver']=='native':argv+=['--slot',planned['slot'],'--run',planned['run']]
    if planned['driver']=='maintenance':argv+=['--campaign-slot',planned['slot'],'--run',planned['run']]
    if planned['driver']=='owner':
        argv+=['--campaign-slot',planned['slot'],'--run',planned['run'],
               '--seconds',str(planned['seconds']),
               '--remaining-generations',str(planned['remainingGenerations']),
               '--scenario',str(ROOT/plan()['sourceScenario'])]
    if planned['driver']in ('forensic','sdk'):
        argv+=['--execute-authorization',args.execute_authorization,
               '--execute-authorization-sha',args.execute_authorization_sha]
    sys.argv=argv
    runpy.run_path(driver,run_name='__main__')


def main():
    if '--inspect'in sys.argv[1:]:return _main()
    sys.path.insert(0,str(ROOT))
    from planning.betasimrc02.g0qualify12.history_phase import run_root
    return run_root(_main)


if __name__=='__main__':
    raise SystemExit(main())
