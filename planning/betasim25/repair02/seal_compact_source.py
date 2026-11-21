"""Recompute R2 source contracts from the checkout before candidate preview."""

import hashlib
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
STAGE = ROOT / 'planning/betasimrc02/runtime-betasim25-repair02'
PACKAGE = STAGE / 'runtime/source/aeris_runtime'
ASSETS = PACKAGE / 'assets'
LEGACY_LOADER = 'planning/betarc01/node_alias_h9/verified-loader.mjs'
R2_LOADER = str((STAGE / 'node/verified-loader.mjs').relative_to(ROOT))
OLD15_MANIFEST = 'evidence/runtime-transport15/candidates/c26586cc36f2a540a001fb616460aad90255cb936b92cc4f76311609acc9ed4b/candidate.json'


def encoded(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode() + b'\n'


def update(path, raw):
    if path.is_symlink() or path.parent != ASSETS:
        raise ValueError('R2 source contract target')
    pending = path.with_name('.' + path.name + '.pending')
    with pending.open('xb') as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(pending, path)


def seal():
    sys.path[:0] = [str(PACKAGE.parent), str(ROOT)]
    os.environ['AERIS_REPOSITORY_ROOT'] = str(ROOT)
    from aeris_runtime.product_inputs import R1_GRAPH, discover, graph_base, pack_graph, validate
    from aeris_runtime.pipeline_contract import compact_writer_pins, require_closed_contract
    from planning.betasimrc02.g3live.prepare import python_source_inputs

    base = graph_base()
    entries = [R2_LOADER if name == LEGACY_LOADER else name for name in base['entrypoints']]
    reads = set(base['readInputs'])
    reads.discard(LEGACY_LOADER)
    reads.update((R1_GRAPH, R1_GRAPH.split('/source/', 1)[0] + '/candidate.json',
                  OLD15_MANIFEST, R2_LOADER))
    seeds = [str(path.relative_to(ROOT)) for path in STAGE.rglob('*.py')]
    reads.update(name for name in python_source_inputs(seeds)
                 if not name.startswith(str(PACKAGE.relative_to(ROOT)) + '/'))
    graph = discover(entries, reads)
    boundary_path = ASSETS / 'runtime-boundary.json'
    boundary = json.loads(boundary_path.read_bytes())
    boundary['activeRuntimeInputSetSHA256'] = hashlib.sha256(encoded(sorted(graph['pins']))).hexdigest()
    update(boundary_path, encoded(boundary))
    graph = discover(entries, reads)
    graph_raw = pack_graph(graph)
    update(ASSETS / 'product-input-closure.json', graph_raw)
    update(ASSETS / 'pipeline-writer-pins.json', compact_writer_pins())
    if validate() != graph:
        raise ValueError('R2 graph round trip')
    return {'storedGraphBytes': len(graph_raw), 'logicalGraphBytes': len(encoded(graph)),
            'productPins': len(graph['pins']), 'writerContract': require_closed_contract()}


if __name__ == '__main__':
    print(json.dumps(seal(), sort_keys=True))
