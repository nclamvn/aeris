"""Run the pinned supervisor with A8's budget, namespace and driver checks."""

import hashlib
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
AREA = REPO / 'planning/beta-clean-01/a8'
ORIGINAL_SOURCE = Path(__file__).with_name('beta-clean-01-supervisor.py')
ORIGINAL_SHA = '8ca2e05c51fed84141650c8f831b2305b01fa698de24ff933001984978fe58d9'


def source_for_a8():
    original = ORIGINAL_SOURCE.read_bytes()
    if hashlib.sha256(original).hexdigest() != ORIGINAL_SHA:
        raise ValueError('A8_PINNED_ORIGINAL_SUPERVISOR')
    source = original.decode()

    def edit(old, new):
        nonlocal source
        if source.count(old) != 1:
            raise ValueError('A8_SUPERVISOR_SOURCE_DRIFT:' + old[:64])
        source = source.replace(old, new, 1)

    edit("A7 = REPO / 'planning/beta-clean-01/a7'", "A7 = REPO / 'planning/beta-clean-01/a8'")
    edit("SELECTED = '14864504580ee7b1dc156f882b946dac00ee374e3d16895c3b53414baf20b85e'",
         "SELECTED = hashlib.sha256((A7 / 'polygon-capsule.zip').read_bytes()).hexdigest()")
    edit("REPO / 'planning/betarc01/beta-clean-01-supervisor.py'",
         "REPO / 'planning/betarc01/beta-clean-01-supervisor-a8.py'")
    edit("            anchor(SimpleNamespace(repo=REPO, manifest=manifest, digest=SELECTED), *storage)\n", '')
    edit('        from aeris_runtime.runtime_zip import current_predecessor, driver_ingress',
         '        from aeris_runtime.runtime_zip import current_predecessor, driver_ingress, inspect_driver')
    edit("""            row = driver_ingress(name, launcher.BUNDLE, SELECTED, driver_args(name, rows[name], spec, inputs))
            drivers[name] = row['programSHA256']""",
         """            argv = driver_args(name, rows[name], spec, inputs)
            if role == FIRST[0] or name == role:
                from contextlib import redirect_stdout
                from io import StringIO
                with redirect_stdout(StringIO()) as captured:
                    row = inspect_driver(name, launcher.BUNDLE, SELECTED, argv)
                checked = json.loads(captured.getvalue())
                need(checked['status'] == 'DRIVER_ARTIFACT_PATHS_VERIFIED'
                     and checked['candidateSHA256'] == SELECTED and checked['slot'] == rows[name]['slot']
                     and checked['candidateZIP'] == str(launcher.BUNDLE)
                     and checked['artifactCandidateDirectory'] == str(launcher.BASE_PATH)
                     and not checked['actorsStarted'] and not checked['slotCreated'],
                     'A8_DRIVER_READONLY_PREFLIGHT')
            else:
                row = driver_ingress(name, launcher.BUNDLE, SELECTED, argv)
            drivers[name] = row['programSHA256']""")
    edit("""        from aeris_runtime.admission_supervisor import inspect
        try:""",
         """        from aeris_runtime.admission_supervisor import inspect
        from aeris_runtime.runtime_zip import retained_a7_campaign
        allocated += retained_a7_campaign()['artifactBytes']
        need(policy.ARTIFACT_CAP == 40 * 2**20 + 52 * 1024
             and policy.RESERVE == 5 * 2**20 and policy.DIAGNOSTIC_GRANT == 148 * 1024
             and RAW_LIMIT + CONTROL_LIMIT + TERMINAL_LIMIT == policy.DIAGNOSTIC_GRANT,
             'A8_AUTHORIZED_BUDGET')
        try:""")
    return source.replace('betasim25-repair03-', 'betasim25-repair04-').replace("'A7_", "'A8_")


if __name__ == '__main__':
    exec(compile(source_for_a8(), __file__, 'exec'), globals())
