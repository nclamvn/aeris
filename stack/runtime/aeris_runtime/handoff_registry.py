"""Finite handoff from the original m4701 and m4801 failures.

The append-only registry is DATA. A process-local permit additionally requires
the selected source/C0, unchanged originals and the *inherited* kernel fence.
This module never opens/flocks an old lock: that would deadlock the shared OFD.
"""
from pathlib import Path
from contextlib import contextmanager
import copy, fcntl, hashlib, json, os, stat, subprocess, threading, weakref, secrets

from .paths import PACKAGE_ROOT, repository
from .integrated_release import canonical, need
from .handoff_model import (
    residual_from_first_original, residual_from_original, LEDGER_SHA, CANDIDATE,
    FIRST_LEDGER_SHA, FIRST_CANDIDATE, PRIOR_REGISTRY_HEAD, QUARANTINE,
)
from .fence_component import InheritedFence, SupervisorFence

ASSET = 'assets/owner-handoff.json'
ASSET_SHA256 = 'bc954645bff02be295ae5b25012b9597a6b15684ba9a6b0c96186682daaf1208'
FIRST_ASSET_SHA256 = 'ecede39e548e6925f48587f5b5c2e9d6879efba25e4ae1216fbe8136b2c0bb98'
REGISTRY_REL = 'evidence/betarc01/reports/betasim25-repair02-ownership'
FIRST_REGISTRY_REL = 'evidence/betarc01/reports/betasim25-repair01-ownership'
REGISTRY_BOUNDS = (('PREPARED.json', 4096), ('SEALED.json', 4096),
                   ('COMMITTED.json', 4096))
REGISTRY_CHARGE = 20480  # three files12K + directory4K + separate lock4K
LINEAGE_MAX_BYTES = 768
FIRST_SLOTS = tuple([f'm480{i}' for i in range(1, 9)] +
                    [f'r{i}' for i in range(860, 873)])
NEW_SLOTS = tuple([f'm490{i}' for i in range(1, 9)] +
                  [f'r{i}' for i in range(880, 893)])
FIRST_ESCROW = 'evidence/betarc01/release-runtime-betasim25'
PRIOR_ESCROW = 'evidence/betarc01/release-runtime-betasim25-repair01'
FIRST_BUDGET = 'evidence/betarc01/m4701/metadata-budget'
PRIOR_BUDGET = 'evidence/betarc01/m4801/metadata-budget'
PRIOR_CASE = 'evidence/betarc01/m4801'
_ISSUER = object()
_PERMITS = weakref.WeakValueDictionary()
_ROOTS = weakref.WeakValueDictionary()
_ACTIVATIONS = {}
_SPAWNED = set()
ACTIVATION_ENV = 'AERIS_HANDOFF_INITIAL_ACTIVATION_V1'


def _sha(raw): return hashlib.sha256(raw).hexdigest()


def _read(path, maximum):
    """Stable, bounded NOFOLLOW original, including multiply-linked source."""
    path = Path(path).absolute()
    need(not any(p.is_symlink() for p in (path, *path.parents)), 'HANDOFF_NO_ALIAS')
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    try:
        a = os.fstat(fd)
        need(stat.S_ISREG(a.st_mode) and a.st_size <= maximum,
             'HANDOFF_ORIGINAL_BOUND')
        raw = os.read(fd, maximum + 1)
        b = os.fstat(fd); c = path.lstat()
        key = lambda s: (s.st_dev, s.st_ino, s.st_mode, s.st_nlink,
                         s.st_size, s.st_blocks, s.st_mtime_ns, s.st_ctime_ns)
        need(key(a) == key(b) == key(c) and len(raw) == a.st_size,
             'HANDOFF_STABLE_ORIGINAL')
        return raw
    finally: os.close(fd)


def _json(raw):
    def unique(items):
        out = {}
        for k, v in items:
            need(k not in out, 'HANDOFF_DUPLICATE_JSON'); out[k] = v
        return out
    value = json.loads(raw, object_pairs_hook=unique)
    need(type(value) is dict and canonical(value) == raw, 'HANDOFF_CANONICAL')
    return value


def process_start(pid):
    """OS identity boundary. No descendant/actor is started by this query."""
    need(type(pid) is int and pid > 1, 'HANDOFF_PID')
    result = subprocess.run(['/bin/ps', '-p', str(pid), '-o', 'lstart='],
                            stdin=subprocess.DEVNULL, capture_output=True,
                            timeout=1, check=False)
    raw = result.stdout.decode('ascii', 'strict').strip()
    need(result.returncode == 0 and 0 < len(raw) <= 64, 'HANDOFF_PID_START')
    return raw


