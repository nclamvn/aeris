"""Source-held G3 role dispatcher. No slot override, retry or implicit authority."""
from pathlib import Path
import argparse, hashlib, json, os, runpy, sys

ROOT = Path(__file__).resolve().parents[3]
IDENTITY = {'--candidate', '--candidate-sha', '--role', '--inspect',
            '--execute-authorization', '--execute-authorization-sha'}


def main():
    seen = set()
    for arg in sys.argv[1:]:
        key = arg.split('=')[0]
        if key in IDENTITY:
            if key in seen:
                raise SystemExit('G3_DUPLICATE_IDENTITY')
            seen.add(key)
    p = argparse.ArgumentParser(allow_abbrev=False)
    for name in ('candidate', 'candidate-sha', 'role'):
        p.add_argument('--' + name, required=True)
    p.add_argument('--inspect', action='store_true')
    p.add_argument('--execute-authorization')
    p.add_argument('--execute-authorization-sha')
    a, rest = p.parse_known_args()
    selected = Path(a.candidate).absolute()
    os.environ.update(AERIS_REPOSITORY_ROOT=str(ROOT), AERIS_CANDIDATE_DIR=str(selected),
                      AERIS_CANDIDATE_SHA256=a.candidate_sha,
                      PYTHONDONTWRITEBYTECODE='1')
    sys.path[:0] = [str(selected / 'source'), str(ROOT)]
    from aeris_runtime.candidate import load
    from aeris_runtime.entry import module_origin_receipt
    from aeris_runtime.product_inputs import validate
    from aeris_runtime.integrated_release import need, config
    from aeris_runtime.release_plan_h13 import role, plan, require_execution
    m = load(selected, a.candidate_sha)
    module_origin_receipt(selected)
    graph = validate(m['productInputClosure'])
    entry = Path(__file__).resolve()
    need(graph['pins'].get(str(entry.relative_to(ROOT))) ==
         hashlib.sha256(entry.read_bytes()).hexdigest(), 'G3_HELD_ROOT')
    planned = role(a.role)
    need(a.role in ('link-loss', 'ap-reboot', 'native-restart', 'ap-observation'),
         'G3_ROLE_SCOPE')
    forbidden = IDENTITY | {'--slot', '--campaign-slot', '--run', '--seconds',
                            '--remaining-generations', '--scenario', '--spec'}
    need(not any(arg.split('=')[0] in forbidden for arg in rest), 'G3_NO_ROLE_OVERRIDE')
    held = m.get('label') == 'betasim-rc02-code-mock-hold'
    if held and not a.inspect:
        raise SystemExit('CODE_MOCK_PACKAGE_NOT_RUNTIME_QUALIFIED_NO_ACTORS')
    from planning.betasimrc02.g3live.admission import assess
    admission = assess()
    if a.inspect:
        print(json.dumps({'role': a.role, 'planned': planned,
                          'executionHold': held, 'admission': admission,
                          'actorsStarted': False, 'flightAcceptance': False}))
        return
    need(all(admission[k] for k in ('diskWholeAdmitted', 'artifactWholeAdmitted',
                                   'metadataSourceInventoryAdmitted')),
         'G3_WHOLE_RELEASE_ADMISSION_NO_SLOT')
    require_execution(a.role, a.candidate_sha, a.execute_authorization,
                      a.execute_authorization_sha)
    os.environ['AERIS_H13_EXECUTION_AUTH'] = a.execute_authorization
    os.environ['AERIS_H13_EXECUTION_SHA'] = a.execute_authorization_sha
    driver = entry.with_name('reboot_owner.py' if a.role == 'ap-observation' else 'owner.py')
    need(graph['pins'].get(str(driver.relative_to(ROOT))) ==
         hashlib.sha256(driver.read_bytes()).hexdigest(), 'G3_HELD_DRIVER')
    argv = [str(driver), '--candidate', str(selected), '--candidate-sha', a.candidate_sha,
            '--spec', str(ROOT / config()['profileSpec']), *rest]
    if a.role != 'ap-observation':
        argv += ['--campaign-slot', planned['slot'], '--run', planned['run'],
                 '--seconds', str(planned['seconds']), '--remaining-generations',
                 str(planned['remainingGenerations']), '--scenario', str(ROOT / plan()['sourceScenario'])]
    sys.argv = argv
    runpy.run_path(driver, run_name='__main__')


if __name__ == '__main__':
    main()
