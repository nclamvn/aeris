"""Rehearse the selected six-role chain without consuming production slots."""

import importlib.util
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from build import BASE_PATH, BUNDLE, REPO, initialize
from polygon_capsule import FIRST, load, sha, use_selected
from test_actors import node_boundary, raw_boundaries


def main():
    original = importlib.util.spec_from_file_location('a6_chain_fixture', HERE.parent / 'a6/test_chain.py')
    rehearsal = importlib.util.module_from_spec(original)
    original.loader.exec_module(rehearsal)
    rehearsal.HERE, rehearsal.BUNDLE = HERE, BUNDLE
    base = initialize()
    digest = sha(BUNDLE.read_bytes())
    seal, source, _, _ = load(BUNDLE, digest, BASE_PATH, base)

    with use_selected(BUNDLE, source):
        from aeris_runtime.fence_component import SupervisorFence, observe_lock
        from aeris_runtime.handoff_registry import _asset
        from aeris_runtime.integrated_release import canonical
        from aeris_runtime.runtime_zip import dispatch_driver, driver_ingress

        pins = sha(canonical({**base['sourceSHA256'], **seal['resolved']}))
        identity = sha(canonical({'candidate': digest, 'pins': pins}))
        assets, _ = _asset()
        locks = [Path(row['path']) for row in assets['locks']]
        locks.extend((REPO / 'evidence/betarc01/m4901/metadata-budget/metadata-ledger.lock',
                      REPO / 'evidence/betarc01/release-runtime-betasim25-repair02/lock'))
        held = SupervisorFence.acquire(*locks, expected=[observe_lock(p) for p in locks])
        try:
            guards = rehearsal.review_guardians(held, digest)
            drivers = []
            for role in FIRST:
                argv = rehearsal.argv_for(role, digest)
                drivers.append(driver_ingress(role, BUNDLE, digest, argv))
                rehearsal.refuse('CURRENT_SELECTION_REQUIRED', lambda: dispatch_driver(role, BUNDLE, digest, argv))
                argv[argv.index('--candidate') + 1] = str(BASE_PATH)
                rehearsal.refuse('EXACT_CANDIDATE_ARGV_SCOPE', lambda: driver_ingress(role, BUNDLE, digest, argv))
            node = node_boundary(digest, held)
            with TemporaryDirectory(prefix='a7-release-', dir=HERE) as scratch:
                raw = raw_boundaries(digest, base, Path(scratch))
            chain = rehearsal.review_prefix(digest, identity)
        finally:
            held.close()
    print(json.dumps({'candidateSHA256': digest, 'guardians': guards, 'drivers': drivers,
                      'node': node, 'raw': raw, 'mockClosedPrefix': chain,
                      'runtimeAuthorityGranted': False, 'productionSlotOpened': False},
                     indent=2, sort_keys=True))


def writer():
    assert sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode
    import launcher

    sys.path.insert(0, str(HERE.parent / 'a4'))
    from test_handoff import rehearsal

    result = rehearsal('tamper')
    assert result['hostScreen']['candidateSHA256'] == sha(BUNDLE.read_bytes())
    assert result['phase'] == 'CONSUMED' and result['tamperRejected']
    assert result['materializedControlOriginals'] == 4 and not result['productionSlotOpened']
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == '__main__':
    if sys.argv[1:] == ['--writer']:
        writer()
    elif not sys.argv[1:]:
        main()
    else:
        raise SystemExit('usage: test_release.py [--writer]')
