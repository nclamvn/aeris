"""Cold-read the completed A9 roles and verify the next exact role."""

import argparse
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from build import BASE_PATH, BUNDLE, initialize
from polygon_capsule import FIRST, canonical, load, sha, use_selected

EXPECTED = '8b466a64e6a32f6eda692240b2c4e9fb9027efda5d15bc7e2e7de5e50421e1b8'


def verify(count):
    base = initialize()
    seal, selected, _, _ = load(BUNDLE, EXPECTED, BASE_PATH, base)
    source_pins = sha(canonical({**base['sourceSHA256'], **seal['resolved']}))
    source = sha(canonical({'candidate': EXPECTED, 'pins': source_pins}))
    with use_selected(BUNDLE, selected):
        from aeris_runtime.integrated_release import config, metadata_root
        from aeris_runtime.metadata_campaign import Escrow
        from aeris_runtime.runtime_zip import verified_next

        escrow = Escrow(metadata_root(), EXPECTED, config())
        state, head, versions = escrow.read()
        assert state['active'] is None and state['sourceIdentity'] == source
        assert escrow.verify_closed_versions(state) == state['completed'] == count
        for item in state['history']:
            local = json.loads((escrow.root.parent / item['slot'] /
                                'metadata-budget/metadata-ledger.json').read_bytes())
            assert local['rootPID'] > 1
            try:
                os.kill(local['rootPID'], 0)
            except ProcessLookupError:
                continue
            raise ValueError('A9_COLD_PREDECESSOR_PROCESS_PRESENT')
        proof = verified_next(escrow, FIRST[count], EXPECTED, source) if count < len(FIRST) else None
        print(json.dumps({'candidateSHA256': EXPECTED, 'completed': count, 'history': state['history'],
                          'stateVersions': versions, 'escrowSHA256': head, 'nextRoleProof': proof,
                          'flightAcceptance': False}, indent=2, sort_keys=True))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('completed', type=int, choices=range(1, len(FIRST) + 1))
    verify(parser.parse_args().completed)
