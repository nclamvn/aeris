"""Bind the live Guardian child to its owner's selected ZIP and ledger."""

import json
import os
from pathlib import Path
import signal
import sys
import time


def guardian_args(owner):
    from .polygon_admission import current
    from .release_plan_h13 import role_for_slot

    chosen = current()
    role = role_for_slot(owner.root.name)[0]
    return [sys.executable, '-I', '-S', '-B', chosen.launcher, '--candidate',
            str(owner.candidate_archive), '--sha256', owner.digest, '--guardian-role', role]


def selected_context(digest, manifest, seal, sources, fence, launcher, allocation):
    from .integrated_release import canonical, config
    from .pipeline_contract import require_closed_contract
    from .polygon_admission import Selection, sha

    pins = sha(canonical({**manifest['sourceSHA256'], **seal['resolved']}))
    source = sha(canonical({'candidate': digest, 'pins': pins}))
    return Selection(digest, source, config()['profileSpec'], sha(sources['emulator-spec.json']),
                     seal['resolved']['aeris_runtime/assets/release-plan-h13.json'], pins,
                     seal['resolved']['aeris_runtime/admission_supervisor.py'],
                     seal['resolved']['aeris_runtime/selected_history.py'],
                     fence, os.getpid(), require_closed_contract()['sourcePinsSHA256'],
                     allocation, str(launcher))


def checked_inherited_fence():
    from .fence_component import InheritedFence, observe_lock
    from .handoff_registry import _asset
    from .paths import repository
    from .polygon_admission import require

    fence = InheritedFence.from_environment()
    asset, _ = _asset()
    root = repository() / 'evidence/betarc01'
    locks = [*asset['locks'], observe_lock(root / 'm4901/metadata-budget/metadata-ledger.lock'),
             observe_lock(root / 'release-runtime-betasim25-repair02/lock')]
    desc = fence.descriptor
    require(desc['supervisorPID'] == os.getppid() and desc['locks'] == locks,
            'GUARDIAN_EXACT_PARENT_AND_SIX_LOCKS')
    fence.check_ingress()
    return fence


class GuardianPermit:
    """A child may attach to one active owner. It cannot seed or advance a role."""

    def __init__(self, selected, role, root, registry_path, head, binding, lineage, model):
        from .polygon_admission import registry_slots

        self.selection = selected
        self.role = role
        self.slots = registry_slots(role)
        self.root = root
        self.registry = registry_path
        self.head = head
        self.binding = binding
        self.lineage = lineage
        self.model = model

    def check(self, *, ingress=True):
        from .handoff_registry import _read_registry
        from .polygon_admission import current, require

        require(current(check_ingress=ingress) is self.selection, 'GUARDIAN_EPOCH_ENDED')
        original, head = _read_registry(self.registry, selected_slots=self.slots)
        require(head == self.head and original['binding'] == self.binding,
                'GUARDIAN_REGISTRY_DRIFT')
        return self


def attach_guardian(selection, role, base, manifest):
    from .admission_supervisor import read_predecessor
    from .handoff_registry import REGISTRY_CHARGE, _read, _read_registry
    from .integrated_release import config, roles
    from .metadata_budget import LEDGER, encoded
    from .metadata_campaign import Escrow
    from .paths import repository
    from .polygon_admission import REGISTRY, cold_owner, registry_slots, require

    home = repository()
    slot = roles()[role]['slot']
    root = home / 'evidence/betarc01' / slot / 'metadata-budget'
    old, previous, _ = read_predecessor(base, manifest)
    owner, lineage = cold_owner(old, previous, REGISTRY_CHARGE)
    registry = home / REGISTRY
    prepared, head = _read_registry(registry, selected_slots=registry_slots(role))
    binding = prepared['binding']
    require(binding['candidate'] == selection.candidate and binding['source'] == selection.source
            and binding['assetSHA256'] == selection.source_pins
            and binding['predecessorLedgerSHA256'] == lineage['ledgerSHA256'],
            'GUARDIAN_SELECTED_REGISTRY_ORIGIN')
    lineage['registrySHA256'] = head
    campaign = Escrow(home / config()['metadataRoot'], selection.candidate, config())
    state, _, _ = campaign.read()
    parent = os.getppid()
    require(state['active']['ownerPID'] == parent and state['active']['slot'] == slot
            and state['sourceIdentity'] == selection.source, 'GUARDIAN_ACTIVE_ESCROW_PARENT')
    ledger_path = root / 'metadata-ledger.json'
    deadline = time.monotonic_ns() + 2_000_000_000
    while True:
        selection.fence.check_ingress()
        raw = _read(ledger_path, LEDGER // 2)
        state = json.loads(raw)
        require(encoded(state) == raw and state['rootPID'] == parent
                and state['sourceIdentity'] == selection.source and state['phase'] == 'LIVE'
                and state['admitted'] is True and state['mockOnly'] is False
                and state['handoffLineage'] == lineage and state['releaseEscrow']['slot'] == slot
                and state['releaseEscrow']['release'] == selection.candidate,
                'GUARDIAN_SELECTED_ACTIVE_LEDGER')
        actors = [r for token, r in state['leaseActors'].items()
                  if token in state['inFlight'] and r['parentPID'] == parent]
        if any(row['childPID'] == os.getpid() for row in actors):
            return GuardianPermit(selection, role, root, registry, head, binding, lineage,
                                  {'quarantine': owner['inFlight']})
        require(any(row['childPID'] is None for row in actors) and time.monotonic_ns() < deadline,
                'GUARDIAN_NOT_ENROLLED_BY_CURRENT_WRITER')
        time.sleep(.001)


def guardian(archive, digest, base, manifest, seal, sources, launcher, allocation, role, *, probe=False):
    from . import emulator, polygon_admission as scope
    from .inventory import Inventory
    from .paths import repository
    from .release_plan_h13 import role as declared
    from .runtime_zip import selected_candidate

    scope.require_role(role)
    _, verified, spec_raw = selected_candidate(archive, digest)
    fence = checked_inherited_fence()
    try:
        selection = selected_context(digest, manifest, seal, sources, fence, launcher, allocation)
        from polygon_capsule import read_regular
        spec_path = repository() / selection.spec_path
        actual, info = read_regular(spec_path, 131072, immutable=False)
        scope.require(info.st_nlink == 1 and actual == spec_raw, 'GUARDIAN_SELECTED_SPEC_ORIGINAL')
        with scope.select(selection):
            if probe:
                return {'candidateSHA256': digest, 'role': role, 'locksHeld': 6, 'actorStarted': False,
                        'selectedSource': verified['candidateCapsule'], 'parentPID': os.getppid()}
            permit = attach_guardian(selection, role, base, manifest)
            with scope.guardian_epoch(permit):
                spec = json.loads(spec_raw)
                row = declared(role)
                root = permit.root.parent
                inv = Inventory(root, repository() / 'planning/betarc01', spec['AVD'],
                                root / 'avd-baseline.json', artifact_root=base.parent)
                signal.signal(signal.SIGTERM, emulator.stop)
                signal.signal(signal.SIGINT, emulator.stop)
                signal.signal(signal.SIGUSR1, emulator.fail_dispose)
                os.environ.update(AERIS_METADATA_BUDGET=str(permit.root), AERIS_CANDIDATE_SHA256=digest)
                return emulator.run(spec, root / 'guardian', root / 'campaign-clock.json',
                                    inv, seconds=row['seconds'])
    finally:
        fence.close()
