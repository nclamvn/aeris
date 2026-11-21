"""Mock or inspect the m5001 census while holding the predecessor fence."""

import argparse
from contextlib import nullcontext
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from inventory_c0 import C0_SHA, c0, prior, selected
from guardian_windows import serial_cut


def inspect(mock):
    with selected() as (base, _, value, _, _, _, pipeline):
        from aeris_runtime.fence_component import SupervisorFence, observe_lock
        from aeris_runtime.handoff_registry import _asset, _originals

        source = pipeline.require_closed_contract()
        archive = prior.archive
        with TemporaryDirectory(prefix='codex-tmp-m5001-locks-', dir=HERE) if mock else nullcontext() as fixture:
            if mock:
                paths = [Path(fixture) / str(index) for index in range(6)]
                for path in paths:
                    path.touch(mode=0o600)
                expected = [observe_lock(path) for path in paths]
            else:
                paths = archive.prior.original_paths()
                expected = archive.prior.check_original_lock_identities(paths, observe_lock)
            with prior.six_lock_epoch(paths, expected, SupervisorFence) as fence:
                if not mock:
                    _originals(_asset()[0])
                pid_observer = (lambda _: 'ABSENT') if mock else prior.observe_pid
                ledger, escrow, pids = archive.prior.retained_owner(base, pid_observer)
                c0.need(escrow == value['predecessorEscrowSHA256'], 'C0_ESCROW_IDENTITY')
                names = c0.observe_namespaces(prior.ROOT, value)
                _, startup = prior.guardian_admission(ledger)
                funds = prior.allocation(ledger, startup)
                modeled = serial_cut(funds)
                result = subprocess.run([sys.executable, '-I', '-S', '-B', str(HERE / 'inventory_c0.py'), C0_SHA],
                                        **fence.spawn_kwargs(), capture_output=True, timeout=40)
                fence.check_ingress()
                c0.need(archive.prior.retained_owner(base, pid_observer) == (ledger, escrow, pids)
                        and c0.observe_namespaces(prior.ROOT, value) == names,
                        'C0_CENSUS_ORIGINAL_OR_NAMESPACE_DRIFT')
                c0.need(result.returncode == 0, 'C0_CHILD_CENSUS: ' + result.stderr.decode()[-3200:])
                child = json.loads(result.stdout)
                c0.need(child['c0SHA256'] == C0_SHA and child['slot'] == value['firstSlot']
                        and child['inheritedKernelLocks'] == len(expected)
                        and child['writerSealSHA256'] == source['sourcePinsSHA256'],
                        'C0_CHILD_CENSUS_IDENTITY')
        return {'status': 'REFUSED', 'mockLocks': mock, 'inventory': child,
                'guardianSourceDeficitBytes': funds['sourceDeficitBytes'],
                'guardianSerialDeficitBytes': funds['serialWindowDeficitBytes'],
                'guardianSerialAlternatives': modeled, 'm4901EscrowSHA256': escrow,
                'm4901ProducerPIDs': sorted(pids), 'registryPublished': False, 'SITLStarted': False}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument('--mock', action='store_true')
    print(json.dumps(inspect(parser.parse_args().mock), indent=2, sort_keys=True))
    raise SystemExit(2)
