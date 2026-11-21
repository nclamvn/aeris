#!/usr/bin/env python3
"""One additive quiet-ADB transfer derivative after the consumed m1705."""
import argparse
from contextlib import contextmanager
import gzip
import json
import os
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pack_derivative as previous

HERE, ROOT, ARTIFACTS = previous.HERE, previous.ROOT, previous.ARTIFACTS
PARENT_SHA = '90b6df5db1a62b5f1de9f5261dfbc20c0b138fa28dd56fed78b055f1ecbfbe3e'
PARENT = ARTIFACTS/PARENT_SHA
LABEL = 'open-fence13-quiet-push'
SLOT, RUN = 'm1805', 'beta-rc01-forensic-fence13-qpush'
HISTORY = 'aeris_runtime/assets/history-storage.json'
HISTORY_SOURCE = 'aeris_runtime/history_storage.py'
PLAN = 'aeris_runtime/assets/release-plan-h13.json'
ASSETS = (*previous.ASSETS,HISTORY,HISTORY_SOURCE,PLAN)
BASELINE = 'evidence/betarc01/M1705-CLOSED-BASELINE01.json.gz'
REVIEW = 'evidence/betarc01/qa/OPEN-FENCE13-M1705-INDEPENDENT-FAILURE01.json'
BASELINE_SHA = '44afac84eab3892623e7e26af60a7a9c6ca52ccdfe124893122485f23670e88c'
REVIEW_SHA = 'ea9e73a1ae557953bdf69d36e7f5e0e600ea101f6e0f4de42820b8f44ecce2b7'
OUTER = 'evidence/betarc01/ROOT-LAUNCH-M1705.json'
SPENT = ROOT/'evidence/betarc01/m1705'
digest = previous.digest


def extra_inputs():
    return {str((HERE/name).relative_to(ROOT)) for name in ('owner_fence13_qpush.py','pack_qpush.py')} | {BASELINE,REVIEW,OUTER}


def need(condition, reason):
    if not condition:
        raise ValueError('FENCE13_QPUSH_' + reason)


def original(path, cap=2**20):
    need(path.is_file() and not any(p.is_symlink() for p in [path,*path.parents])
         and 0 <= path.stat().st_size <= cap,'ORIGINAL_REGULAR_BOUND')
    raw=path.read_bytes()
    need(len(raw) <= cap,'ORIGINAL_READ_BOUND')
    return raw


def spent_proof():
    from aeris_runtime.once_reader import read_ref, read_receipts

    baseline_path = ROOT/BASELINE
    need(digest(original(baseline_path,2**20))==BASELINE_SHA
         and digest(original(ROOT/REVIEW))==REVIEW_SHA,'EXACT_INDEPENDENT_BASELINE_SHA')
    with gzip.open(baseline_path,'rb') as stream:
        raw=stream.read(2**20+1)
    need(len(raw)<=2**20,'CLOSED_BASELINE_BOUND')
    base=json.loads(raw)
    ports={host+':'+port:True for host in ('127.0.0.1','::1') for port in ('5582','5583','8895','8896')}
    need(base['format']=='aeris-closed-slot-baseline' and base['slot']=='m1705'
         and base['status']=='FAILED_PRE_PROBE_EXACT_OWNED_DISPOSAL'
         and base['independentReviewSHA256']==REVIEW_SHA
         and len(base['files'])==43 and len(base['ownedPIDsAbsent'])==5 and base['portsClosed']==ports,
         'INDEPENDENT_CLOSED_BASELINE')
    seen=set()
    outer_members={ROOT/'evidence/betarc01'/('ROOT-LAUNCH-M1705'+suffix)
                   for suffix in ('.json','.stdout.txt','.stderr.txt')}
    for name,size,mode,sha256 in base['files']:
        path=ROOT/name
        need((path.is_relative_to(SPENT) or path in outer_members)
             and '..' not in Path(name).parts and path not in seen,
             'EXACT_HISTORY_MEMBER_SCOPE')
        body=original(path,4*2**20)
        need(len(body)==size and path.stat().st_mode&0o777==mode and digest(body)==sha256,
             'EXACT_HISTORY_MEMBER_BYTES')
        seen.add(path)
    need(seen=={path for path in SPENT.rglob('*') if path.is_file()} | outer_members,
         'EXACT_HISTORY_FILE_SET')
    outer=json.loads(original(ROOT/OUTER))
    terminal=json.loads(original(SPENT/'reports/owner-terminal.json'))
    need(outer['slot']=='m1705' and type(outer['returncode']) is int and outer['returncode']==1
         and outer['captureComplete'] is True and outer['outputEOFProven'] is True
         and outer['outerReason'] is None and outer['automaticRetry'] is False
         and terminal['candidateSHA256']==PARENT_SHA
         and terminal['primaryFailure']=='ANDROID_COMMAND_STDERR_PREFIX_RETAINED_FAILURE'
         and terminal['APStarted'] is False and terminal['automaticRetry'] is False
         and not (SPENT/'reports/open-fence13-observation.json').exists(),'SPENT_FAILURE_NOT_AUTHORITY')
    api=SPENT/'sessions/beta-rc01-forensic-metadata10/android-api'
    rows=read_receipts(api,'command')
    need(len(rows)==26,'EXACT_FAILED_TRANSFER_COMMAND_PREFIX')
    pushed, removed, directory = rows[-3:]
    push_argv=json.loads(read_ref(api,pushed['argvRef']))
    match=re.fullmatch(r'/data/local/tmp/aeris-fence13-[a-f0-9]{32}/fence13[.]jar',push_argv[-1])
    need(match is not None and push_argv[1:]==['-s','emulator-5582','push',str(HERE/'fence13.jar'),match[0]]
         and pushed['sequence']==24 and pushed['captureComplete'] is True and pushed['exit']==0
         and pushed['failure']=='RuntimeError:ANDROID_COMMAND_STDERR_PREFIX_RETAINED_FAILURE'
         and read_ref(api,pushed['stdoutRef'])==b'','EXACT_ORIGINAL_PUSH_DISPOSITION')
    summary=read_ref(api,pushed['stderrRef'])
    need(re.fullmatch(re.escape(str(HERE/'fence13.jar').encode())
         + rb': 1 file pushed, 0 skipped[.] [0-9.]+ [A-Za-z]+/s \(5652 bytes in [0-9.]+s\)\n',summary)
         is not None,'ORIGINAL_STANDARD_ADB_STDERR')
    guest=match[0].removesuffix('/fence13.jar')
    for item,remote in ((removed,f'rm -f {guest}/fence13.jar {guest}/probe.sh'),
                        (directory,f'rmdir {guest}')):
        argv=json.loads(read_ref(api,item['argvRef']))
        need(argv[1:]==['-s','emulator-5582','shell',remote] and item['captureComplete'] is True
             and item['exit']==0 and item['failure'] is None and read_ref(api,item['stderrRef'])==b'',
             'ORIGINAL_GUEST_SCRATCH_DISPOSAL')
    return BASELINE_SHA


