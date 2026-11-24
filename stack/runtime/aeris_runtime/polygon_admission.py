"""One supervisor's selection, cold cut and transfer of its writer budget."""

from contextlib import contextmanager
from copy import deepcopy
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
from types import MappingProxyType

from .integrated_release import canonical

ROLES = ('fresh-install', 'sdk-first', 'sdk-second', 'native-gate', 'unused-maintenance', 'polygon')
SLOTS = ('m7201', 'm7202', 'm7203', 'r995', 'm7204', 'r996')
LEDGER_SHA = '7ea4ea4ee8b1f5449eac3ff09a5d45d0d103e60565b6984a6c8c7a72fb91cfda'
ESCROW_SHA = '83f192b8c9387aef884e93395c41aa50061e2229b916a5046f028bfa4e1aec67'
PROFILE = '.local/betaintegrated01/betasim-runtime-native-console03'
ROOT = 'evidence/betarc01/release-runtime-native-console03'
REGISTRY = 'evidence/betarc01/reports/native-console03-ownership'
PREFIX = 'native-console03'
DIAGNOSTIC_BYTES = 148 * 1024
_ACTIVE = None


def require(ok, code):
    if not ok:
        raise ValueError('POLYGON_' + code)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def require_role(role):
    require(type(role) is str and role in ROLES, 'ROLE_OUTSIDE_FUNDED_PREFIX')
    return role


@dataclass(frozen=True)
class Selection:
    candidate: str
    source: str
    spec_path: str
    spec_sha: str
    role_asset_sha: str
    source_pins: str
    entry_sha: str
    phase_sha: str
    fence: object
    pid: int
    writer_pins: str
    artifactAllocation: int
    launcher: str


@contextmanager
def select(selection):
    global _ACTIVE
    require(_ACTIVE is None and type(selection) is Selection and selection.pid == os.getpid(),
            'ONE_SUPERVISOR_SELECTION')
    selection.fence.check_ingress()
    require(len((selection.fence.descriptor() if callable(selection.fence.descriptor) else selection.fence.descriptor)['locks']) == 6, 'SIX_PREDECESSOR_LOCKS')
    _ACTIVE = selection
    try:
        yield selection
    finally:
        _ACTIVE = None


def current(*, check_ingress=True):
    require(type(_ACTIVE) is Selection and _ACTIVE.pid == os.getpid(), 'CURRENT_SELECTION_REQUIRED')
    if check_ingress:
        _ACTIVE.fence.check_ingress()
    return _ACTIVE


@contextmanager
def guardian_epoch(permit):
    from .runtime_zip import GuardianPermit

    global _WRITER
    require(_WRITER is None and type(permit) is GuardianPermit
            and permit.selection is current(), 'GUARDIAN_PERMIT_CONTEXT')
    _WRITER = permit.check()
    try:
        yield
    finally:
        _WRITER = None


@contextmanager
def continuation_epoch(permit):
    from .runtime_zip import ContinuationPermit

    global _WRITER
    require(_WRITER is None and type(permit) is ContinuationPermit
            and permit.selection is current() and not permit.seeded, 'CONTINUATION_PERMIT_CONTEXT')
    _WRITER = permit.check()
    try:
        yield
    finally:
        _WRITER = None


def registry_slots(role):
    return tuple(slot for _, slot in control_context(role).roles)


def control_context(role):
    from .control_publications import Context
    from .integrated_release import roles
    from .storage_profile import profile_contract

    require_role(role)
    selected = current()
    rows = tuple((r, v['slot']) for r, v in roles().items())
    require(rows == tuple(zip(ROLES, SLOTS)) and len(rows) == 6, 'SOURCE_ROLE_AND_SLOT_JOIN')
    return Context(selected.source, selected.candidate, selected.entry_sha, selected.role_asset_sha,
                   rows, selected.writer_pins, selected.phase_sha, sha(canonical(profile_contract())))


def exact_next(role, closed):
    require_role(role)
    require(type(closed) is int and 0 <= closed < len(ROLES) and ROLES[closed] == role,
            'EXACT_NEXT_ROLE')
    return role


