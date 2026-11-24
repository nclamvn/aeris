"""Candidate storage is separate from the native package it inherits."""

from pathlib import Path


def selected_candidate(path, digest):
    from . import product_runtime
    return runtime_candidate(path, digest, product_runtime.__loader__)


def archive_identity():
    from polygon_capsule import need
    from . import product_runtime
    loader = product_runtime.__loader__
    suffix = '!/aeris_runtime/product_runtime.py'
    origin = getattr(loader, 'path', '')
    need(origin.endswith(suffix), 'SELECTED_RUNTIME_ARCHIVE_ORIGIN')
    return Path(origin.removesuffix(suffix))


def runtime_candidate(path, digest, loader):
    from polygon_capsule import BASE, load, need
    from polygon_capsule import load_base
    from .paths import repository

    archive = Path(path).absolute()
    base = repository() / 'evidence/nativejournal17/candidates' / BASE
    prefix = str(archive) + '!/aeris_runtime/'
    need(getattr(loader, 'path', '') == prefix + 'product_runtime.py',
         'WORKBENCH_EXECUTED_ARCHIVE_ORIGIN')
    import sys
    frozen = load_base(base, linux_ap=sys.platform == 'linux')
    seal, source, _, _ = load(archive, digest, base, frozen)
    need(loader.source == source
         and loader.get_data(loader.path) == source['aeris_runtime/product_runtime.py'],
         'WORKBENCH_EXECUTED_ARCHIVE_BYTES')
    manifest = dict(frozen)
    manifest['sourceSHA256'] = {**frozen['sourceSHA256'], **{
        name: pin for name, pin in seal['resolved'].items() if name.startswith('aeris_runtime/')}}
    manifest['candidateCapsule'] = {'sha256': digest, 'baseSHA256': BASE, 'apkSHA256': seal['apk']}
    return base, manifest, source['emulator-spec.json']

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
    from .failed_owner import fence_contract
    locks = fence_contract()['locks']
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

def validate_driver_argv(resolved,argv,archive,selected_sha):
 from aeris_runtime.paths import repository
 from .polygon_admission import require as need
 need(type(argv)is list and argv and all(type(v)is str for v in argv)and argv[0]==str(resolved['path']),'EXACT_DRIVER_ARGV')
 # These identities have exactly one value, before the real driver parser runs.
 from aeris_runtime.release_plan_h13 import role,plan
 planned=role(resolved['role']);expected={}
 if resolved['driver']=='sdk':expected['--role']=resolved['role']
 if resolved['driver']=='native':expected.update({'--slot':planned['slot'],'--run':planned['run']})
 if resolved['driver']in('maintenance','owner'):expected.update({'--campaign-slot':planned['slot'],'--run':planned['run']})
 if resolved['driver']=='owner':expected.update({'--seconds':str(planned['seconds']),'--remaining-generations':str(planned['remainingGenerations']),'--scenario':str(repository()/plan()['sourceScenario'])})
 keys=('--candidate','--candidate-sha','--spec',*expected);found={key:[]for key in keys}
 for at,value in enumerate(argv[1:],1):
  key=value.split('=',1)[0]
  if key in found:
   need(value==key and at+1<len(argv)and not argv[at+1].startswith('--'),'IDENTITY_ARGV_SHAPE');found[key].append(argv[at+1])
 need(all(len(found[key])==1 for key in keys),'EXACT_SINGLE_IDENTITY_AND_SPEC')
 need(all(found[key][0]==value for key,value in expected.items()),'DECLARED_ROLE_ARGUMENTS_MISMATCH')
 from aeris_runtime.paths import repository
 from aeris_runtime.integrated_release import config
 repo=repository();candidate=Path(found['--candidate'][0]).absolute();digest=found['--candidate-sha'][0]
 need(len(digest)==64 and all(c in'0123456789abcdef'for c in digest)and candidate==Path(archive).absolute()==archive_identity() and digest==selected_sha,'EXACT_CANDIDATE_ARGV_SCOPE')
 need(Path(found['--spec'][0]).absolute()==repo/config()['profileSpec'],'EXACT_SELECTED_SPEC_ARGV')
 return found

"""Resolve the six driver entrypoints and prove the preceding normal close."""

from importlib import import_module


def driver_ingress(role, archive, digest, argv, *, require_writer=False):
    return _prepare_driver(role, archive, digest, argv, require_writer)[0]