def configured(): return (PACKAGE_ROOT / ASSET).is_file()


def _asset():
    raw = _read(PACKAGE_ROOT / ASSET, 4096)
    need(_sha(raw) == ASSET_SHA256, 'HANDOFF_EXACT_SOURCE_CATALOGUE')
    value = _json(raw)
    need(value.get('format') == 'aeris-m4801-handoff-originals' and
         value.get('version') == 2 and value.get('candidate') == CANDIDATE and
         value.get('ledgerSHA256') == LEDGER_SHA and
         value.get('slots') == list(NEW_SLOTS), 'HANDOFF_FINITE_SOURCE_ASSET')
    expected = [FIRST_BUDGET+'/metadata-ledger.lock', FIRST_ESCROW+'/lock',
                PRIOR_BUDGET+'/metadata-ledger.lock', PRIOR_ESCROW+'/lock']
    need([row['path'] for row in value['locks']] == [str(repository()/p) for p in expected],
         'HANDOFF_EXACT_FOUR_PREDECESSOR_LOCKS')
    return value, _sha(raw)


def _originals(asset):
    from .metadata_campaign import Escrow

    home = repository()
    references = asset['references']
    def pinned(name, maximum):
        ref = references[name]
        raw = _read(home / ref['path'], maximum)
        need(_sha(raw) == ref['sha256'], 'HANDOFF_PREDECESSOR_INDEX_DRIFT:' + name)
        return raw

    first_raw = pinned('m4701Originals', 131072)
    need(_sha(first_raw) == FIRST_ASSET_SHA256, 'HANDOFF_FIRST_ASSET_BINDING')
    first_asset = _json(first_raw)
    need(first_asset['candidate'] == FIRST_CANDIDATE
         and first_asset['ledgerSHA256'] == FIRST_LEDGER_SHA
         and first_asset['slots'] == list(FIRST_SLOTS)
         and first_asset['locks'] == asset['locks'][:2], 'HANDOFF_FIRST_FINITE_SOURCE_ASSET')
    refs = first_asset['originals']
    need(type(refs) is list and len(refs) == 445 and
         len({r['path'] for r in refs}) == len(refs), 'HANDOFF_ORIGINAL_CATALOGUE')
    for row in refs:
        raw = _read(home / row['path'], row['bytes'])
        need(len(raw) == row['bytes'] and _sha(raw) == row['sha256'],
             'HANDOFF_PREDECESSOR_DRIFT:' + row['path'])
    first = residual_from_first_original(_read(home / FIRST_BUDGET / 'metadata-ledger.json', 65536))
    verification = json.loads(pinned('m4801Verification', 8192))
    need(verification['candidateSHA256'] == CANDIDATE
         and verification['ledgerSHA256'] == LEDGER_SHA and verification['slot'] == 'm4801'
         and verification['terminalStatus'] == 'FAILED_STOP_NO_RETRY_NOT_ACCEPTANCE'
         and verification['status'] == 'FAILED_PRE_GUARDIAN_G1'
         and all(verification[k] is False for k in ('androidBooted','retryPerformed','sitlStarted')),
         'HANDOFF_M4801_FAILURE_PROOF')
    refs = verification['files']
    need(len(refs) == 28, 'HANDOFF_M4801_ORIGINAL_CATALOGUE')
    for path, ref in refs.items():
        raw = _read(home / path, ref['bytes'])
        need(len(raw) == ref['bytes'] and _sha(raw) == ref['sha256']
             and stat.S_IMODE((home/path).lstat().st_mode) == ref['mode'],
             'HANDOFF_M4801_ORIGINAL_DRIFT:' + path)
    for directory in (PRIOR_CASE, PRIOR_ESCROW, FIRST_REGISTRY_REL):
        original = home/directory
        actual = {str(p.relative_to(home)) for p in original.rglob('*') if p.is_file() or p.is_symlink()}
        need(actual == {p for p in refs if p.startswith(directory+'/')},
             'HANDOFF_M4801_EXACT_ORIGINAL_MEMBERSHIP')
    need(not (home/PRIOR_CASE/'guardian').exists()
         and not (home/PRIOR_CASE/'diagnostics').exists(), 'HANDOFF_M4801_PRE_GUARDIAN')
    registry, head = _read_registry(home / FIRST_REGISTRY_REL, predecessor=True)
    need(head == PRIOR_REGISTRY_HEAD and registry['binding']['assetSHA256'] == FIRST_ASSET_SHA256,
         'HANDOFF_M4801_REGISTRY_ANCHOR')
    raw = _read(home / PRIOR_BUDGET / 'metadata-ledger.json', 65536)
    model = residual_from_original(raw, first, registry, head)
    state = json.loads(raw)
    plan = _json(pinned('m4801Plan', 16384))
    original, escrow_head, count = Escrow(home / PRIOR_ESCROW, CANDIDATE, plan).read()
    need(count == verification['escrowSnapshotCount'] == 2
         and escrow_head == verification['escrowHeadSHA256']
         and original['completed'] == verification['escrowCompletedRoles'] == 0
         and original['active']['slot'] == 'm4801' and original['active']['ownerPID'] == state['rootPID']
         and original['sourceIdentity'] == state['sourceIdentity']
         and original['planSHA256'] == state['releaseEscrow']['planSHA256']
         and original['remaining'] == state['releaseEscrow']['remaining'],
         'HANDOFF_M4801_ACTIVE_ESCROW_LEDGER_JOIN')
    # Current-boot presence remains conservative refusal. No PID
    # absence alone authorizes transfer; the old kernel locks are mandatory.
    for pid in (57469, 57661, 57917, registry['binding']['supervisor']['pid'], state['rootPID']):
        if prior_boot_source(pid,home/PRIOR_BUDGET/'metadata-ledger.json',LEDGER_SHA):continue
        try: os.kill(pid, 0)
        except ProcessLookupError: pass
        else: raise ValueError('HANDOFF_OLD_PID_PRESENT_OR_REUSED')
    return model, state