def cold_owner(ledger_raw, escrow_head, registry_charge):
    from .failed_owner import handoff_owner
    return handoff_owner(ledger_raw, escrow_head, registry_charge)


class AdmissionWriter:
    """The current supervisor may transfer the checked budget to one consumer."""

    def __init__(self, role, inventory, cold, owner, lineage, recheck, recheck_after_registry, recheck_owner):
        from .metadata_campaign import _require_issued_cold
        from .inventory import Inventory, FreshAVDAbsenceProof

        self.selection = current()
        require(role == ROLES[0] and exact_next(role, cold['completed']) == role,
                'FIRST_OWNER_ONLY')
        require(type(inventory) is Inventory and type(inventory.freshAVDAbsence) is FreshAVDAbsenceProof
                and inventory.freshAVDAbsence.source_only is False, 'SOURCE_ISSUED_INVENTORY')
        proof = inventory.freshAVDAbsence.check()
        require(proof.candidate == self.selection.candidate and proof.source == self.selection.source,
                'INVENTORY_SELECTION_JOIN')
        _require_issued_cold(cold)
        require(cold['sourceOnly'] is False and cold['candidateSHA256'] == self.selection.candidate
                and cold['sourceIdentity'] == self.selection.source and cold['cut'].admitted
                and cold['fundingOwner'] == owner, 'SOURCE_ISSUED_FUNDED_CUT')
        self.role = role
        self.inventory = inventory
        self.cold = cold
        self.owner = canonical(owner)
        self.lineage = canonical(lineage)
        self.recheck = recheck
        self.recheck_after_registry = recheck_after_registry
        self.recheck_owner = recheck_owner
        self.consumed = False
        self.slots = tuple(slot for _, slot in control_context(role).roles)
        self.binding = None

    def publish_and_consume(self, role, destination, ledger_raw, consumer):
        from .handoff_registry import _publish_registry_files, process_start
        from .paths import repository

        require(Path(destination) == repository() / REGISTRY, 'EXACT_SUCCESSOR_REGISTRY')
        require(callable(consumer), 'WRITER_CONSUMER_REQUIRED')

        def commit(cut, owner, lineage):
            selected = self.selection
            descriptor = selected.fence.descriptor()
            self.binding = {'source': selected.source, 'candidate': selected.candidate,
                            'slots': list(self.slots), 'assetSHA256': selected.source_pins,
                            'predecessorLedgerSHA256': lineage['ledgerSHA256'],
                            'supervisor': {'pid': selected.pid, 'start': process_start(selected.pid),
                                           'locksSHA256': sha(canonical(descriptor['locks']))}}
            receipt, token = _publish_registry_files(
                destination, self.binding, lineage, cut['filesystemCut'].identity, selected.fence,
                self.recheck_after_registry, self.inventory.freshAVDAbsence.as_dict(),
                selected_slots=self.slots)
            with writer_epoch(self, destination, receipt['registrySHA256'], token, ledger_raw) as permit:
                return consumer(permit)

        return self.consume(role, commit)

    def consume(self, role, consumer):
        """Transfer once, under the same held fence and exact resource cut."""
        from .obligation_reader import recheck_cut_originals
        from .paths import repository

        from .runtime_zip import current_predecessor
        require(current() is self.selection and require_role(role) == self.role and not self.consumed,
                'CURRENT_SELECTION_AND_ONE_CONSUMER')
        self.recheck()
        current_predecessor(role)
        self.inventory.freshAVDAbsence.check()
        recheck_cut_originals(repository(), self.cold['catalogue'], self.cold['filesystemCut'])
        self.consumed = True
        return consumer(self.cold, MappingProxyType(json.loads(self.owner)), json.loads(self.lineage))


def require_execution_scope(role, candidate):
    """Reject direct launch, foreign candidate and roles outside the stage."""
    require_role(role)
    selection = current()
    require(selection.candidate == candidate, 'EXECUTION_CANDIDATE_JOIN')
    from .runtime_zip import ContinuationPermit
    require(type(_WRITER) in (_WriterPermit, ContinuationPermit) and _WRITER.selection is selection and _WRITER.role == role,
            'SAME_SUPERVISOR_WRITER_REQUIRED')
    return _WRITER.check()


