"""Compose the third cohort's source only from the exact R1 snapshot."""
import ast
import hashlib
import importlib
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
PREP = Path(__file__).resolve().parent
R1 = 'runtime-betasim25-repair01'
R2 = 'runtime-betasim25-repair02'
OLD = Path('planning/betasimrc02') / R1
NEW = OLD.with_name(R2)
HERE = ROOT / NEW
PKG = HERE / 'runtime/source/aeris_runtime'
ASSETS = PKG / 'assets'
SNAPSHOT = PREP.parent / 'repair01/draft-source-snapshot.json'
SLOT_PATCH = PREP.parent / 'repair01/postflight-slot-proof/slot-binding.patch'
SLOT_PATCH_SHA256 = 'e5da13a0f2ff52467992baad1f5d3469e5c16d97e01e18137b7232242a276003'
CANDIDATE = 'bf9139b37d36a773cf4403f6f392b4035a5554a37a615e541d354042629ea9f3'
PLAN = 'assets/release-plan-h13.json'
GENERATED = {'assets/runtime-boundary.json', 'assets/product-input-closure.json',
             'assets/pipeline-writer-pins.json', PLAN}
RETAINED_R1_DIAGNOSTICS = (
    f'{R1}/control.pack10', f'{R1}/raw-arena.bin', f'{R1}-terminal.json',
)
R1_SLOTS = [*(f'm480{i}' for i in range(1, 9)), *(f'r{i}' for i in range(860, 873))]
R2_SLOTS = [*(f'm490{i}' for i in range(1, 9)), *(f'r{i}' for i in range(880, 893))]


def need(ok, code):
    if not ok:
        raise ValueError('R2_DRAFT_' + code)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def enc(value):
    return (json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False) + '\n').encode()


def replace(raw, old, new):
    need(raw.count(old) == 1, 'EXACT_PREIMAGE:' + old[:80])
    return raw.replace(old, new)


def put(path, raw):
    need(path.is_relative_to(HERE) and not any(p.is_symlink() for p in (path, *path.parents)),
         'OWNED_TARGET_ONLY')
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as stream:
        stream.write(raw)


def exact_originals():
    snapshot = json.loads(SNAPSHOT.read_bytes())
    rows = snapshot['files']
    need(len(rows) == snapshot['fileCount'] == 220, 'R1_SOURCE_SET')
    actual = {p.relative_to(ROOT).as_posix() for p in (ROOT / OLD).rglob('*')
              if p.is_file() and '__pycache__' not in p.parts}
    need(actual == set(rows), 'R1_EXACT_SOURCE_MEMBERS')
    for name, row in rows.items():
        path = ROOT / name
        info = path.lstat()
        need(stat.S_ISREG(info.st_mode) and not any(p.is_symlink() for p in path.parents)
             and info.st_size == row['bytes'] and stat.S_IMODE(info.st_mode) == row['mode']
             and sha(path.read_bytes()) == row['sha256'], 'R1_SOURCE_DRIFT:' + name)
    return rows


def retained_diagnostic_rows():
    root = ROOT / 'evidence/betasim-g3-life'
    terminal = root / f'{R1}-terminal.json'
    need(terminal.is_file() and not terminal.is_symlink(), 'R1_TERMINAL_PRESENT')
    need({p.name for p in (root / R1).iterdir()} == {'control.pack10', 'raw-arena.bin'},
         'R1_EXACT_DIAGNOSTIC_MEMBERS')
    rows = {}
    for name in RETAINED_R1_DIAGNOSTICS:
        path = root / name
        info = path.lstat()
        need(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and not path.is_symlink(),
             'R1_DIAGNOSTIC_ORIGINAL:' + name)
        rows[name] = {'sha256': sha(path.read_bytes()), 'bytes': info.st_size,
                      'physicalBytes': info.st_blocks * 512, 'mode': stat.S_IMODE(info.st_mode)}
    need(sum(v['physicalBytes'] for v in rows.values()) == 148 * 1024, 'R1_FULL_DIAGNOSTIC_CHARGE')
    return rows


def rebase_lifecycle(text, rows):
    tree = ast.parse(text)
    node = next(n for n in tree.body if isinstance(n, ast.Assign) and any(
        isinstance(t, ast.Name) and t.id == 'RETAINED_HISTORY' for t in n.targets))
    history = ast.literal_eval(node.value)
    need(len(history) == 114 and not set(history).intersection(rows), 'R1_DIAGNOSTIC_APPEND_ONLY')
    history.update(rows)
    lines = text.splitlines(keepends=True)
    lines[node.lineno - 1:node.end_lineno] = ['RETAINED_HISTORY = ' + repr(history) + '\n']
    text = ''.join(lines)
    for name in ('EVIDENCE', 'TERMINAL'):
        suffix = '-terminal.json' if name == 'TERMINAL' else ''
        text = replace(text, f"{name} = ENVELOPE_ROOT / '{R1}{suffix}'",
                       f"{name} = ENVELOPE_ROOT / '{R2}{suffix}'")
    return text


