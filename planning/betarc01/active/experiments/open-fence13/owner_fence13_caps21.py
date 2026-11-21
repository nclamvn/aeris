#!/usr/bin/env python3
"""Single-slot source-attested 21/101 MiB owner. Quiet push and G109 anchor unchanged."""
from pathlib import Path
import argparse
import importlib.util
import json
import os
import re
import secrets
import signal
import sys
import time
import traceback

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pack_caps21 import ARTIFACTS, HERE, LABEL, PARENT, PARENT_SHA, ROOT, ASSETS, SLOT, RUN, ADDED, extra_inputs
from pack_qpush import spent_proof
from pack_derivative import PARENT as G109_PARENT, PARENT_SHA as G109_PARENT_SHA
from owner_fence13 import cold_prerequisite, captures
from verify_capture import verify as verify_witness

EVIDENCE = ROOT/'evidence/betarc01'
SPEC = ROOT/'evidence/nativejournal17/emulator-spec.json'
G109 = EVIDENCE/'g109'
G109_RUN = 'beta-rc01-native-metadata10'
G109_BOOT = 'a530b6fb-2e1e-4b8a-ae52-82d45d901c55'
G107_BOOT = 'd2844fc1-04bf-426b-a321-b504c3c100a3'
M1705_BOOT = '141f0ad7-5a5e-4a31-991e-57ff0cd7d27c'
RAW_SHA = 'b8b3ee3f8cf01f02f9f170a20482983d49222b498e370fece576a5ce110e83b8'
HEAD = '1b6ea44999389fe9365b9e61ad5396309f84fb5d0ce74aa388ab4b1b1f6fa723'
OPEN = '08774b1ad5e0452abbf1f6ebf17c11b2'
HELPER_SHA = '81344f735ac9e0b8f286d026aad9d98eb6b033461c1791f6e259ad8c2377a00c'
UID = 10141
GUARD_DEVICE_INODE = ('65055','140382')
GUARD = '/data/user/0/vn.rtr.aeris.betasim09/files/product-input-lifecycle17/guard.lock'


def need(condition, reason):
    if not condition:
        raise ValueError('FENCE13_' + reason)


def data(path):
    return json.loads(path.read_bytes())


