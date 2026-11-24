"""Two-lane selector (ADR-116). Default stays the sealed qualification lane.

sealed: unchanged MetadataBudget/escrow/campaign machinery; required for any acceptance claim.
fast:   development lane; same flight-path guards (journals, fsync, disk floor, 250 ms
        publication deadline, input lease) but no metadata escrow or campaign funding.
        Fast-lane results are never qualification evidence.
"""
import os,json,hashlib
from pathlib import Path
LANES=('sealed','fast')
BASE_SHA256='99a987c3efafb146bdd3c241787602e4b4d305ead11ce1e6a21164b9f735656d'
def current():
    lane=os.environ.get('AERIS_LANE','sealed')
    if lane not in LANES:raise ValueError('AERIS_LANE_UNKNOWN')
    if lane=='fast' and os.environ.get('AERIS_CANDIDATE_DIR'):raise ValueError('FAST_LANE_FORBIDS_SEALED_CANDIDATE')
    return lane
def stack_root():
    root=Path(__file__).resolve().parents[2]
    if not (root/'MANIFEST.json').is_file():raise ValueError('FAST_LANE_REQUIRES_STACK_TRUNK')
    return root
def native_manifest():
    """Native identity for the fast lane: base candidate manifest, cross-checked with stack/MANIFEST.json."""
    from . import candidate
    from .paths import repository
    stack=json.loads((stack_root()/'MANIFEST.json').read_bytes())
    if stack.get('baseSHA256')!=BASE_SHA256:raise ValueError('STACK_BASE_IDENTITY')
    manifest=candidate.read_manifest(repository()/'evidence/nativejournal17/candidates'/BASE_SHA256)
    if manifest['native']['APK_SHA256']!=stack.get('apkSHA256'):raise ValueError('STACK_APK_IDENTITY')
    return manifest