def _selected(root):
    from .integrated_release import config, roles, bound_candidate
    from .control_publications import context_from_selected
    from .pipeline_contract import require_closed_contract
    root = Path(root).absolute(); plan = config(); rows = roles()
    slots = [row['slot'] for row in rows.values()]
    need(len(slots) == len(NEW_SLOTS) and set(slots) == set(NEW_SLOTS),
         'HANDOFF_EXACT_UNUSED_SLOT_CATALOGUE')
    need(plan['metadataRoot'] not in (FIRST_ESCROW, PRIOR_ESCROW),
         'HANDOFF_DISTINCT_SUCCESSOR_ESCROW')
    names = [n for n, r in rows.items() if r['slot'] == root.parent.name]
    need(len(names) == 1 and root.name == 'metadata-budget' and
         root.parent.parent == repository() / 'evidence/betarc01',
         'HANDOFF_SELECTED_BUDGET_ROOT')
    context = context_from_selected(names[0]); bound_candidate(); require_closed_contract()
    need(context.candidate not in (FIRST_CANDIDATE, CANDIDATE) and not context.source_only,
         'HANDOFF_NEW_SOURCE_C0_REQUIRED')
    return context, names[0]


def _fence_binding(fence, asset):
    need(type(fence) in (InheritedFence, SupervisorFence), 'HANDOFF_GENUINE_FENCE')
    fence.check_ingress()
    descriptor = fence.descriptor if type(fence) is InheritedFence else fence.descriptor()
    need(descriptor['locks'] == asset['locks'], 'HANDOFF_EXACT_OLD_LOCKS')
    return {'pid': descriptor['supervisorPID'],
            'start': process_start(descriptor['supervisorPID']),
            'locksSHA256': _sha(canonical(descriptor['locks']))}