def main():
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument('--candidate-sha', required=True)
    parser.add_argument('--inspect', action='store_true')
    parser.add_argument('--execute-authorization')
    parser.add_argument('--execute-authorization-sha')
    args = parser.parse_args()
    d = args.candidate_sha
    need(re.fullmatch('[a-f0-9]{64}', d) is not None and d not in (PARENT_SHA,G109_PARENT_SHA), 'SEPARATE_DERIVATIVE_REQUIRED')
    candidate = ARTIFACTS/d
    os.environ.update(AERIS_REPOSITORY_ROOT=str(ROOT), AERIS_CANDIDATE_DIR=str(candidate),
                      AERIS_CANDIDATE_SHA256=d, PYTHONDONTWRITEBYTECODE='1')
    sys.path[:0] = [str(candidate/'source'), str(ROOT)]
    from aeris_runtime.candidate import load
    from aeris_runtime.entry import module_origin_receipt
    from aeris_runtime.installclosure_h4 import safe_code_path, package_state
    from aeris_runtime.once_reader import read_ref
    from aeris_runtime.pipeline_contract import require_closed_contract
    from aeris_runtime.preview10 import preview
    from aeris_runtime.product_runtime import WorkbenchRuntime
    from aeris_runtime.release_plan_h13 import role, require_execution
    from aeris_runtime.status15_reader import command
    from planning.betarc01.continuation_h13.anchor import rich
    from planning.betarc01.diagnostics.package_device01 import ReadOnlyPackageDevice, PACKAGE, COLD, STAT

    manifest = load(candidate, d)
    parent = load(PARENT, PARENT_SHA)
    expected_extra = extra_inputs() - set(parent['productSourceSHA256'])
    graph = manifest['productInputClosure']
    need(manifest['label'] == LABEL and manifest['native'] == parent['native']
         and manifest['externalFrozenSHA256'] == parent['externalFrozenSHA256']
         and set(manifest['sourceSHA256']) == set(parent['sourceSHA256']) | ADDED
         and all(manifest['sourceSHA256'][key] == value for key, value in parent['sourceSHA256'].items()
                 if key not in ASSETS) and set(graph['pins'])-set(parent['productSourceSHA256']) == expected_extra
         and all(graph['pins'].get(name) == value for name, value in parent['productSourceSHA256'].items()),
         'EXACT_ADDITIVE_DERIVATIVE')
    need(graph['pins'][str((HERE/'fence13.jar').relative_to(ROOT))] == HELPER_SHA,
         'EXACT_COMPILED_HELPER')
    module_origin_receipt(candidate)
    require_closed_contract()
    from aeris_runtime import candidate as artifact_policy, metadata_budget
    need((artifact_policy.CAP,metadata_budget.CAP)==(21*2**20,101*2**20),'EXACT_APPROVED_SCOPED_CAPS')
    planned = role('forensic')
    need(planned['slot'] == SLOT and planned['run'] == RUN and planned['seconds'] == 180 and planned['newGenerations'] == 0,
         'FIXED_UNUSED_FORENSIC_SLOT')
    scope = EVIDENCE/planned['slot']
    need(not scope.exists(), 'NO_SLOT_REUSE')
    spent_proof()
    base, old_table = cold_prerequisite(load(G109_PARENT,G109_PARENT_SHA))
    forecast = preview(candidate, d, scope, ROOT/'planning/betarc01', SPEC, seconds=180)
    need(all(forecast[key] for key in ('metadataAdmitted','artifactAdmitted','diskAdmitted')),
         'ORIGINAL_ADMISSION')
    if args.inspect:
        need(args.execute_authorization is None and args.execute_authorization_sha is None, 'INSPECT_NO_AUTH')
        print(json.dumps({'status':'FENCE13_READONLY_INSPECT_NO_ACTORS', 'forecast':forecast,
                          'candidateSHA256': d, 'G109KernelBootUUID': G109_BOOT}))
        return
    require_execution('forensic', d, args.execute_authorization, args.execute_authorization_sha)

    challenge = secrets.token_hex(16)
    nonces = {name: secrets.token_hex(16) for name in ('holder','contender','after')}
    guest = '/data/local/tmp/aeris-fence13-'+challenge
    remote = [guest+'/'+name for name in ('fence13.jar','probe.sh')]
    produced = [guest+'/'+name+'.'+channel for name in nonces for channel in ('out','err')]
    guard_stat = ['shell','stat','-c','%d %i %u %a %s %h %F',GUARD]
    jar_sha = ['shell','sha256sum',remote[0]]
    sh_sha = ['shell','sha256sum',remote[1]]
    app_uid = ['shell','run-as',PACKAGE,'id','-u']
    app_jar_sha = ['shell','run-as',PACKAGE,'sha256sum',remote[0]]
    fixed = [
        (['shell','pm','path',PACKAGE],4096),
        (['shell','sha256sum',safe_code_path(base)],4096),
        (guard_stat,256), (jar_sha,256), (sh_sha,256),
        (app_uid,256), (app_jar_sha,256),
        (['shell','mkdir','-m','0755',guest],256),
        (['push','-q',str(HERE/'fence13.jar'),remote[0]],4096),
        (['push','-q',str(HERE/'guest-fence13.sh'),remote[1]],4096),
        (['shell','chmod','0444',*remote],256),
        (['shell','rm','-f',*remote],256),
        (['shell','rm','-f',*produced[:3]],256),
        (['shell','rm','-f',*produced[3:]],256),
        (['shell','rmdir',guest],256),
    ]

    class Device(ReadOnlyPackageDevice):
        def _command_bound(self, argv):
            need(self.serial == 'emulator-5582' and self.observer.tag == 'AERIS_PRODUCT_STATUS',
                 'ONLY_OWNED_EMULATOR')
            for expected, maximum in fixed:
                if argv == expected:
                    return maximum
            return super()._command_bound(argv)

    owner = WorkbenchRuntime(candidate,d,evidence=scope,planning=ROOT/'planning/betarc01',spec=SPEC,seconds=180)
    scope.mkdir(exist_ok=False)
    device = None
    stop_requested = False
    staged = False
    dispatched = False
    captured = False
    probe_ref = None

    def stop(_signal, _frame):
        nonlocal stop_requested
        stop_requested = True

    def check():
        need(not stop_requested,'STOPPED')
        owner.check()

    def read(argv, seconds=10):
        device.command(argv,deadline_ns=time.monotonic_ns()+seconds*1_000_000_000,
                       maximum_bytes=device._command_bound(argv))
        ref = device.last_command_ref
        return ref,command(device.root,ref)[3]

    def tidy():
        nonlocal staged
        if not staged:
            return
        need(not dispatched or captured, 'RETAIN_UNPROVEN_GUEST_CAPTURE')
        if dispatched:
            for group in (produced[:3],produced[3:]):
                read(['shell','rm','-f',*group])
        read(['shell','rm','-f',*remote])
        read(['shell','rmdir',guest])
        staged=False

    signal.signal(signal.SIGTERM,stop)
    signal.signal(signal.SIGINT,stop)
    try:
        owner.bootstrap()
        case=owner.create_case(planned['run'],seconds=180)
        owner.start_writer()
        device=Device(case['device'].adb,'emulator-5582',case['device'].root,budget=owner.budget,
                      observer_tag='AERIS_PRODUCT_STATUS')
        device.live_check=check
        ready=device.wait_owned_ready(deadline_ns=time.monotonic_ns()+60_000_000_000)
        ready_at=json.loads(read_ref(device.root,ready))['finishedHostNs']
        device.prepare_content_reader(deadline_ns=time.monotonic_ns()+30_000_000_000)
        prep=json.loads(read_ref(device.root,device.content_reader_preparation))
        samples=[]
        boot=prep['kernelBootUUID']
        need(boot not in (G107_BOOT,G109_BOOT,M1705_BOOT) and prep['actualUID0'] is True,
             'NEW_ACTUAL_EMULATOR_BOOT')
        for offset in (0,30):
            target=ready_at+offset*1_000_000_000
            while time.monotonic_ns()<target:
                check()
                time.sleep(.05)
            refs={}
            refs['boot'], raw=read(['shell','cat','/proc/sys/kernel/random/boot_id'])
            need(raw.decode().strip()==boot,'SAME_ACTUAL_KERNEL_BOOT')
            refs['user'], raw=read(['shell','am','get-current-user'])
            need(raw==b'0\n','USER0')
            refs['cold'], raw=read(['shell','sh','-c',COLD])
            need(raw==b'ABSENT\n','APP_COLD')
            refs['path'], raw=read(['shell','pm','path',PACKAGE])
            need(raw.decode().strip()=='package:'+safe_code_path(base),'SELECTED_APK_PATH')
            refs['sha'], raw=read(['shell','sha256sum',safe_code_path(base)])
            need(raw.decode().split()==[manifest['native']['APK_SHA256'],safe_code_path(base)],'SELECTED_APK_SHA')
            refs['dump'], raw=read(['shell','dumpsys','package',PACKAGE])
            need(package_state(raw,broken=False)==base,'SELECTED_APK_UID')
            samples.append(dict(offsetSeconds=offset,targetHostNs=target,
                                finishedHostNs=time.monotonic_ns(),commandRefs=refs,authorityRestorable=False))
        guard_before, raw=read(guard_stat)
        match=re.fullmatch(rb'(0|[1-9][0-9]*) ([1-9][0-9]*) 10141 600 0 1 regular (?:empty )?file\n',raw)
        need(match is not None,'EXACT_EXISTING_GUARD_INODE')
        dev, ino = (value.decode() for value in match.groups())
        need((dev,ino)==GUARD_DEVICE_INODE,'PERSISTED_GUARD_DEVICE_INODE')
        _, cold=read(['shell','sh','-c',COLD])
        need(cold==b'ABSENT\n','NO_ACTIVITY_BEFORE_FENCE')
        read(['shell','mkdir','-m','0755',guest])
        staged=True
        read(['push','-q',str(HERE/'fence13.jar'),remote[0]])
        read(['push','-q',str(HERE/'guest-fence13.sh'),remote[1]])
        read(['shell','chmod','0444',*remote])
        for local, argv, path in zip(('fence13.jar','guest-fence13.sh'),(jar_sha,sh_sha),remote):
            _, raw=read(argv)
            need(raw.decode().split()==[graph['pins'][str((HERE/local).relative_to(ROOT))],path],
                 'EXACT_GUEST_HELPER_BYTES')
        _, raw=read(app_uid)
        need(raw==f'{UID}\n'.encode(),'EXACT_RUN_AS_UID')
        _, raw=read(app_jar_sha)
        need(raw.decode().split()==[HELPER_SHA,remote[0]],'EXACT_APP_UID_HELPER_READ_ACCESS')
        probe=['shell','sh',remote[1],boot,dev,ino,*nonces.values(),challenge]
        fixed.append((probe,16384))
        dispatched=True
        probe_ref, raw=read(probe)
        captured=True
        witness=captures(raw,dict(uid=UID,bootUUID=boot,dev=int(dev),ino=int(ino)),nonces)
        result=verify_witness(witness)
        guard_after, after=read(guard_stat)
        need(after==command(device.root,guard_before)[3],'GUARD_INODE_PRESERVED')
        tidy()
        uid_ref,uid=read(['shell','id','-u'])
        stat_ref,private=read(['shell','sh','-c',STAT])
        cold_ref,cold=read(['shell','sh','-c',COLD])
        need(uid==b'0\n' and private.startswith(b'directory 10141 10141 ') and cold==b'ABSENT\n',
             'ROOT_UID_PRIVATE_COLD')
        device.diagnostic_root_cold_private=True
        backup=device.export_root_private(deadline_ns=time.monotonic_ns()+60_000_000_000)
        after_ref,cold=read(['shell','sh','-c',COLD])
        need(cold==b'ABSENT\n' and backup['sha256']==RAW_SHA
             and rich(backup['path'],RAW_SHA)[0]==old_table,'ORIGINAL_G109_TAR_UNCHANGED')
        proof={'format':'aeris-h10-forensic-raw-observation','version':1,
               'status':'COMPLETE_ORIGINAL_CAPTURE_AWAITING_GENUINE_SDK_CLOSE_AND_INDEPENDENT_SEMANTICS',
               'disposition':'FORENSIC_NOT_QUALIFICATION_NOT_G1','candidateSHA256':d,
               'RootIntentSHA256':args.execute_authorization_sha,'priorKernelBootUUID':G109_BOOT,
               'baseAPK':base,'samples':samples,'rootPrivateBackup':backup,
               'preparationRef':device.content_reader_preparation,'finalUIDRef':uid_ref,
               'finalStatRef':stat_ref,'finalColdRef':cold_ref,'afterBackupColdRef':after_ref,
               **dict.fromkeys(('APKInstalled','ActivityStarted','APStarted','authorityRestorable',
                               'flightAcceptance','SDKQualificationClaimed','registrySemanticsChecked'),False)}
        owner.write('forensic-capture-h10.json',proof)
        owner.write('open-fence13-observation.json',{'format':'aeris-open-fence13-device-observation',
            'version':1,'candidateSHA256':d,'parentSHA256':PARENT_SHA,'priorRegistryHead':HEAD,
            'unchangedOriginalPrivateTARSHA256':RAW_SHA,'guardBeforeRef':guard_before,
            'guardAfterRef':guard_after,'probeCommandRef':probe_ref,'witness':witness,
            'result':result,'guestScratchRemoved':True,'authorityRestorable':False})
        device.close_observer()
        case['maintenanceRC01']={'forensicOnlyH10':proof}
        owner.close_forensic_only()
        owner.close_guardian(failed=False)
        driver = HERE.parents[1]/'forensic.py'
        spec = importlib.util.spec_from_file_location('held_forensic_terminal',driver)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        owner.write('owner-terminal.json',module.terminal_summary(owner),closing=True)
        print(json.dumps({'status':'FENCE13_CLOSED_AWAITING_INDEPENDENT_RAW_REVIEW',
                          'archiveAuthorized':False,'flightAcceptance':False}))
    except BaseException as primary:
        if device is not None:
            try:
                tidy()
            except BaseException as secondary:
                primary.add_note('FENCE13_GUEST_CLEANUP:'+str(secondary))
            try:
                device.close_observer()
            except BaseException as secondary:
                primary.add_note('FENCE13_DEVICE_CLOSURE:'+str(secondary))
        if owner.budget is not None:
            try:
                owner.persist_owner_error(traceback.format_exc())
                owner.fail_case(primary)
            except BaseException as secondary:
                primary.add_note('FENCE13_OWNED_DISPOSAL:'+str(secondary))
        if not owner.closed:
            try:
                owner.close_guardian(failed=True)
            except BaseException as secondary:
                primary.add_note('FENCE13_GUARDIAN_CLOSURE:'+str(secondary))
        raise


if __name__=='__main__':
    main()