@contextmanager
def stage(parent, first, inputs, contract):
    graph=parent['productInputClosure']
    updated=inputs.discover(graph['entrypoints'], set(graph['readInputs']) | extra_inputs())
    need(updated['moduleInputs']==graph['moduleInputs']
         and all(updated['pins'].get(key)==value for key,value in graph['pins'].items()),
         'PARENT_PIN_DRIFT')
    with previous.staging(first,inputs,contract) as (source,_):
        def write(name, value):
            path=source/name
            path.chmod(0o600)
            path.write_bytes(value)
        need(all(digest((source/key).read_bytes())==value
                 for key,value in parent['sourceSHA256'].items()),'REBUILT_PARENT_SOURCE_DRIFT')
        plan=json.loads((source/PLAN).read_bytes())
        old=plan['roles']['forensic']
        need(old['slot']=='m1705' and old['seconds']==180 and old['newGenerations']==0,
             'EXACT_PRIOR_ROLE')
        old.update(slot=SLOT,run=RUN)
        write(PLAN,contract.encoded(plan))
        history=json.loads((source/HISTORY).read_bytes())
        need(len(history['roots'])==35 and 'm1705' not in history['roots'],'FINITE_HISTORY_PREIMAGE')
        history['roots']['m1705']={'baseline':BASELINE,'sha256':spent_proof()}
        write(HISTORY,contract.encoded(history))
        code=(source/HISTORY_SOURCE).read_bytes()
        before=b"len(value['roots'])!=35"
        need(code.count(before)==1,'FINITE_HISTORY_COUNT_PREIMAGE')
        write(HISTORY_SOURCE,code.replace(before,b"len(value['roots'])!=36"))
        write(ASSETS[0],contract.encoded(updated))
        pins=json.loads((source/ASSETS[1]).read_bytes())
        pins['productInputClosure']=updated
        pins['sourceSHA256']=contract.source_pins(source/'aeris_runtime')
        need(contract.sites(source/'aeris_runtime',include_source_sha=False)==pins['sites'],
             'ORIGINAL_WRITER_SITES')
        write(ASSETS[1],contract.encoded(pins))
        yield source,updated


def main():
    parser=argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument('mode',choices=('describe','preview','freeze'))
    parser.add_argument('--qa-gate',type=Path)
    args=parser.parse_args()
    if (args.mode=='describe')!=(args.qa_gate is None):
        parser.error('preview and freeze require independent QA gate')
    os.environ.update(AERIS_REPOSITORY_ROOT=str(ROOT),AERIS_CANDIDATE_DIR=str(PARENT),
                      AERIS_CANDIDATE_SHA256=PARENT_SHA,PYTHONDONTWRITEBYTECODE='1')
    sys.path[:0]=[str(PARENT/'source'),str(ROOT)]
    from aeris_runtime import candidate, product_inputs, pipeline_contract

    parent=candidate.load(PARENT,PARENT_SHA)
    first=candidate.load(previous.PARENT,previous.PARENT_SHA)
    pipeline_contract.require_closed_contract()
    receipt=PARENT/'native-build-receipt.json'
    with stage(parent,first,product_inputs,pipeline_contract) as (source,graph):
        if args.mode=='describe':
            output={'scope':'SOURCE_DESCRIPTION_NOT_INDEPENDENT_GATE_NOT_AUTHORIZATION',
                    'parentSHA256':PARENT_SHA,'sourceSHA256':{key:digest((source/key).read_bytes())
                    for key in parent['sourceSHA256']},'nativeBuildReceiptSHA256':digest(receipt.read_bytes()),
                    'productSourceSHA256':graph['pins']}
        else:
            old_root,old_contract=candidate.PACKAGE_ROOT,product_inputs.CONTRACT
            candidate.PACKAGE_ROOT,product_inputs.CONTRACT=source/'aeris_runtime',source/ASSETS[0]
            try:
                output=candidate.freeze(ARTIFACTS,receipt,args.qa_gate,label=LABEL,
                                        preview_only=args.mode=='preview')
            finally:
                candidate.PACKAGE_ROOT,product_inputs.CONTRACT=old_root,old_contract
    print(json.dumps(output,sort_keys=True))


if __name__=='__main__':
    main()
