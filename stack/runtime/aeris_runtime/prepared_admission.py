"""Process-local preparation for one source-bound startup commit.

The full inventory stays in the cold phase. Commit rereads every declared
filesystem identity under the original publication deadline. No disk grants,
new quota, actor, or publication is issued by this module.
"""

from dataclasses import dataclass
import json
import os
from pathlib import Path
import stat
import threading
import time
import weakref

MAXIMUM_NODES = 65536
MAXIMUM_ROOTS = 2048


def identity(value):
    return (value.st_dev, value.st_ino, value.st_mode, value.st_nlink,
            value.st_size, value.st_blocks, value.st_mtime_ns, value.st_ctime_ns)


def _open_directory(path):
    fd = os.open('/', os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        for name in path.parts[1:]:
            child = os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
            os.close(fd)
            fd = child
        return fd
    except BaseException:
        os.close(fd)
        raise


def filesystem_epoch(roots, *, deadline_ns):
    """Cover existing files, directories and proved absence without following aliases."""
    if type(deadline_ns) is not int:
        raise TypeError('PREPARE_TYPED_DEADLINE')
    roots = tuple(sorted(set(Path(path).absolute() for path in roots)))
    if not 0 < len(roots) <= MAXIMUM_ROOTS:
        raise ValueError('PREPARE_FINITE_ROOTS')
    rows = {}

    def check():
        if time.monotonic_ns() >= deadline_ns:
            raise TimeoutError('PUBLICATION_TOTAL_DEADLINE')
        if len(rows) > MAXIMUM_NODES:
            raise ValueError('PREPARE_FINITE_NAMESPACE')

    def walk(path, fd):
        check()
        value = os.fstat(fd)
        rows[str(path)] = identity(value)
        for name in sorted(os.listdir(fd)):
            check()
            child = path / name
            before = os.stat(name, dir_fd=fd, follow_symlinks=False)
            if stat.S_ISDIR(before.st_mode):
                nested = os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
                try:
                    if identity(os.fstat(nested)) != identity(before):
                        raise ValueError('PREPARE_DIRECTORY_CHANGED_DURING_OPEN')
                    walk(child, nested)
                finally:
                    os.close(nested)
            elif stat.S_ISREG(before.st_mode):
                rows[str(child)] = identity(before)
            else:
                raise ValueError('PREPARE_NAMESPACE_ALIAS_OR_SPECIAL')
            if identity(os.stat(name, dir_fd=fd, follow_symlinks=False)) != identity(before):
                raise ValueError('PREPARE_ENTRY_CHANGED_DURING_SCAN')
        if identity(os.fstat(fd)) != identity(value):
            raise ValueError('PREPARE_DIRECTORY_CHANGED_DURING_SCAN')

    def inspect(path):
        check()
        if '..' in path.parts:
            raise ValueError('PREPARE_EXACT_PATH')
        if path == Path('/'):
            raise ValueError('PREPARE_ROOT_TOO_BROAD')
        try:
            parent = _open_directory(path.parent)
        except FileNotFoundError:
            # Bind each absent component to its existing, NOFOLLOW ancestor.
            missing = []
            anchor = path
            while True:
                missing.append(anchor.name)
                anchor = anchor.parent
                try:
                    parent = _open_directory(anchor)
                    break
                except FileNotFoundError:
                    continue
            try:
                rows[str(path)] = ('ABSENT', str(anchor), identity(os.fstat(parent)), tuple(reversed(missing)))
            finally:
                os.close(parent)
            return
        try:
            try:
                value = os.stat(path.name, dir_fd=parent, follow_symlinks=False)
            except FileNotFoundError:
                rows[str(path)] = ('ABSENT', str(path.parent), identity(os.fstat(parent)), (path.name,))
                return
            if stat.S_ISDIR(value.st_mode):
                fd = os.open(path.name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=parent)
                try:
                    if identity(os.fstat(fd)) != identity(value):
                        raise ValueError('PREPARE_ROOT_REPLACED')
                    walk(path, fd)
                finally:
                    os.close(fd)
            elif stat.S_ISREG(value.st_mode):
                rows[str(path)] = identity(value)
            else:
                raise ValueError('PREPARE_NAMESPACE_ALIAS_OR_SPECIAL')
            if identity(os.stat(path.name, dir_fd=parent, follow_symlinks=False)) != identity(value):
                raise ValueError('PREPARE_ROOT_REPLACED')
        finally:
            os.close(parent)

    # Covered descendants need no second walk.
    root_set = set(roots)
    for root in roots:
        if any(parent in root_set for parent in root.parents):
            continue
        inspect(root)
    check()
    return tuple(sorted(rows.items()))


def inventory_roots(inventory):
    """Whole roots used by Inventory plus exact frozen and audit read inputs."""
    from aeris_runtime.paths import repository, PACKAGE_ROOT
    from aeris_runtime.candidate import artifact_roots
    from aeris_runtime.audit_receipt import boundary_contract

    repo = repository()
    roots = [inventory.evidence.parent, inventory.planning, inventory.avd, PACKAGE_ROOT,
             *(repo / name for name in ('aeris_runtime', 'native/mission-runtime',
                'native/betasim-integrated01', 'native/betasim-application09',
                'evidence/betasim-g3-gate', 'evidence/betasim-g3-reader',
                'evidence/betasim-g3-command', 'evidence/betasim-g3-life'))]
    roots.extend(artifact_roots(inventory.artifact_root))
    roots.extend(repo / name for name in inventory.selected_input_names)
    roots.extend(repo / name for name in boundary_contract()['auditOnlyInputs'])
    return tuple(roots)


@dataclass(frozen=True)
class PreparedAdmission:
    """Genuine instance bound to the original budget, cold cut and one thread."""
    owner: object
    pid: int
    thread: int
    roots: tuple
    epoch: tuple
    cold: object
    source_epoch: tuple
    created_ns: int


_ISSUED = weakref.WeakKeyDictionary()
_CONSUMED = weakref.WeakKeyDictionary()


def prepare(budget, read_cold, source_epoch, *, cold_deadline_ns):
    from aeris_runtime.inventory import Inventory
    from aeris_runtime.metadata_campaign import ColdCut, _require_issued_cold

    if type(budget.inventory) is not Inventory or budget.mock or not budget._baseline_claim_valid():
        raise ValueError('PREPARE_EXACT_NONMOCK_BASELINE')
    roots = inventory_roots(budget.inventory)
    before = filesystem_epoch(roots, deadline_ns=cold_deadline_ns)
    before_source = source_epoch()
    cold = read_cold()
    _require_issued_cold(cold)
    if type(cold) is not ColdCut or cold.pid != os.getpid() or cold.thread != threading.get_ident():
        raise ValueError('PREPARE_EXACT_COLD_PROCESS_THREAD')
    after_source = source_epoch()
    after = filesystem_epoch(roots, deadline_ns=cold_deadline_ns)
    if before != after or before_source != after_source:
        raise ValueError('PREPARE_NAMESPACE_CHANGED_AROUND_COLD_CUT')
    if cold['sourceIdentity'] != budget.source_identity() or not cold['admitted']:
        raise ValueError('PREPARE_ADMITTED_SOURCE_REQUIRED')
    result = PreparedAdmission(weakref.ref(budget), os.getpid(), threading.get_ident(),
                               roots, after, cold, after_source, time.monotonic_ns())
    _ISSUED[budget] = result
    return result


def consume(budget, prepared, *, deadline_ns):
    if (type(prepared) is not PreparedAdmission or _ISSUED.get(budget) is not prepared
            or prepared.owner() is not budget or prepared.pid != os.getpid()
            or prepared.thread != threading.get_ident() or _CONSUMED.get(budget) is not None):
        raise ValueError('PREPARE_GENUINE_SINGLE_CONSUMPTION')
    # Burn before validation. A refusal cannot reuse this prepared observation.
    _CONSUMED[budget] = prepared
    if budget._baseline_source_epoch() != prepared.source_epoch:
        raise ValueError('PREPARE_SOURCE_CHANGED_BEFORE_COMMIT')
    if filesystem_epoch(prepared.roots, deadline_ns=deadline_ns) != prepared.epoch:
        raise ValueError('PREPARE_NAMESPACE_CHANGED_BEFORE_COMMIT')
    budget._deadline(deadline_ns)
    value = json.loads(prepared.cold['filesystemCut'].inventory_json)
    if value['metadataBytes'] != prepared.cold['currentBytes']:
        raise ValueError('PREPARE_COLD_INVENTORY_JOIN')
    value.pop('metadataOriginals', None)
    return value