def _read_registry(root, *, predecessor=False, selected_slots=None):
    root = Path(root)
    bounds = (('PREPARED.json', 8192), *REGISTRY_BOUNDS[1:]) if predecessor else REGISTRY_BOUNDS
    charge = 24576 if predecessor else REGISTRY_CHARGE
    slots = FIRST_SLOTS if predecessor else (NEW_SLOTS if selected_slots is None else selected_slots)
    need(root.is_dir() and not root.is_symlink(), 'HANDOFF_REGISTRY_REQUIRED_STOP')
    need({p.name for p in root.iterdir()} == {'lock', *(n for n, _ in bounds)},
         'HANDOFF_PARTIAL_OR_FOREIGN_REGISTRY_STOP')
    lock = root / 'lock'; need(_read(lock, 0) == b'' and lock.stat().st_nlink == 1,
                               'HANDOFF_REGISTRY_LOCK')
    previous = '0' * 64; documents = []
    common = {'phase','sequence','previousSHA256','epoch','binding'}
    fields = (common|({'residual'} if predecessor else set())|{'residualSHA256','registryChargeBytes',
                      'inventoryCutSHA256','actorAuthorityGranted','authorityRestorable','preActorFutureAVDObservation'},
              common|{'preparedSHA256'}, common|{'sealedSHA256','activationSHA256'})
    is_sha = lambda x:type(x) is str and len(x)==64 and all(c in '0123456789abcdef'for c in x)
    for index, (name, maximum) in enumerate(bounds):
        raw = _read(root / name, maximum); value = _json(raw)
        need(set(value)==fields[index] and type(value['sequence']) is int and
             is_sha(value['epoch']) and is_sha(value['previousSHA256']),
             'HANDOFF_REGISTRY_TYPED_EXACT_SCHEMA')
        binding=value['binding']
        need(type(binding) is dict and set(binding)=={'source','candidate','slots',
             'assetSHA256','supervisor','predecessorLedgerSHA256'} and
             all(is_sha(binding[k])for k in('source','candidate','assetSHA256','predecessorLedgerSHA256')) and
             binding['slots']==list(slots),'HANDOFF_REGISTRY_TYPED_BINDING')
        supervisor=binding['supervisor']
        need(type(supervisor) is dict and set(supervisor)=={'pid','start','locksSHA256'} and
             type(supervisor['pid']) is int and supervisor['pid']>1 and
             type(supervisor['start']) is str and 0<len(supervisor['start'])<=64 and
             is_sha(supervisor['locksSHA256']),'HANDOFF_REGISTRY_TYPED_SUPERVISOR')
        if index==0:
            need(type(value['registryChargeBytes']) is int and value['registryChargeBytes']==charge and
                 value['actorAuthorityGranted'] is False and value['authorityRestorable'] is False and
                 is_sha(value['residualSHA256']) and is_sha(value['inventoryCutSHA256']) and
                 (not predecessor or type(value['residual']) is dict and
                  _sha(canonical(value['residual']))==value['residualSHA256']),
                 'HANDOFF_REGISTRY_TYPED_RESIDUAL')
            absence=value['preActorFutureAVDObservation']
            if absence is not None:
                absence_keys={'format','version','path','sourceIdentity','candidateSHA256','sourceSpecPath',
                 'sourceSpecSHA256','role','slot','observedHostNs','nearestExistingAncestor','ancestorIdentity',
                 'absentComponents','currentAllocatedBytes','futureGrowthOrDiskHoldDiscountBytes','sourceOnly','actorAuthorityGranted'}
                need(type(absence) is dict and set(absence)==absence_keys and absence.get('format')=='aeris-source-selected-future-avd-absence' and
                     type(absence.get('version')) is int and absence['version']==1 and
                     absence.get('sourceIdentity')==binding['source'] and absence.get('candidateSHA256')==binding['candidate'] and
                     absence.get('role')=='fresh-install' and absence.get('slot')==slots[0] and
                     absence.get('actorAuthorityGranted') is False and type(absence.get('sourceOnly')) is bool and
                     type(absence.get('currentAllocatedBytes')) is int and absence['currentAllocatedBytes']==0 and
                     type(absence.get('futureGrowthOrDiskHoldDiscountBytes')) is int and absence['futureGrowthOrDiskHoldDiscountBytes']==0,
                     'HANDOFF_REGISTRY_TYPED_FUTURE_ABSENCE')
                need(type(absence['path']) is str and Path(absence['path']).is_absolute() and '..'not in Path(absence['path']).parts and
                     type(absence['sourceSpecPath']) is str and not Path(absence['sourceSpecPath']).is_absolute() and '..'not in Path(absence['sourceSpecPath']).parts and
                     is_sha(absence['sourceSpecSHA256']) and type(absence['observedHostNs']) is int and absence['observedHostNs']>0 and
                     type(absence['ancestorIdentity']) is list and len(absence['ancestorIdentity'])==6 and all(type(n)is int and n>=0 for n in absence['ancestorIdentity']) and
                     stat.S_ISDIR(absence['ancestorIdentity'][2]) and type(absence['absentComponents']) is list and
                     1<=len(absence['absentComponents'])<=32 and all(type(n)is str and n not in('','.','..')and Path(n).name==n for n in absence['absentComponents']) and
                     list(Path(absence['path']).parts[-len(absence['absentComponents']):])==absence['absentComponents'] and
                     str(Path(*Path(absence['path']).parts[:-len(absence['absentComponents'])]))==absence['nearestExistingAncestor'],
                     'HANDOFF_REGISTRY_TYPED_ABSENCE_ORIGINAL_IDENTITY')
        else:
            need(is_sha(value['preparedSHA256']if index==1 else value['sealedSHA256']) and
                 (index==1 or is_sha(value['activationSHA256'])),'HANDOFF_REGISTRY_TYPED_PHASE_REFERENCE')
        need((root / name).stat().st_nlink == 1 and
             (root / name).stat().st_blocks * 512 <= maximum,
             'HANDOFF_REGISTRY_PHYSICAL')
        need(value.get('phase') == name[:-5] and value.get('sequence') == index and
             value.get('previousSHA256') == previous, 'HANDOFF_REGISTRY_CHAIN')
        documents.append(value); previous = _sha(raw)
    prepared, sealed, committed = documents
    for value in (sealed, committed):
        need(value['epoch'] == prepared['epoch'] and value['binding'] == prepared['binding'],
             'HANDOFF_REGISTRY_EPOCH_BINDING')
    need(sealed['preparedSHA256'] == _sha(_read(root / 'PREPARED.json', bounds[0][1])) and
         committed['sealedSHA256'] == _sha(_read(root / 'SEALED.json', 4096)),
         'HANDOFF_REGISTRY_PHASE_REFERENCE')
    return prepared, previous


