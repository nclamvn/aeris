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