def compose():
    need(shutil.disk_usage(ROOT).free >= 10 * 2**30, 'DISK_FLOOR')
    need(not HERE.exists() and not HERE.is_symlink(), 'ONE_SOURCE_DRAFT_NO_REWRITE')
    for slot in R2_SLOTS:
        path = ROOT / 'evidence/betarc01' / slot
        need(not path.exists() and not path.is_symlink(), 'R2_SLOT_UNUSED:' + slot)
    rows = exact_originals()
    diagnostics = retained_diagnostic_rows()
    need(sha(SLOT_PATCH.read_bytes()) == SLOT_PATCH_SHA256, 'REVIEWED_SLOT_PATCH')
    for name in rows:
        rel = Path(name).relative_to(OLD)
        if rel.is_relative_to('runtime/source/aeris_runtime') and str(rel.relative_to('runtime/source/aeris_runtime')) in GENERATED:
            continue
        put(HERE / rel, (ROOT / name).read_bytes())
    subprocess.run(['patch', '-s', '-p1', '-i', str(SLOT_PATCH)], cwd=HERE, check=True)
    changed = []
    for path in sorted(HERE.rglob('*')):
        if not path.is_file() or path.suffix not in ('.py', '.mjs', '.json'):
            continue
        rel = path.relative_to(HERE).as_posix()
        # R1 publication consent and predecessor asset remain scoped to R1.
        if rel.endswith(('/candidate.py', '/owner-handoff.json')) or rel == 'fresh-emulator-spec.json':
            continue
        raw = path.read_text()
        if rel == 'lifecycle.py':
            new = rebase_lifecycle(raw, diagnostics)
        elif rel == 'runtime/source/aeris_runtime/inventory.py':
            new = replace(raw, "'release-runtime-betasim25')",
                          "'release-runtime-betasim25','release-runtime-betasim25-repair01')")
            new = replace(new, "'m3002','m4701')", "'m3002','m4701','m4801')")
            new = replace(new, f"profileHome']!='.local/betaintegrated01/betasim-{R1}'",
                          f"profileHome']!='.local/betaintegrated01/betasim-{R2}'")
        else:
            new = raw.replace(R1, R2).replace('betasim25-repair01-', 'betasim25-repair02-')
        if rel == 'runtime/source/aeris_runtime/handoff_registry.py':
            new = replace(new, "f'm480{i}'", "f'm490{i}'")
            new = replace(new, 'range(860, 873)', 'range(880, 893)')
        if rel == 'runtime/source/aeris_runtime/assets/integrated-release.json':
            release = json.loads(new)
            prior = json.loads(raw)
            mapping = dict(zip(R1_SLOTS, R2_SLOTS, strict=True))
            for step in release['steps']:
                step['slot'] = mapping[step['slot']]
            for key in ('guards', 'artifactCapBytes', 'metadataCapBytes', 'retainedStartupFailure'):
                need(release[key] == prior[key], 'ORIGINAL_RELEASE_GUARD:' + key)
            new = enc(release).decode()
        if rel == 'funding_scope.py':
            new = replace(new, "2*proof['wholePhysicalMaximumBytes']", "proof['wholePhysicalMaximumBytes']")
        if new != raw:
            path.write_text(new)
            changed.append(rel)
    close_graph()
    return {'copiedSourceFiles': len(rows), 'namespaceAdjustedFiles': changed,
            'retainedDiagnosticPhysicalBytes': sum(v['physicalBytes'] for v in diagnostics.values()),
            'candidateCreated': False, 'actorsStarted': False}


def close_graph():
    sys.path[:0] = [str(PKG.parent), str(ROOT)]
    os.environ['AERIS_REPOSITORY_ROOT'] = str(ROOT)
    area = '.'.join(NEW.parts)
    gate = importlib.import_module(area + '.bootstrap.avd_gate')
    spec_contract = importlib.import_module(area + '.profile_contract')
    spec_path = HERE / 'fresh-emulator-spec.json'
    spec_path.write_bytes(enc(spec_contract.derive_spec(json.loads(spec_path.read_bytes()), ROOT, gate)))

    from aeris_runtime.integrated_release import compatible_plan
    put(PKG / PLAN, enc(compatible_plan()))
    from aeris_runtime.dependencies import LEAVES
    from aeris_runtime.metadata_budget import observer_envelope
    from aeris_runtime.pipeline_contract import health_contract, owners, sites, source_pins
    from aeris_runtime.product_inputs import discover
    from planning.betasimrc02.g3live.prepare import python_source_inputs

    old_assets = ROOT / OLD / 'runtime/source/aeris_runtime/assets'
    old_graph = json.loads((old_assets / 'product-input-closure.json').read_bytes())
    seeds = [str(p.relative_to(ROOT)) for p in HERE.rglob('*.py')]
    reads = [x.replace(str(OLD) + '/', str(NEW) + '/') for x in old_graph['readInputs']]
    reads += [x for x in python_source_inputs(seeds) if not x.startswith(str(PKG.relative_to(ROOT)) + '/')]
    entries = [x.replace(str(OLD) + '/', str(NEW) + '/') for x in old_graph['entrypoints']]
    graph = discover(entries, reads)
    policy = json.loads((old_assets / 'runtime-boundary.json').read_bytes())
    policy['activeRuntimeInputSetSHA256'] = sha(enc(sorted(graph['pins'])))
    put(ASSETS / 'runtime-boundary.json', enc(policy))
    graph = discover(entries, reads)
    put(ASSETS / 'product-input-closure.json', enc(graph))
    closed = dict(format='aeris-positive-campaign-writer-contract', version=4,
                  sourceSHA256=source_pins(PKG), sites=sites(PKG, include_source_sha=False),
                  siteFileHashBinding='SOURCE_SHA256_BY_EXACT_LOGICAL_MODULE', owners=owners(),
                  envelope=observer_envelope(), frozenLeafSHA256={n: sha((ROOT / n).read_bytes()) for n in LEAVES},
                  productInputClosure=graph, healthContract=health_contract(),
                  metadataBoundary='EXPLICIT_PREWRITE_HOOK_OR_PARENT_BOUNDED_PIPE')
    put(ASSETS / 'pipeline-writer-pins.json', enc(closed))


if __name__ == '__main__':
    print(json.dumps(compose(), sort_keys=True))