def _binding(context, asset_sha, fence_binding):
    return {'source': context.source, 'candidate': context.candidate,
            'slots': list(NEW_SLOTS), 'assetSHA256': asset_sha,
            'supervisor': fence_binding, 'predecessorLedgerSHA256': LEDGER_SHA}


def _verified_normal_prefix(context,role,root,prepared,head):
    from .metadata_campaign import verify_completed_prefix
    prefix=verify_completed_prefix(role,context.candidate)
    need(prefix['completed']==list(context.roles).index((role,Path(root).parent.name)) and
         prefix['completed']>0,'HANDOFF_EXACT_NORMAL_SUCCESSOR_ROLE')
    first=repository()/'evidence/betarc01'/NEW_SLOTS[0]/'metadata-budget/metadata-ledger.json'
    _normal_first_ledger_anchor(first,context,prepared,head)
    return prefix


def _normal_first_ledger_anchor(first,context,prepared,head):
    """Immutable first-ledger anchor, after existing normal-prefix verification."""
    from .metadata_budget import encoded
    raw=_read(first,65536);local=json.loads(raw)
    need(encoded(local)==raw and local.get('phase')=='CLOSED' and local.get('closed') is True and
         local.get('sourceIdentity')==context.source and
         local.get('releaseEscrow',{}).get('release')==context.candidate,
         'HANDOFF_NORMAL_FIRST_ORIGINAL_LEDGER')
    lineage=local.get('handoffLineage')
    need(type(lineage) is dict and type(lineage.get('version')) is int and lineage['version']==2 and
         lineage.get('registrySHA256')==head and lineage.get('epoch')==prepared['epoch'] and
         lineage.get('predecessorLedgerSHA256')==LEDGER_SHA and
         lineage.get('priorRegistrySHA256')==PRIOR_REGISTRY_HEAD and
         lineage.get('priorLedgerSHA256')==FIRST_LEDGER_SHA and
         lineage.get('quarantine')==QUARANTINE,
         'HANDOFF_NORMAL_IMMUTABLE_FIRST_LEDGER_HEAD_ANCHOR')
    return local


def _verify(root, fence):
    context, role = _selected(root); asset, asset_sha = _asset()
    model, old = _originals(asset); supervisor = _fence_binding(fence, asset)
    prepared, head = _read_registry(repository() / REGISTRY_REL)
    absence=prepared['preActorFutureAVDObservation']
    from .integrated_release import config
    expected_avd=str(repository()/config()['profileHome']/'avd/aeris-beta-m1.avd')
    need(type(absence) is dict and absence['sourceOnly'] is False and absence.get('path')==expected_avd,
         'HANDOFF_INITIAL_GENUINE_FUTURE_ABSENCE_RECORD')
    expected = _binding(context, asset_sha, supervisor)
    prefix = None
    if role == 'fresh-install':
        # A complete-looking file set after an uncertain final fsync cannot
        # activate. Only the supervisor that returned from every publication
        # barrier may pass this nondurable one-use-session secret to its child.
        token = os.environ.get(ACTIVATION_ENV)
        committed = _json(_read(repository()/REGISTRY_REL/'COMMITTED.json',4096))
        need(type(token) is str and len(token) == 64 and
             _sha(token.encode()) == committed.get('activationSHA256'),
             'HANDOFF_UNCERTAIN_OR_UNACTIVATED_INITIAL_COMMIT_STOP')
    else:
        # Each of the21 explicit supervisors is a new process. The immutable
        # transfer is lineage, while the existing normal escrow proves order.
        prefix = _verified_normal_prefix(context,role,root,prepared,head)
        expected['supervisor'] = prepared['binding']['supervisor']
    need(prepared['binding'] == expected and
         prepared['residualSHA256'] == _sha(canonical(model)) and
         prepared['registryChargeBytes'] == REGISTRY_CHARGE,
         'HANDOFF_SOURCE_C0_HEAD_OR_SUPERVISOR_DRIFT')
    return context, role, model, old, prepared, head, prefix