def _prepare_driver(role, archive, digest, argv, require_writer):
    from .integrated_release import config, roles
    from .paths import repository
    from .polygon_admission import require, require_role

    require_role(role)
    base, manifest, raw_spec = selected_candidate(archive, digest)
    repo = repository()
    chosen = roles()[role]
    loader = import_module('planning.betasimrc02.runtime-betasim25-repair02.driver_loader')
    readers = import_module('planning.betasimrc02.runtime-betasim25-repair02.reader_contract')
    graph = manifest['productInputClosure']
    loader.verify_helpers(graph, repo, Path(loader.__file__).parent.relative_to(repo))
    table = {kind: (module, relative) for kind, module, relative in loader.DRIVERS}
    module, relative = table[chosen['driver']]
    if chosen['driver'] == 'forensic':
        module = readers.__package__ + '.fresh'
        relative = str(Path(readers.__file__).relative_to(repo).with_name('fresh.py'))
    path = repo / relative
    original = loader.original(path, graph, repo)
    spec = loader.namespace_chain(module, repo)
    require(spec.name == module and Path(spec.origin) == path and Path(spec.loader.path) == path,
            'DRIVER_EXACT_SOURCE_ORIGIN')
    program = driver_program(original, chosen['driver'])
    code = compile(program, str(path), 'exec', dont_inherit=True)
    identities = validate_driver_argv({'path': path, 'role': role, 'driver': chosen['driver']},
                                      argv, archive, digest)
    spec_path = repo / config()['profileSpec']
    require(spec_path.read_bytes() == raw_spec and identities['--spec'] == [str(spec_path)],
            'DRIVER_PROFILE_ORIGINAL')
    if require_writer:
        from .release_plan_h13 import require_execution

        authorization = [argv[i + 1] for i, value in enumerate(argv[:-1])
                         if value == '--execute-authorization']
        authorization_sha = [argv[i + 1] for i, value in enumerate(argv[:-1])
                             if value == '--execute-authorization-sha']
        if chosen['driver'] in ('forensic', 'sdk'):
            require(len(authorization) == len(authorization_sha) == 1, 'DRIVER_EXACT_AUTHORIZATION')
            ref, ref_sha = authorization[0], authorization_sha[0]
        else:
            require(not authorization and not authorization_sha, 'DRIVER_AUTHORIZATION_CHANNEL')
            ref, ref_sha = os.environ.get('AERIS_H13_EXECUTION_AUTH'), os.environ.get('AERIS_H13_EXECUTION_SHA')
        require_execution(role, digest, ref, ref_sha)
        current_predecessor(role)
    return {'candidateSHA256': digest, 'apkSHA256': manifest['native']['APK_SHA256'],
            'basePath': str(base), 'role': role, 'slot': chosen['slot'],
            'sourceSHA256': sha_source(original), 'programSHA256': sha_source(program), 'sourcePath': relative,
            'argvSHA256': sha_source(json.dumps(argv, separators=(',', ':')).encode()),
            'actorStarted': False}, code, spec


def sha_source(raw):
    import hashlib

    return hashlib.sha256(raw).hexdigest()


