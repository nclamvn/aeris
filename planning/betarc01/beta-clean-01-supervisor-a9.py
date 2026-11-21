"""Bind the retained one-use supervisor to the authorized A9 capsule."""

import hashlib
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
PREVIOUS = Path(__file__).with_name('beta-clean-01-supervisor-a8.py')
PREVIOUS_SHA = '75297425bf05dc6953db685fdd85e6e494acd31d0301305a64b0a1ecbeaaa907'
A9_SHA = '8b466a64e6a32f6eda692240b2c4e9fb9027efda5d15bc7e2e7de5e50421e1b8'


def authorized_source():
    raw = PREVIOUS.read_bytes()
    if hashlib.sha256(raw).hexdigest() != PREVIOUS_SHA:
        raise ValueError('A9_EXACT_SUPERVISOR_PREIMAGE')
    parent = {'__file__': str(PREVIOUS), '__name__': '_pinned_a8_supervisor'}
    exec(compile(raw, str(PREVIOUS), 'exec', dont_inherit=True), parent)
    source = parent['source_for_a8']()

    def edit(old, new):
        nonlocal source
        if source.count(old) != 1:
            raise ValueError('A9_SUPERVISOR_PREIMAGE_DRIFT:' + old[:64])
        source = source.replace(old, new, 1)

    edit("A7 = REPO / 'planning/beta-clean-01/a8'", "A7 = REPO / 'planning/beta-clean-01/a9'")
    edit("SELECTED = hashlib.sha256((A7 / 'polygon-capsule.zip').read_bytes()).hexdigest()",
         f"SELECTED = {A9_SHA!r}")
    edit("REPO / 'planning/betarc01/beta-clean-01-supervisor-a8.py'",
         "REPO / 'planning/betarc01/beta-clean-01-supervisor-a9.py'")
    edit("from aeris_runtime.runtime_zip import retained_a7_campaign\n"
         "        allocated += retained_a7_campaign()['artifactBytes']",
         "from aeris_runtime.launch_namespace import retained_campaigns\n"
         "        allocated += sum(row['artifactBytes'] for row in retained_campaigns())")
    edit('policy.ARTIFACT_CAP == 40 * 2**20 + 52 * 1024',
         'policy.ARTIFACT_CAP == 40 * 2**20 + 84 * 1024\n'
         '             and policy.DIAGNOSTIC_AUTHORIZED is True\n'
         "             and seal['diagnostic'] == {'additionalBytes': 148 * 1024, 'attempts': 1, 'slot': SLOTS[0]}")
    return source.replace('betasim25-repair04-', 'betasim25-repair05-').replace("'A8_", "'A9_")


if __name__ == '__main__':
    exec(compile(authorized_source(), __file__, 'exec', dont_inherit=True), globals())