class _Permit:
    def __init__(self, issuer, root, fence):
        need(issuer is _ISSUER, 'HANDOFF_PRIVATE_ISSUER')
        self.root = Path(root).absolute(); self.fence = fence
        self.pid = os.getpid(); self.thread = threading.get_ident()
        self.start = process_start(self.pid); self.seeded = False
        context, role, model, old, prepared, head, _ = _verify(self.root, fence)
        self.source = context.source; self.candidate = context.candidate
        self.role = role; self.epoch = prepared['epoch']; self.head = head
        self.model = model; self.old = old
        _PERMITS[id(self)] = self

    def check(self, *, ingress=True):
        need(_PERMITS.get(id(self)) is self and self.pid == os.getpid() and
             type(self.start) is str and bool(self.start),
             'HANDOFF_CURRENT_PROCESS_PERMIT')
        if ingress: self.fence.check_ingress()
        else: self.fence.check_drain()
        prepared, head = _read_registry(repository() / REGISTRY_REL)
        need(head == self.head and prepared['epoch'] == self.epoch and
             prepared['binding']['source'] == self.source and
             prepared['binding']['candidate'] == self.candidate,
             'HANDOFF_CURRENT_HEAD')
        return self

    def owner_state(self):
        self.check()
        return _funding_projection(self.model)

    def revalidate_cold(self):
        # Full selected source/C0 compilation was completed before the bounded
        # entry publication. Here re-read only the finite immutable predecessor
        # originals and registry/fence; Budget separately checks its held source
        # epoch around the genuine cold Inventory cut and before admission.
        self.check()
        asset, _ = _asset(); model, old = _originals(asset)
        need(model == self.model and old == self.old,
             'HANDOFF_DRIFT_BEFORE_COLD_CLAIM')
        return self

    def seed_ledger(self, budget, value, escrow):
        self.check()
        from .metadata_budget import MetadataBudget
        need(type(budget) is MetadataBudget and budget.handoff is self and
             budget.root == self.root and budget.fence is self.fence and
             value['sourceIdentity'] == self.source and escrow['release'] == self.candidate,
             'HANDOFF_EXACT_BUDGET_SOURCE')
        need(not self.seeded, 'HANDOFF_SEED_ONCE')
        self.seeded = True
        # Every later role carries immutable cost/quarantine provenance; role
        # counters keep their existing case-local meanings and normal commits.
        value['handoffLineage'] = {'version': 2, 'epoch': self.epoch,
            'registrySHA256': self.head, 'predecessorLedgerSHA256': LEDGER_SHA,
            'priorRegistrySHA256': PRIOR_REGISTRY_HEAD, 'priorLedgerSHA256': FIRST_LEDGER_SHA,
            'quarantine': copy.deepcopy(self.model['quarantine']),
            'oldSpentRegularBytes': sum(self.model['spentByOwner'].values()),
            'oldSpentEmergencyBytes': self.model['emergencySpent'],
            'registrySpentCampaignBytes': REGISTRY_CHARGE,
            'oldWrites': self.model['writes'], 'oldFailureRecords': self.model['failureRecords']}
        need(len(canonical(value['handoffLineage'])) <= LINEAGE_MAX_BYTES,
             'HANDOFF_COMPACT_LINEAGE_BOUND')
        if self.role != 'fresh-install': return False
        owner = self.owner_state()
        for key in ('remaining', 'normalReserve', 'normalCleanupReserve',
                    'closureRemaining', 'closingOwners'):
            value[key] = copy.deepcopy(owner[key])
        for key in ('normalLogicalRemaining', 'counters', 'failureRecords', 'writes',
                    'fileHighWater'):
            value[key] = copy.deepcopy(self.old[key])
        # Historical unresolved producer can never enroll a new PID or spend.
        value['inFlight'] = {}; value['leaseActors'] = {}
        need(value['campaignPriorExportBytes'] == self.old.get('campaignPriorExportBytes', 0),
             'HANDOFF_EXPORT_HIGHWATER')
        return True


