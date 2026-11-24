"""Launch the retained audit protocol inside the process owning the writer."""

from importlib import import_module

from . import selected_history
from .audit_receipt import preview_selected_runtime_receipt
from .control_publications import authority_obligations
from .paths import repository
from .pipeline_contract import require_closed_contract
from .polygon_admission import control_context, require, require_execution_scope
from .release_plan_h13 import read_execution_intent, require_execution

RETAINED = 'planning.betasimrc02.runtime-betasim25-repair02.history_phase'


def preflight(runtime, role, authorization):
    """Reject an invalid audit input before publishing a one-use registry."""
    graph = runtime.manifest['productInputClosure']
    proof = import_module(RETAINED).support_contract(graph)
    require(proof['supported'] and proof['fixedAdministrativeAllocationProfile148KiB'],
            'AUDIT_RETAINED_PREACTOR_PROFILE')
    require(control_context(role).source_pins == require_closed_contract()['sourcePinsSHA256'],
            'AUDIT_WRITER_SOURCE_JOIN')
    read_execution_intent(role, runtime.digest, authorization['path'], authorization['sha256'])
    for row in authority_obligations(control_context(role)):
        if row.role != role or row.kind not in ('audit-handoff', 'audit-consumed'):
            continue
        path = repository() / row.path
        require(not path.exists() and not any(p.is_symlink() for p in (path, *path.parents)),
                'AUDIT_MARKERS_REQUIRE_FRESH_NAMESPACE')
    return graph, preview_selected_runtime_receipt(runtime.digest)


def receive(runtime, role, permit, authorization):
    """Check the original authorization, then consume the audit on this writer."""
    digest = runtime.digest
    require(require_execution_scope(role, digest) is permit, 'AUDIT_CURRENT_WRITER')
    require(runtime.root == permit.root.parent and runtime.budget is None, 'AUDIT_RUNTIME_SLOT')
    graph, expected_audit = preflight(runtime, role, authorization)
    session = selected_history._Session(role, digest)
    try:
        session.enter()
        session.bind(graph, permit)
        require(session.verify_audit() == expected_audit, 'AUDIT_RECEIPT_CHANGED_BEFORE_CONSUMPTION')
        session.consume()
        require_execution(role, digest, authorization['path'], authorization['sha256'])
        return selected_history.require_consumed(role, digest)
    except BaseException:
        if session.phase != 'CONSUMED':
            session.phase = 'FAILED_PREACTOR'
        raise
    finally:
        session.restore()
