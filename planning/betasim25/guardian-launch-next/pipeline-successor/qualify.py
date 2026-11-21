"""Source qualification and cold m4901 observation for the ZIP-backed candidate."""

import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / 'selected-successor')]
from source_boundary import Sources, WriterSeal, installed
from guardian_bounds import reconcile
from entry import (DIRECT, SELECTED_SHA, actual_cold_cut, archive,
                   guardian_admission, select)

WRITER_SEAL_SHA = 'f94b7a6bb8ab4ef64524462a276cdd8ef996042ffb7f63babe7af994d52ded1e'


def qualify(*, mock):
    path = DIRECT / 'successor-runtime.zip'
    with select(path, SELECTED_SHA) as (base, base_manifest, manifest, members, finder, identity):
        sources = Sources(base, base_manifest['sourceSHA256'], manifest['members'], finder)
        seal = WriterSeal((HERE / 'writer-seal.json').read_bytes(), WRITER_SEAL_SHA)
        with installed(sources, seal) as pipeline:
            def checks(cut, guard):
                return {'zipPipelineSourceContract': pipeline.require_closed_contract(),
                        'guardianBounds': reconcile(cut, guard)}

            if mock:
                ledger, handoff = archive.mock_six_lock_handoff(path, SELECTED_SHA, members, base)
                cut, guard = guardian_admission(ledger)
                report = {**checks(cut, guard), 'status': 'REFUSED', 'mockHandoff': handoff,
                          'guardian': cut, 'blockers': guard['blockers'],
                          'androidSITLStarted': False, 'registryPublished': False}
            else:
                report = actual_cold_cut(base, checks)
        return {**report,
                'verifiedArchivePythonModules': len(finder.receipt()),
                'verifiedFrozenPythonModules': len(finder.frozen_origins(base, base_manifest['sourceSHA256'])),
                'candidate': {key: value for key, value in identity.items() if key != 'selectedSourceSHA256'}}


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--mock', action='store_true')
    args = parser.parse_args()
    print(json.dumps(qualify(mock=args.mock), indent=2, sort_keys=True))
    return 2


if __name__ == '__main__':
    raise SystemExit(main())