def attach_handoff_epoch(root):
    """Before constructor namespace IO. Missing/restarted context always STOP."""
    from .polygon_admission import metadata_writer
    return metadata_writer(root)

def _original_attach_handoff_epoch(root):
    need(configured(), 'HANDOFF_SOURCE_ASSET_REQUIRED_STOP')
    root = Path(root).absolute()
    existing = _ROOTS.get(str(root))
    if existing is not None:
        existing.check(); return existing.fence, existing
    fence = InheritedFence.from_environment()
    # Descriptor FDs are process-owned and shared by all Budget attachments.
    # A failed attachment must never close another holder's inherited OFDs.
    permit = _Permit(_ISSUER, root, fence); _ROOTS[str(root)] = permit
    return fence, permit


def require_permit(value, root):
    from .polygon_admission import metadata_writer
    _, expected = metadata_writer(root)
    need(value is expected and value.root == Path(root).absolute(),
         'HANDOFF_GENUINE_ROOT_PERMIT')
    return value.check()


def registry_obligations(root=REGISTRY_REL):
    from .resource_model import Obligation
    return tuple(Obligation('handoff-registry:' + name, 'metadata', maximum,
                            root + '/' + name, 'handoff-registry')
                 for name, maximum in (*REGISTRY_BOUNDS, ('lock', 4096)))


def funding_owner(permit): return require_permit(permit, permit.root).owner_state()


def source_projection_owner():
    """Pure verified-original DATA. No fence, lineage credit or actor permit."""
    asset, _ = _asset(); model, _ = _originals(asset)
    return _funding_projection(model)


def _funding_projection(model):
    remaining = dict(model['general'])
    remaining['campaign'] -= REGISTRY_CHARGE
    return {'remaining': remaining, 'normalReserve': dict(model['normalPurposeHolds']),
            'normalCleanupReserve': dict(model['cleanupPurposeHolds']),
            'inFlight': copy.deepcopy(model['quarantine']),
            'closureRemaining': model['emergencyRemaining'],
            'closingOwners': dict(model['closingSubcaps']), 'phase': 'LIVE'}


def observe_supervisor_prefix(root, role, fence):
    """Verify the successor prefix with the supervisor's own kernel fence."""
    need(type(fence) is SupervisorFence, 'HANDOFF_SUPERVISOR_OBSERVATION_FENCE')
    need(role != 'fresh-install', 'HANDOFF_SUPERVISOR_SUCCESSOR_ONLY')
    _, verified_role, model, _, _, head, prefix = _verify(root, fence)
    need(verified_role == role and prefix is not None, 'HANDOFF_SUPERVISOR_OBSERVATION_ROLE')
    return _funding_projection(model), (head, prefix['stateSHA256'])


def supervisor_spawn_kwargs(fence, environment=None, *, root):
    """Forward initial activation only after this supervisor's successful fsyncs.

    Later roles use the same fence propagation after explicit normal-prefix
    revalidation; the immutable initial activation is never reused on restart.
    """
    need(type(fence) is SupervisorFence, 'HANDOFF_SUPERVISOR_SPAWN')
    context, role = _selected(root)
    prepared, head = _read_registry(repository()/REGISTRY_REL)
    asset, asset_sha = _asset(); model, _ = _originals(asset)
    binding = _fence_binding(fence, asset); key = (os.getpid(), head)
    once=(os.getpid(),context.source,context.candidate,role,head)
    need(once not in _SPAWNED,'HANDOFF_ONE_EXPLICIT_SUPERVISOR_SPAWN_NO_RETRY')
    expected = _binding(context,asset_sha,binding)
    if role == 'fresh-install':
        need(prepared['binding'] == expected and key in _ACTIVATIONS,
             'HANDOFF_INITIAL_SUPERVISOR_NOT_ACTIVATED')
    else:
        _verified_normal_prefix(context,role,root,prepared,head)
        expected['supervisor'] = prepared['binding']['supervisor']
        need(prepared['binding'] == expected and
             prepared['residualSHA256'] == _sha(canonical(model)),
             'HANDOFF_NORMAL_SUPERVISOR_SOURCE_C0_ORIGINALS')
    result = fence.spawn_kwargs(environment)
    result['env'].pop(ACTIVATION_ENV,None)
    if role == 'fresh-install': result['env'][ACTIVATION_ENV] = _ACTIVATIONS.pop(key)
    _SPAWNED.add(once)
    return result


