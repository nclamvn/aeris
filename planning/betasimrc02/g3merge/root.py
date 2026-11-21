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
        raise ValueError('G3MERGE_ROOT_' + reason)


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def unique(pairs):
    result = {}
    for name, value in pairs:
        need(name not in result, 'DUPLICATE_JSON_KEY')
        result[name] = value
    return result


def resource_admission(role_name):
    from planning.betasimrc02.g3merge.admission import assess
    return assess(role_name=role_name)


def historical_gate(graph):
    """Fresh subprocess, bounded simultaneous pipe capture, exact held report."""
    names = ('planning/betasimrc02/g3gate/gate.py',
             'planning/betasimrc02/g3gate/policy.json')
    for name in names:
        path = ROOT/name
        need(not any(p.is_symlink() for p in [path,*path.parents]) and
             path.is_file() and graph['pins'].get(name) == digest(path), 'HELD_HISTORY_GATE')
    env = {k:v for k,v in os.environ.items() if k not in ('PYTHONPATH','PYTHONHOME')}
    env['PYTHONDONTWRITEBYTECODE'] = '1'
    start = time.monotonic_ns()
    process = subprocess.Popen([sys.executable,'-B',str(ROOT/names[0])], cwd=ROOT,
        env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    selector = selectors.DefaultSelector()
    buffers = {'stdout':bytearray(), 'stderr':bytearray()}
    try:
        for label, stream in [('stdout',process.stdout),('stderr',process.stderr)]:
            os.set_blocking(stream.fileno(),False)
            selector.register(stream,selectors.EVENT_READ,label)
        while selector.get_map():
            need(time.monotonic_ns()-start < 360_000_000_000,'HISTORY_GATE_TIMEOUT')
            for key,_ in selector.select(.2):
                raw = os.read(key.fd,8192)
                if not raw:
                    selector.unregister(key.fileobj)
                else:
                    buffers[key.data].extend(raw)
                    need(len(buffers[key.data]) <= (32768 if key.data=='stdout' else 8192),
                         'HISTORY_GATE_CAPTURE_BOUND')
        need(process.wait(timeout=2)==0 and not buffers['stderr'],'HISTORY_GATE_COMPLETE_EXIT')
    finally:
        selector.close()
        if process.poll() is None:
            process.kill()
            process.wait(timeout=5)
        process.stdout.close()
        process.stderr.close()
    summary=json.loads(buffers['stdout'],object_pairs_hook=unique)
    relative=summary.get('report')
    need(type(relative)is str and re.fullmatch(
        r'evidence/betasim-g3-gate/check-[0-9]{8}T[0-9]{12}Z/result\.json',relative),
        'HISTORY_REPORT_SCOPE')
    path=ROOT/relative
    need(not any(p.is_symlink() for p in [path,*path.parents]) and path.is_file()
         and 0<path.stat().st_size<=32768,'HISTORY_REPORT_REGULAR_BOUND')
    raw=path.read_bytes()
    need(summary.get('reportSHA256')==hashlib.sha256(raw).hexdigest(),'HISTORY_REPORT_SHA')
    report=json.loads(raw,object_pairs_hook=unique)
    expected={'format':'aeris-g3-separated-history-runtime-check','version':1,
        'historicalCompleteness':'INCOMPLETE_KNOWN_GAP',
        'historicalPreservationDelta':'STABLE_KNOWN_GAP_ONLY',
        'currentRuntimeSourceIntegrity':'PASS','historicalEligibilityOnly':True,
        'actorsAuthorized':False,'historicalOriginalCheckerStatus':'FAIL',
        'executionAdmission':'NOT_GRANTED_ALL_EXISTING_GATES_STILL_REQUIRED',
        'targetRestored':False,'guardsChanged':False,'ENDUREHistoryRewritten':False}
    for key,value in expected.items():
        need(type(report.get(key))is type(value) and report[key]==value,'HISTORY_RESULT_'+key)
    need(report.get('gateSourceSHA256')==graph['pins'][names[0]] and
         report.get('policySHA256')==graph['pins'][names[1]],'HISTORY_REPORT_HELD_CODE')
    cap=report.get('runtime',{}).get('capture',{})
    end=time.monotonic_ns()
    need(all(type(cap.get(k))is int for k in ('startedHostNs','finishedHostNs','classifiedHostNs'))
         and start<=cap['startedHostNs']<=cap['finishedHostNs']<=cap['classifiedHostNs']<=end
         and end-start<360_000_000_000,'HISTORY_REPORT_FRESH_CURRENT_PROCESS')
    for name in names:
        need(digest(ROOT/name)==graph['pins'][name],'HISTORY_GATE_CHANGED_DURING_RUN')
    return {'report':relative,'sha256':hashlib.sha256(raw).hexdigest(),
            'historicalEligibilityOnly':True,'actorsAuthorized':False}


def preserved_failed_slot(graph):
    """Bind both consumed slots; storage is never retry or execution credit."""
    name='evidence/betasim-g3-reader/merge04/failed-slots-baseline01.json'
    expected='3b874c3cbe8cb71c11d7c14a133064f9de62fe89ac387120a8f61f37bd008ade'
    path=ROOT/name
    need(not any(p.is_symlink() for p in [path,*path.parents]) and path.is_file()
         and 0 < path.stat().st_size <= 16384 and graph['pins'].get(name)==expected
         and digest(path)==expected,'FAILED_SLOT_BASELINE')
    prior=json.loads(path.read_bytes(),object_pairs_hook=unique)
    need(prior.get('format')=='aeris-g3merge-preserved-failed-slots'
         and type(prior.get('version'))is int and prior['version']==1
         and prior.get('scope')=='ORIGINAL_FAILED_DATA_ONLY_NOT_EXECUTION_CREDIT'
         and all(prior.get(k)is False for k in
                 ('archiveAuthorized','authorityRestorable','retryAuthorized')),
         'FAILED_SLOT_BASELINE_SCOPE')
    slots=prior.get('failedSlots')
    need(type(slots)is dict and set(slots)=={'m2601','m2701'},'FAILED_SLOT_EXACT_TWO')
    counts={}
    for slot,rows in slots.items():
        need(type(rows)is dict and len(rows)==38,'FAILED_SLOT_EXACT38')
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
    return {'slots':counts,'files':sum(counts.values()),
            'source':'PRESERVED_ORIGINALS_NOT_EXECUTION_CREDIT',
            'archiveAuthorized':False,'retryAuthorized':False,'authorityRestorable':False}


def main():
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
    from planning.betasimrc02.g3merge.reader_contract import rehearse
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
        raise ValueError('G3MERGE_ROOT_WHOLE_RELEASE_ADMISSION_BEFORE_HISTORY_WRITE')
    history=historical_gate(graph)
    admission=resource_admission(args.role)
    admitted=all(admission[k]is True for k in ('diskWholeAdmitted','artifactWholeAdmitted',
                                             'metadataSourceInventoryAdmitted'))
    if args.inspect:
        print(json.dumps({'role':args.role,'planned':planned,'historicalGate':history,'readerRehearsal':reader_proof,'preservedPriorSlot':prior_slot,
                          'admission':admission,'actorsStarted':False,'flightAcceptance':False}))
        return
    need(admitted,'WHOLE_RELEASE_ADMISSION_NO_SLOT')
    require_execution(args.role,args.candidate_sha,args.execute_authorization,
                      args.execute_authorization_sha)
    os.environ['AERIS_H13_EXECUTION_AUTH']=args.execute_authorization
    os.environ['AERIS_H13_EXECUTION_SHA']=args.execute_authorization_sha
    if args.role=='fresh-install':
        from planning.betasimrc02.g3merge.profile import provision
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


if __name__=='__main__':
    main()