def verified_next(escrow, role, candidate, source):
    """Prove the exact successor using original closed ledgers and exited PIDs."""
    from .metadata_campaign import _read_fixed
    from .metadata_budget import LEDGER
    from .polygon_admission import ROLES, exact_next, require

    require(role in ROLES and escrow.release == candidate, 'CHAIN_CANDIDATE_ROLE')
    if escrow.root.exists():
        state, head, _ = escrow.read()
        require(state is not None and state['active'] is None and state['sourceIdentity'] == source,
                'CHAIN_UNCLEAN_OR_FOREIGN_ESCROW')
        count = escrow.verify_closed_versions(state)
        for row in state['history']:
            path = escrow.root.parent / row['slot'] / 'metadata-budget/metadata-ledger.json'
            closed = json.loads(_read_fixed(path, LEDGER // 2, 'PREFIX_LOCAL'))
            require(closed['mockOnly'] is escrow.mock and type(closed['rootPID']) is int
                    and closed['rootPID'] > 1, 'CHAIN_CLOSED_WRITER_PID')
            try:
                os.kill(closed['rootPID'], 0)
            except ProcessLookupError:
                continue
            raise ValueError('POLYGON_CHAIN_PREDECESSOR_PROCESS_STILL_PRESENT')
    else:
        require(not escrow.root.is_symlink(), 'CHAIN_ESCROW_ALIAS')
        count, head = 0, '0' * 64
    exact_next(role, count)
    return {'role': role, 'completed': count, 'candidateSHA256': candidate, 'sourceIdentity': source,
            'escrowSHA256': head, 'authorityRestorable': False}


def current_predecessor(role):
    from .integrated_release import config, metadata_root
    from .metadata_campaign import Escrow
    from .polygon_admission import current

    selection = current()
    return verified_next(Escrow(metadata_root(), selection.candidate, config()),
                         role, selection.candidate, selection.source)


def driver_manifest(archive, digest):
    return selected_candidate(archive, digest)[1]


def driver_module_origins(archive):
    """Check the executing Python package including the ZIP-selected modules."""
    from .polygon_admission import current

    return selected_module_origins(archive, current().candidate)


def selected_module_origins(archive, digest):
    from . import product_runtime
    from .dependencies import loaded_leaf_origins
    from .polygon_admission import require

    base, manifest, _ = selected_candidate(archive, digest)
    overlay = product_runtime.__loader__.source
    receipt = {}
    for name, module in tuple(sys.modules.items()):
        if name != 'aeris_runtime' and not name.startswith('aeris_runtime.'):
            continue
        origin = getattr(module, '__file__', None)
        require(type(origin) is str, 'DRIVER_ORIGIN_REQUIRED')
        loader = getattr(module, '__loader__', None)
        if origin.startswith(str(archive) + '!/'):
            relative = origin.split('!/', 1)[1]
            require(getattr(loader, 'source', None) is overlay and loader.get_data(origin) == overlay[relative],
                    'DRIVER_ZIP_MODULE_ORIGIN')
        else:
            path = Path(origin)
            require(path.is_relative_to(base / 'source') and path.resolve() == path, 'DRIVER_BASE_MODULE_ORIGIN')
            relative = path.relative_to(base / 'source').as_posix()
            require(relative not in overlay and sha_source(path.read_bytes()) == manifest['sourceSHA256'][relative],
                    'DRIVER_BASE_MODULE_PIN')
        receipt[name] = relative
    receipt['_explicitPinnedLeafModules'] = loaded_leaf_origins()
    return receipt


def driver_preview(archive, digest, evidence, planning, spec, *, seconds=180, path_only=False):
    from .integrated_release import config
    from .paths import repository
    from .polygon_admission import current, require
    from .preview10 import preview

    base, _, raw_spec = selected_candidate(archive, digest)
    require(digest == current().candidate and Path(spec).absolute() == repository() / config()['profileSpec']
            and Path(spec).read_bytes() == raw_spec, 'DRIVER_PREVIEW_IDENTITY')
    require(os.environ.get('AERIS_CANDIDATE_ARCHIVE') == str(archive)
            and os.environ.get('AERIS_CANDIDATE_DIR') == str(base)
            and os.environ.get('AERIS_CANDIDATE_SHA256') == digest, 'DRIVER_BOUND_PATHS')
    report = preview(base, digest, evidence, planning, spec, validate_candidate=False,
                     seconds=seconds, path_only=path_only)
    if path_only:
        return {**report, 'candidateZIP': str(archive), 'artifactCandidateDirectory': str(base)}
    CAP = 40 * 2**20 + 404 * 1024

    report['artifactAdmitted'] = report['artifactAdmitted'] and (
        report['artifactUnionBytes'] + current().artifactAllocation <= CAP)
    return report


def driver_program(raw, driver):
    """Keep each retained driver's checks and bind its input reads to the ZIP."""
    from .polygon_admission import require

    def edit(before, after):
        nonlocal raw
        before = before.encode()
        require(raw.count(before) == 1, 'DRIVER_EXACT_SOURCE_REWRITE:' + before.decode())
        raw = raw.replace(before, after.encode(), 1)

    if driver in ('forensic', 'sdk'):
        edit('from aeris_runtime.candidate import load, sha' if driver == 'forensic' else
             'from aeris_runtime.candidate import load,sha', 'from aeris_runtime.candidate import sha')
        edit('from aeris_runtime.entry import module_origin_receipt',
             'from aeris_runtime.runtime_zip import driver_manifest as load, driver_module_origins as module_origin_receipt')
    else:
        edit('from aeris_runtime.candidate import load',
             'from aeris_runtime.runtime_zip import driver_manifest as load')
        edit('from aeris_runtime.entry import module_origin_receipt',
             'from aeris_runtime.runtime_zip import driver_module_origins as module_origin_receipt')
    edit('from aeris_runtime.preview10 import preview',
         'from aeris_runtime.runtime_zip import driver_preview as preview')
    if driver == 'forensic':
        edit('from .bootstrap.guarded_transport import run_owned, verify_selected_receiver',
             'from aeris_runtime.fresh_transport import run_owned, verify_selected_receiver')
        edit('from .reader_contract import rehearse', 'from aeris_runtime.avd_gate import rehearse')
        # Preview already validates this spec from the active ZIP, before any slot write.
        edit("need(g['pins'].get(str(spec.relative_to(R))) == sha(spec), 'HELD_SPEC')",
             "need(spec.read_bytes()==__import__('aeris_runtime.runtime_zip',fromlist=['selected_candidate']).selected_candidate(c,a.candidate_sha)[2], 'HELD_SPEC')")
        edit('SimpleNamespace(repo=R, manifest=m, spec_path=spec,',
             'SimpleNamespace(repo=R, manifest=m, spec_path=spec, candidate=candidate_base(), candidate_archive=c, digest=a.candidate_sha, root=scope,')
        edit('    spec_raw = spec.read_bytes()', '''    from aeris_runtime.runtime_zip import selected_candidate
    def candidate_base():
        return selected_candidate(c,a.candidate_sha)[0]
    spec_raw = spec.read_bytes()''')
        edit('specSHA256=hashlib.sha256(spec_raw).hexdigest(), spec=json.loads(spec_raw)',
             'specSHA256=hashlib.sha256(spec_raw).hexdigest(), spec=json.loads(spec_raw), spec_raw=spec_raw')
    if driver in ('native', 'owner'):
        edit("str(CANDIDATE/'candidate.json')", "str(owner.candidate/'candidate.json')")
    if driver == 'sdk':
        edit("need(held.get(str(spec.relative_to(R)))==sha(spec),'HELD_SPEC')",
             "need(spec.read_bytes()==__import__('aeris_runtime.runtime_zip',fromlist=['selected_candidate']).selected_candidate(c,a.candidate_sha)[2],'HELD_SPEC')")
    if driver == 'forensic':
        edit("    scope.mkdir(exist_ok=False)", "    scope.mkdir(exist_ok=False)\n    from aeris_runtime.polygon_admission import require_execution_scope\n    require_execution_scope('fresh-install', a.candidate_sha).transfer.namespace.record_directory('slot', scope)")
    source_driver_edits(edit, driver)
    return raw


def dispatch_driver(role, archive, digest, argv):
    from .polygon_admission import require, require_execution_scope

    permit = require_execution_scope(role, digest)
    _, code, spec = _prepare_driver(role, archive, digest, argv, True)
    require(not getattr(permit, 'driverDispatched', False), 'DRIVER_ONE_DISPATCH_PER_PERMIT')
    permit.driverDispatched = True
    if role == 'fresh-install':
        provision_selected_profile(archive, digest)
    execute_driver_program(code, spec, argv)


"""Recover only the next role's writer from the original closed escrow."""

class ContinuationPermit(GuardianPermit):
    """The new root's authority ends with its own six-lock supervisor."""

    def __init__(self, *args, owner, proof, reread):
        super().__init__(*args)
        self.owner = owner
        self.proof = proof
        self.reread = reread
        self.seeded = False

    def owner_state(self):
        self.check()
        return json.loads(json.dumps(self.owner))

    def revalidate_cold(self):
        from .polygon_admission import require

        self.check()
        require(current_predecessor(self.role) == self.proof and self.reread(),
                'CONTINUATION_ORIGINALS_CHANGED')

    def seed_ledger(self, budget, value, escrow):
        from .metadata_budget import MetadataBudget
        from .polygon_admission import require

        self.check()
        require(type(budget) is MetadataBudget and budget.handoff is self
                and budget.root == self.root and not self.seeded
                and value['sourceIdentity'] == self.selection.source
                and escrow['release'] == self.selection.candidate, 'CONTINUATION_EXACT_LEDGER')
        value['handoffLineage'] = dict(self.lineage)
        self.seeded = True
        # The normal escrow funds this role. Only the immutable quarantine is
        # carried forward, so the failed producer's counters are not restored.
        return False


def continue_writer(role, base, ledger_raw, predecessor, policy, reread, preflight, consumer):
    from . import polygon_admission as scope
    from .candidate import allocated_artifact_union
    from launcher import current_artifact_union as allocated_artifact_union
    from .handoff_registry import REGISTRY_CHARGE, _read_registry
    from .integrated_release import config, metadata_root, roles
    from .inventory import Inventory, observe_avd_baseline
    from .metadata_campaign import Escrow, _read_cut
    from .monitor import host_power
    from .paths import repository
    from .policy import case_budget
    from .startup_budget import assess
    from .resource_model import project_funding
    import shutil

    current = scope.current()
    scope.require(callable(consumer) and callable(preflight) and role != scope.ROLES[0],
                  'CONTINUATION_WRITER_CONSUMER_REQUIRED')
    scope.require(policy.DIAGNOSTIC_AUTHORIZED is True, 'DIAGNOSTIC_GRANT_NOT_ACTIVATED')
    proof = current_predecessor(role)
    repo = repository()
    root = repo / 'evidence/betarc01' / roles()[role]['slot']
    scope.require(not root.exists() and not root.is_symlink(), 'CONTINUATION_NO_RETRY_SLOT')
    registry = repo / scope.REGISTRY
    prepared, head = _read_registry(registry, selected_slots=scope.registry_slots(role))
    binding = prepared['binding']
    original, lineage = scope.cold_owner(ledger_raw, predecessor, REGISTRY_CHARGE)
    scope.require(binding['candidate'] == current.candidate and binding['source'] == current.source
                  and binding['assetSHA256'] == current.source_pins
                  and binding['predecessorLedgerSHA256'] == lineage['ledgerSHA256'],
                  'CONTINUATION_REGISTRY_BINDING')
    lineage['registrySHA256'] = head
    campaign = Escrow(metadata_root(), current.candidate, config())
    closed, state_head, _ = campaign.read()
    scope.require(state_head == proof['escrowSHA256'], 'CONTINUATION_ORIGINAL_ESCROW_HEAD')
    owner = {k: closed[k] for k in ('remaining', 'closureRemaining', 'closingOwners')}
    owner.update(phase='LIVE', inFlight=original['inFlight'])
    permit = ContinuationPermit(current, role, root / 'metadata-budget', registry, head, binding,
                                lineage, {'quarantine': original['inFlight']},
                                owner=owner, proof=proof, reread=reread)
    spec = json.loads((repo / current.spec_path).read_bytes())
    avd = Path(spec['AVD'])
    baseline, _ = observe_avd_baseline(avd)
    inventory = Inventory(root, repo / 'planning/betarc01', avd, baseline,
                          artifact_root=base.parent, preview=True)
    cut = _read_cut(inventory, role, handoff_owner=owner, registry_permit=permit)
    free = shutil.disk_usage(repo).free
    power = host_power()
    required = policy.disk_requirements(case_budget(maximum_seconds=180),
                                       case_budget(maximum_seconds=760), roles())['stageRequiredBytes']
    funded = project_funding(cut['cut'].actual, owner, cut['cut'].future + policy.DIAGNOSTIC_GRANT)
    scope.require(cut['cut'].admitted and funded.admitted and assess(role, remaining=closed['remaining'])['admitted']
                  and allocated_artifact_union(base.parent) + current.artifactAllocation <= policy.ARTIFACT_CAP
                  and free >= required and (power['AC'] or power['batteryPercent'] >= 30),
                  'CONTINUATION_ADMISSION')
    preflight(role)
    permit.revalidate_cold()
    with scope.continuation_epoch(permit):
        return consumer(permit)

"""Selected ZIP ingress for the finite Node and raw runtime children."""

def node_preload(archive, digest, loader_path):
    from base64 import b64encode
    from zlib import compress
    from polygon_capsule import read_regular, sha
    from . import product_runtime
    from .paths import repository
    from .polygon_admission import require

    base, manifest, _ = selected_candidate(archive, digest)
    repo = repository()
    relative = 'planning/betasimrc02/runtime-betasim25-repair02/node/verified-loader.mjs'
    pin = manifest['productInputClosure']['pins'][relative]
    require(Path(loader_path) == repo / relative, 'NODE_EXACT_ALIAS_LOADER')
    original, _ = read_regular(loader_path, 131072, immutable=False)
    require(sha(original) == pin, 'NODE_ALIAS_LOADER_SHA')
    sources = product_runtime.__loader__.source
    raw = sources['node/zip-ingress.mjs']
    token = b'__AERIS_BINDING__'
    require(raw.count(token) == 1, 'NODE_FINITE_BOOTSTRAP_BINDING')
    cfg = {'zip': str(archive), 'digest': digest, 'base': base.name,
           'manifest': str(base / 'candidate.json'), 'loader': str(loader_path),
           'loaderSHA': pin, 'fenceSHA': sha(sources['node/node-fence.mjs']),
           'companionSHA': sha(sources['node/companion.mjs'])}
    source = raw.replace(token, json.dumps(cfg, sort_keys=True, separators=(',', ':')).encode())
    body = b64encode(compress(source, 9)).decode()
    boot = ("import{inflateSync}from'node:zlib';const s=inflateSync(Buffer.from("
            + json.dumps(body) + ",'base64'),{maxOutputLength:16384});"
            "await import('data:text/javascript;base64,'+s.toString('base64'));")
    from urllib.parse import quote
    return 'data:text/javascript,' + quote(boot, safe=";,=()'")


def raw_argv(archive, digest, actor, config_path, config_sha, *, container=False):
    from .paths import repository
    from .polygon_admission import require

    require(actor in ('backend', 'ap_supervisor') and container == (actor == 'ap_supervisor'),
            'RAW_FINITE_ACTOR')
    if container:
        selected_candidate(archive, digest)  # full APFS/candidate checks immediately before Docker
    repo = repository()
    root = Path('/src') if container else repo
    relative = Path(archive).relative_to(repo)
    launcher = root / relative.with_name('launcher.py')
    return ['python3' if container else sys.executable, '-I', '-S', '-B', str(launcher),
            '--candidate', str(root / relative), '--sha256', digest, '--raw-role', actor,
            '--raw-config', str(config_path), '--raw-config-sha', config_sha]


def raw_actor(archive, digest, actor, config_path, config_sha, *, probe=False):
    from polygon_capsule import read_regular, sha
    from . import identity
    from .paths import repository
    from .polygon_admission import require
    from pilot.betaintegrated01.runtime.ap_stage import canonical

    require(actor in ('backend', 'ap_supervisor'), 'RAW_FINITE_ACTOR')
    base, manifest, _ = selected_candidate(archive, digest)
    raw, info = read_regular(config_path, 262144, immutable=False)
    require(info.st_nlink == 1 and sha(raw) == config_sha, 'RAW_CONFIG_SHA')
    config = json.loads(raw)
    require(canonical(config) + b'\n' == raw, 'RAW_CONFIG_CANONICAL')
    require(config['runtimeCandidateSHA256'] == digest, 'RAW_CONFIG_CANDIDATE')
    if actor == 'backend':
        parent = int(os.environ.get('AERIS_RUNTIME_OWNER_PID', '0'))
        require(parent == os.getppid() and parent > 1
                and Path(config_path) == Path(config['evidence']) / 'run-config.json',
                'RAW_BACKEND_OWNER_AND_CONFIG')
    else:
        require(repository() == Path('/src') and Path(config_path) == Path('/evidence/run-config.json'),
                'RAW_LINUX_MOUNT')
    os.environ.update(AERIS_CANDIDATE_DIR=str(base), AERIS_CANDIDATE_SHA256=digest)
    identity.validate_native_selection(config, base)
    module = import_module('aeris_runtime.' + actor)
    origins = selected_module_origins(archive, digest)
    if probe:
        if actor == 'ap_supervisor':
            module.validate_pre_popen(config)
        return {'actor': actor, 'candidateSHA256': digest, 'configSHA256': config_sha,
                'apkSHA256': manifest['native']['APK_SHA256'], 'sourceOrigin': origins[module.__name__],
                'actorStarted': False}
    module.main(config=config)
    return 0


def provision_selected_profile(archive, digest):
    """Materialize the exact first profile only in its authorized writer."""
    from polygon_capsule import sha
    from . import avd_gate as gate
    from .metadata_campaign import _write_new_checked, disk_guard
    from .monitor import host_power
    from .paths import repository
    from .polygon_admission import require, require_execution_scope
    from .selected_history import require_consumed

    role = 'fresh-install'
    permit = require_execution_scope(role, digest)
    require_consumed(role, digest)
    permit.revalidate_cold()
    _, _, raw = selected_candidate(archive, digest)
    spec = json.loads(raw)
    repo = repository()
    home, avd, _, _ = gate._paths(repo)
    index = avd.parent / (gate.NAME + '.ini')
    expected = {avd / 'config.ini': gate.expected_config(repo), index: gate.expected_index(repo)}
    require(not home.exists() and not any(p.is_symlink() for p in (home, *home.parents)),
            'FRESH_AVD_PROVISION_ONCE')
    require(str(avd) == spec['AVD'] and spec['ANDROID_USER_HOME'] == str(home)
            and sha(expected[avd / 'config.ini']) == spec['AVDConfigSHA256']
            and spec['prerequisites']['avdIndex'] == {'path': str(index), 'sha256': sha(expected[index])},
            'FRESH_AVD_EXACT_PROVISION_BYTES')
    power = host_power()
    require(power['AC'] or power['batteryPercent'] >= 30, 'FRESH_AVD_PROVISION_POWER')
    disk_guard(repo, 32768)
    for directory in (home, avd.parent, avd):
        permit.check()
        directory.mkdir()
        fd = os.open(directory.parent, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
    for file, data in expected.items():
        permit.check()
        disk_guard(repo, 32768 + len(data))
        _write_new_checked(file, data, 4096)
        fd = os.open(file.parent, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
    profile = gate.verify_pre_guardian(repo, spec)
    permit.transfer.namespace.record_directory('profile', home)
    return profile

"""Shared ingress for the five source drivers and both SDK roles."""

def bind_driver_paths(archive, digest):
    from .polygon_admission import current, require

    archive = Path(archive).absolute()
    require(archive == archive_identity() and current().candidate == digest, 'EXACT_DRIVER_ARCHIVE')
    base, _, _ = selected_candidate(archive, digest)
    os.environ.update(AERIS_CANDIDATE_ARCHIVE=str(archive), AERIS_CANDIDATE_DIR=str(base),
                      AERIS_CANDIDATE_SHA256=digest)
    return base


def retained_a7_campaign():
    from polygon_capsule import PARENT, read_regular, sha
    from .paths import repository
    from .polygon_admission import require

    repo = repository()
    area = repo / 'planning/beta-clean-01/a7'
    parent = area / 'polygon-capsule.zip'
    raw, info = read_regular(parent, 52 * 1024, immutable=True)
    require(sha(raw) == PARENT, 'EXACT_RETAINED_A7_ZIP')
    from io import BytesIO
    from zipfile import ZipFile

    with ZipFile(BytesIO(raw)) as package:
        bootstrap = json.loads(package.read('manifest.json'))['bootstrap']
    held = info.st_blocks * 512
    for name in ('launcher.py', 'polygon_capsule.py'):
        wrapper, item = read_regular(area / name, 16 * 1024, immutable=False)
        require(sha(wrapper) == bootstrap[name], 'EXACT_RETAINED_A7_WRAPPER')
        held += item.st_blocks * 512
    prefix = repo / 'evidence/betarc01/reports/betasim25-repair03-supervisor'
    terminal, _ = read_regular(prefix.with_suffix('.terminal'), 4096, immutable=False)
    require(sha(terminal) == 'c2d123f26e3862134cd70efcd2970caf4dc517766620fff376c397664c091d1f',
            'EXACT_RETAINED_A7_TERMINAL')
    result = json.loads(terminal)
    require(result['candidateSHA256'] == PARENT and result['rootExit'] == 1
            and result['captureComplete'] is True, 'RETAINED_A7_FAILED_CLOSED_ATTEMPT')
    evidence = sum(prefix.with_suffix('.' + ext).stat().st_blocks * 512
                   for ext in ('control', 'stdout', 'stderr', 'terminal'))
    return {'sha256': PARENT, 'artifactBytes': held, 'diagnosticActualBytes': evidence,
            'spentAttempts': 1, 'authorizedAttempts': 1, 'failedOwnerRefundBytes': 0}


def execute_driver_program(code, spec, argv):
    from .polygon_admission import require

    original_argv, original_path = sys.argv, sys.path
    saved_argv, saved_path, saved_env = original_argv[:], original_path[:], dict(os.environ)
    saved_signals = {s: signal.getsignal(s) for s in (signal.SIGTERM, signal.SIGINT)}
    main = sys.modules['__main__']
    try:
        sys.argv[:] = argv
        exec(code, {'__name__': '__main__', '__package__': spec.parent,
                    '__file__': spec.origin, '__spec__': spec, '__loader__': spec.loader,
                    '__cached__': None, '__builtins__': __builtins__})
        require(sys.modules['__main__'] is main, 'DRIVER_ROOT_MAIN_REPLACED')
    finally:
        original_argv[:], original_path[:] = saved_argv, saved_path
        sys.argv, sys.path = original_argv, original_path
        sys.modules['__main__'] = main
        os.environ.clear()
        os.environ.update(saved_env)
        for key, handler in saved_signals.items():
            signal.signal(key, handler)


def inspect_driver(role, archive, digest, argv):
    from .polygon_admission import require

    require(not any(x == '--inspect' or x.startswith('--execute-authorization') for x in argv),
            'READONLY_INSPECT_EXCLUDES_AUTHORIZATION')
    command = [*argv, '--inspect']
    receipt, code, spec = _prepare_driver(role, archive, digest, command, False)
    try:
        execute_driver_program(code, spec, command)
    except SystemExit as error:
        if error.code != 0:
            raise
    return receipt


def source_driver_edits(edit, driver):
    if driver == 'forensic':
        edit("    os.environ.update(AERIS_REPOSITORY_ROOT=str(R), AERIS_CANDIDATE_DIR=str(c), AERIS_CANDIDATE_SHA256=a.candidate_sha, PYTHONDONTWRITEBYTECODE='1')\n    sys.path[:0] = [str(c / 'source'), str(R)]",
             "    from aeris_runtime.runtime_zip import bind_driver_paths\n    bind_driver_paths(c, a.candidate_sha)")
        edit("""    v = preview(c, a.candidate_sha, scope, R / 'planning/betarc01', spec, seconds=180)
    need(all((v[k] for k in ('metadataAdmitted', 'artifactAdmitted', 'diskAdmitted'))), 'ADMISSION_REFUSED_NO_SLOT_CREATED')
    if a.inspect:
        print(json.dumps({'status': 'FRESH_PREVIEW_NO_ACTORS', 'forecast': v}))
        return""",
             """    v = preview(c, a.candidate_sha, scope, R / 'planning/betarc01', spec, seconds=180, path_only=a.inspect)
    if a.inspect:
        print(json.dumps(v))
        return
    need(all((v[k] for k in ('metadataAdmitted', 'artifactAdmitted', 'diskAdmitted'))), 'ADMISSION_REFUSED_NO_SLOT_CREATED')""")
    elif driver == 'sdk':
        edit("c=Path(a.candidate).resolve();os.environ.update(AERIS_REPOSITORY_ROOT=str(R),AERIS_CANDIDATE_DIR=str(c),AERIS_CANDIDATE_SHA256=a.candidate_sha);sys.path[:0]=[str(c/'source'),str(R)]",
             "c=Path(a.candidate).resolve()\n from aeris_runtime.runtime_zip import bind_driver_paths\n bind_driver_paths(c, a.candidate_sha)")
        edit(" genesis=anchor();need(m['native']['APK_SHA256']==genesis['APK_SHA256'],'SELECTED_FRESH_APK');spec=", " spec=")
        edit("seconds=180);need(all(forecast[k]for k in('metadataAdmitted','artifactAdmitted','diskAdmitted')),'ADMISSION')\n if a.inspect:print(json.dumps({'status':'FRESH_SDK_INSPECTED_NO_ACTORS','forecast':forecast}));return",
             """seconds=180,path_only=a.inspect)
 if a.inspect:print(json.dumps(forecast));return
 need(all(forecast[k]for k in('metadataAdmitted','artifactAdmitted','diskAdmitted')),'ADMISSION')
 genesis=anchor();need(m['native']['APK_SHA256']==genesis['APK_SHA256'],'SELECTED_FRESH_APK')""")
    elif driver in ('native', 'owner'):
        edit("CANDIDATE=Path(args.candidate).resolve();os.environ.update(AERIS_REPOSITORY_ROOT=str(REPO),AERIS_CANDIDATE_DIR=str(CANDIDATE),AERIS_CANDIDATE_SHA256=args.candidate_sha,PYTHONDONTWRITEBYTECODE='1');sys.path[:0]=[str(CANDIDATE/'source'),str(REPO)]",
             "CANDIDATE=Path(args.candidate).resolve()\nfrom aeris_runtime.runtime_zip import bind_driver_paths\nbind_driver_paths(CANDIDATE, args.candidate_sha)")
        if driver == 'native':
            edit("COLD_ANCHOR_SHA=anchor()['privateTARSHA256']\n", "")
            edit("qualification=require_sdk_pair(manifest,args.candidate_sha)\n", "")
            edit("""Path(args.spec),seconds=180)
need(all(forecast[k]for k in('metadataAdmitted','artifactAdmitted','diskAdmitted')),'PURE_ADMISSION_REFUSED_NO_SLOT')
if args.inspect:print(json.dumps({'status':'SOURCE_NATIVE_ONLY_INSPECTED_NO_ACTORS','forecast':forecast}));raise SystemExit(0)""",
                 """Path(args.spec),seconds=180,path_only=args.inspect)
if args.inspect:print(json.dumps(forecast));raise SystemExit(0)
need(all(forecast[k]for k in('metadataAdmitted','artifactAdmitted','diskAdmitted')),'PURE_ADMISSION_REFUSED_NO_SLOT')
COLD_ANCHOR_SHA=anchor()['privateTARSHA256']
qualification=require_sdk_pair(manifest,args.candidate_sha)""")
        else:
            edit('if args.seconds==760:verify_short(args.accepted_short,args.accepted_short_sha,manifest,args.candidate_sha,REPO)',
                 'if args.seconds==760 and not args.inspect:verify_short(args.accepted_short,args.accepted_short_sha,manifest,args.candidate_sha,REPO)')
            edit("""if args.inspect:
 print(json.dumps({'status':'SOURCE_GRAPH_VALIDATED_NO_ACTORS','candidateSHA256':args.candidate_sha,'scenario':relative,'provider':'WORKBENCH_SIM_V1','sourceGateStillRequired':True}));raise SystemExit(0)
""", "")
            edit("Path(args.spec),seconds=args.seconds)\nneed(preflight[",
                 "Path(args.spec),seconds=args.seconds,path_only=args.inspect)\nif args.inspect:print(json.dumps(preflight));raise SystemExit(0)\nneed(preflight[")
    elif driver == 'observe':
        edit(" os.environ.update(AERIS_REPOSITORY_ROOT=str(ROOT),AERIS_CANDIDATE_DIR=str(candidate),AERIS_CANDIDATE_SHA256=a.candidate_sha,PYTHONDONTWRITEBYTECODE='1');sys.path[:0]=[str(candidate/'source'),str(ROOT)]",
             " from aeris_runtime.runtime_zip import bind_driver_paths\n bind_driver_paths(candidate, a.candidate_sha)")
        edit("Path(a.spec),seconds=r['seconds'])\n if a.inspect:print(json.dumps({'status':'G3_READONLY_INSPECTION_NO_ACTORS','forecast':forecast}));return",
             "Path(a.spec),seconds=r['seconds'],path_only=a.inspect)\n if a.inspect:print(json.dumps(forecast));return")
    else:
        edit(" os.environ.update(AERIS_REPOSITORY_ROOT=str(ROOT),AERIS_CANDIDATE_DIR=str(selected),AERIS_CANDIDATE_SHA256=a.candidate_sha,PYTHONDONTWRITEBYTECODE='1')\n sys.path[:0]=[str(selected/'source'),str(ROOT)]",
             " from aeris_runtime.runtime_zip import bind_driver_paths\n bind_driver_paths(selected, a.candidate_sha)")
        edit("""Path(a.spec),seconds=180)
 need(all(forecast[k]for k in('metadataAdmitted','artifactAdmitted','diskAdmitted')),'ARCHIVE_ADMISSION_NO_SLOT')
 if a.inspect:print(json.dumps({'status':'ARCHIVE_PREVIEW_ONLY_NO_ACTORS','forecast':forecast}));return""",
             """Path(a.spec),seconds=180,path_only=a.inspect)
 if a.inspect:print(json.dumps(forecast));return
 need(all(forecast[k]for k in('metadataAdmitted','artifactAdmitted','diskAdmitted')),'ARCHIVE_ADMISSION_NO_SLOT')""")