def publish_registry(fence, inventory):
    """Explicit single-use cold transition, after a real C0 and source checks.

    Any interrupted attempt leaves an incomplete root and refuses every retry.
    No actor start, Budget construction, old mutation, unlock or receipt reuse.
    """
    from .inventory import Inventory,FreshAVDAbsenceProof
    from .metadata_campaign import _read_cut
    need(type(fence) is SupervisorFence and type(inventory) is Inventory,
         'HANDOFF_REAL_SUPERVISOR_AND_INVENTORY')
    absence=inventory.freshAVDAbsence
    need(type(absence) is FreshAVDAbsenceProof and not absence.source_only,
         'HANDOFF_REAL_CURRENT_C0_FUTURE_AVD_ABSENCE')
    absence.check()
    root = inventory.evidence / 'metadata-budget'
    context, role = _selected(root); need(role == 'fresh-install', 'HANDOFF_FIRST_ROLE_ONLY')
    asset, asset_sha = _asset(); model, old = _originals(asset)
    supervisor = _fence_binding(fence, asset)
    for slot in NEW_SLOTS:
        path = repository() / 'evidence/betarc01' / slot
        # The entry evidence root may contain the original preactor baseline,
        # but not an admitted ledger, ownership lock or other role namespace.
        if path == inventory.evidence:
            need(not (path / 'metadata-budget').exists(), 'HANDOFF_UNUSED_FIRST_BUDGET')
        else: need(not path.exists() and not path.is_symlink(), 'HANDOFF_UNUSED_SLOTS')
    # Full source-bound Inventory/catalogue/model, not a caller admitted flag.
    owner = _funding_projection(model)
    cut = _read_cut(inventory, role, handoff_owner=owner,
                    registry_future=REGISTRY_CHARGE)
    need(cut['admitted'], 'HANDOFF_PREPARE_FULL_CUT_REFUSED')
    result, activation = _publish_registry_files(repository()/REGISTRY_REL,
        _binding(context,asset_sha,supervisor),model,cut['filesystemCut'].identity,
        fence,lambda:(_originals(asset),absence.check()),absence.as_dict())
    _ACTIVATIONS[(os.getpid(),result['registrySHA256'])] = activation
    return result


def _publish_registry_files(destination,binding,model,inventory_identity,fence,revalidate,future_avd_observation=None,*,selected_slots=None):
    """Actual bounded IO component. Its returned DATA never issues a permit."""
    destination = Path(destination)
    need(not destination.exists() and not destination.is_symlink(),
         'HANDOFF_NO_REPLAY_OR_RESTART')
    from .metadata_campaign import _write_new_checked, disk_guard
    disk_guard(destination.parent, REGISTRY_CHARGE)
    destination.mkdir()  # no exist_ok: two contenders cannot both prepare
    lock = os.open(destination / 'lock', os.O_RDWR | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        epoch = _sha(canonical({'binding': binding, 'inventory': inventory_identity}))
        previous = '0' * 64; hashes = []; activation = secrets.token_hex(32)
        for index, (name, maximum) in enumerate(REGISTRY_BOUNDS):
            fence.check_ingress(); revalidate()
            value = {'phase': name[:-5], 'sequence': index, 'previousSHA256': previous,
                     'epoch': epoch, 'binding': binding}
            if index == 0:
                value.update(residualSHA256=_sha(canonical(model)),
                             registryChargeBytes=REGISTRY_CHARGE,
                             inventoryCutSHA256=inventory_identity,
                             preActorFutureAVDObservation=future_avd_observation,
                             actorAuthorityGranted=False, authorityRestorable=False)
            elif index == 1: value['preparedSHA256'] = hashes[0]
            else:
                value['sealedSHA256'] = hashes[1]
                value['activationSHA256'] = _sha(activation.encode())
            raw = canonical(value); need(len(raw) <= maximum, 'HANDOFF_PHASE_BOUND')
            _write_new_checked(destination / name, raw, maximum)
            directory = os.open(destination, os.O_RDONLY | os.O_DIRECTORY)
            try: os.fsync(directory)
            finally: os.close(directory)
            previous = _sha(raw); hashes.append(previous)
        directory = os.open(destination.parent, os.O_RDONLY | os.O_DIRECTORY)
        try: os.fsync(directory)
        finally: os.close(directory)
        _read_registry(destination,selected_slots=selected_slots)
        return {'format': 'aeris-handoff-publication-data', 'version': 1,
                'epoch': epoch, 'registrySHA256': previous,
                'chargedCampaignBytes': REGISTRY_CHARGE,
                'actorAuthorityGranted': False, 'authorityRestorable': False}, activation
    finally: os.close(lock)

from polygon_capsule import prior_boot_source
