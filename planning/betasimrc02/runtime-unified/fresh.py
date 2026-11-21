"""One admitted fresh Android bootstrap. No AP, Activity or flight acceptance."""
from pathlib import Path
import argparse, hashlib, json, os, secrets, signal, sys, traceback
P = Path(__file__).resolve()
R = P.parents[3]

def main():
    ap = argparse.ArgumentParser(allow_abbrev=False)
    for n in ('candidate', 'candidate-sha', 'spec'):
        ap.add_argument('--' + n, required=True)
    ap.add_argument('--inspect', action='store_true')
    ap.add_argument('--execute-authorization')
    ap.add_argument('--execute-authorization-sha')
    a = ap.parse_args()
    c = Path(a.candidate).resolve()
    os.environ.update(AERIS_REPOSITORY_ROOT=str(R), AERIS_CANDIDATE_DIR=str(c), AERIS_CANDIDATE_SHA256=a.candidate_sha, PYTHONDONTWRITEBYTECODE='1')
    sys.path[:0] = [str(c / 'source'), str(R)]
    from aeris_runtime.candidate import load, sha
    from aeris_runtime.entry import module_origin_receipt
    from aeris_runtime.product_runtime import WorkbenchRuntime
    from aeris_runtime.preview10 import preview
    from aeris_runtime.release_plan_h13 import role, require_execution
    from .bootstrap.guarded_transport import run_owned, verify_selected_receiver

    def need(ok, reason):
        if not ok:
            raise ValueError('FRESH_ROOT_' + reason)
    m = load(c, a.candidate_sha)
    module_origin_receipt(c)
    g = m['productInputClosure']
    need(g['pins'].get(str(P.relative_to(R))) == sha(P), 'HELD_ENTRY')
    verify_selected_receiver(type('OwnerView', (), {'repo': R, 'manifest': m})())
    planned = role('fresh-install')
    scope = R / 'evidence/betarc01' / planned['slot']
    spec = Path(a.spec).resolve()
    need(g['pins'].get(str(spec.relative_to(R))) == sha(spec), 'HELD_SPEC')
    from types import SimpleNamespace
    from .reader_contract import rehearse
    spec_raw = spec.read_bytes()
    rehearse(SimpleNamespace(repo=R, manifest=m, spec_path=spec, specSHA256=hashlib.sha256(spec_raw).hexdigest(), spec=json.loads(spec_raw)))
    v = preview(c, a.candidate_sha, scope, R / 'planning/betarc01', spec, seconds=180)
    need(all((v[k] for k in ('metadataAdmitted', 'artifactAdmitted', 'diskAdmitted'))), 'ADMISSION_REFUSED_NO_SLOT_CREATED')
    if a.inspect:
        print(json.dumps({'status': 'FRESH_PREVIEW_NO_ACTORS', 'forecast': v}))
        return
    require_execution('fresh-install', a.candidate_sha, a.execute_authorization, a.execute_authorization_sha)
    owner = WorkbenchRuntime(c, a.candidate_sha, evidence=scope, planning=R / 'planning/betarc01', spec=spec, seconds=180)
    scope.mkdir(exist_ok=False)
    stopped = False

    def stop(sig, frame):
        nonlocal stopped
        stopped = True
    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    original_check = owner.check

    def check():
        need(not stopped, 'TERMINATED')
        original_check()
    owner.check = check
    try:
        owner.bootstrap()
        case = owner.create_case(planned['run'], seconds=180)
        owner.start_writer()
        proof = run_owned(owner, secrets.token_hex(16), open_activity=False)
        case['maintenanceRC01'] = proof
        owner.write('fresh-result.json', proof)
        owner.close_maintenance()
        owner.close_guardian(failed=False)
        value = {'format': 'aeris-fresh-bootstrap-terminal', 'status': 'FRESH_GENESIS_COLD_CLOSED_NOT_G1_NOT_FLIGHT', 'candidateSHA256': a.candidate_sha, 'normalExitZero': True, 'activityStarted': False, 'APStarted': False, 'flightAcceptance': False, 'authorityRestorable': False}
        owner.write('owner-terminal.json', value, closing=True)
        print(json.dumps(value))
    except BaseException as primary:
        if owner.budget is not None:
            try:
                owner.persist_owner_error(traceback.format_exc())
                owner.fail_case(primary)
            except BaseException as secondary:
                primary.add_note('FRESH_DISPOSAL:' + str(secondary))
        try:
            if not owner.closed:
                owner.close_guardian(failed=True)
        except BaseException as secondary:
            primary.add_note('FRESH_GUARDIAN_CLOSE:' + str(secondary))
        raise
if __name__ == '__main__':
    main()