_WRITER = None


@contextmanager
def writer_epoch(transfer, root, head, token, ledger_raw):
    """Attach the freshly committed registry to a local metadata writer."""
    global _WRITER
    require(_WRITER is None and type(transfer) is AdmissionWriter and transfer.consumed
            and current() is transfer.selection, 'CURRENT_WRITER_TRANSFER')
    permit = _WriterPermit(transfer, root, head, token, ledger_raw)
    permit.check()
    _WRITER = permit
    try:
        yield permit
    finally:
        _WRITER = None


def metadata_writer(root):
    require(_WRITER is not None and _WRITER.root == Path(root).absolute()
            and _WRITER.selection is current(), 'METADATA_WRITER_NOT_TRANSFERRED')
    permit = _WRITER.check()
    return permit.selection.fence, permit


class _WriterPermit:
    def __init__(self, transfer, root, head, token, ledger_raw):
        from .paths import repository

        self.transfer = transfer
        self.slots = transfer.slots
        self.selection = transfer.selection
        self.role = transfer.role
        self.root = repository() / 'evidence/betarc01' / SLOTS[ROLES.index(self.role)] / 'metadata-budget'
        self.registry = Path(root)
        self.head = head
        self.token_sha = sha(token.encode())
        self.old = json.loads(ledger_raw)
        self.lineage = json.loads(transfer.lineage)
        require(sha(ledger_raw) == self.lineage['ledgerSHA256'], 'WRITER_ORIGINAL_LEDGER')
        owner = self.owner_state()
        self.model = {'emergencyRemaining': owner['closureRemaining'],
                      'closingSubcaps': owner['closingOwners'], 'quarantine': owner['inFlight']}
        self.seeded = False

    def check(self, *, ingress=True):
        from .handoff_registry import _json, _read, _read_registry

        require(_ACTIVE is self.selection and self.selection.pid == os.getpid(), 'WRITER_EPOCH_ENDED')
        if ingress:
            self.selection.fence.check_ingress()
        else:
            self.selection.fence.check_drain()
        prepared, head = _read_registry(self.registry, selected_slots=self.transfer.slots)
        committed = _json(_read(self.registry / 'COMMITTED.json', 4096))
        binding = prepared['binding']
        require(head == self.head and binding == self.transfer.binding
                and committed['activationSHA256'] == self.token_sha
                and prepared['inventoryCutSHA256'] == self.transfer.cold['filesystemCut'].identity,
                'WRITER_REGISTRY_OR_ACTIVATION_DRIFT')
        return self

    def owner_state(self):
        return json.loads(self.transfer.owner)

    def revalidate_cold(self):
        self.check()
        self.transfer.recheck_owner()

    def seed_ledger(self, budget, value, escrow):
        from .metadata_budget import MetadataBudget

        self.check()
        require(type(budget) is MetadataBudget and budget.handoff is self and budget.root == self.root
                and value['sourceIdentity'] == self.selection.source
                and escrow['release'] == self.selection.candidate and not self.seeded, 'EXACT_LEDGER_WRITER')
        self.seeded = True
        owner = self.owner_state()
        for key in ('remaining', 'normalReserve', 'normalCleanupReserve',
                    'closureRemaining', 'closingOwners'):
            value[key] = deepcopy(owner[key])
        for key in ('normalLogicalRemaining', 'failureRecords', 'writes', 'fileHighWater'):
            value[key] = deepcopy(self.old[key])
        value['inFlight'] = {}
        value['leaseActors'] = {}
        require(value['campaignPriorExportBytes'] == self.old.get('campaignPriorExportBytes', 0),
                'ORIGINAL_EXPORT_HIGH_WATER')
        value['handoffLineage'] = {**self.lineage, 'registrySHA256': self.head}
        return True


def selected_quarantine(lineage):
    permit = _WRITER
    require(permit is not None and lineage == {**permit.lineage, 'registrySHA256': permit.head},
            'SELECTED_QUARANTINE_ORIGINAL_REFERENCE')
    # The prechecked seven tokens stay out of new active leases. This path is
    # called from hot accounting, so it uses the sealed in-process snapshot.
    return deepcopy(permit.model['quarantine'])
