"""Mock-only custody for an interrupted Registry17 generation."""
from contextlib import contextmanager
from pathlib import Path
import base64
import errno
import fcntl
import os
import re
import stat
import sys
import time

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[4]
sys.path.insert(0, str(REPO))
from planning.betarc01.archive.archive_rc01 import INDEX_MAGIC, MAGIC, verify_archive_index_rc01
from planning.betarc01.archive.common_rc01 import GEN, HASH, canonical, decode, sha
from planning.betarc01.tar_profile_h7.reader import native_tar

SCOPE = 'ISOLATED_MOCK_ONLY_NO_DEVICE_ATTESTATION'
DEADLINE_NS = 2_000_000_000
LOCK_DEADLINE_NS = 100_000_000
DEATH_WITNESS_MAX_AGE_NS = 250_000_000
MAX_JSON = 16 * 1024
MAX_TAR = 2 * 1024 * 1024
ZERO = '0' * 64
INDEX = 'files/product-input-registry17/highwater.aj17'
UUID = re.compile(r'[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}')
NAMES = {'owner.lock', 'fence.json', 'prepare.json', 'original.aj02', 'commit.json'}
WATERMARKS = {'fence-watermark.json', 'prepare-watermark.json', 'commit-watermark.json'}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def integer(value, minimum=0):
    return type(value) is int and minimum <= value < 2**63


def matches(value, pattern):
    return type(value) is str and pattern.fullmatch(value) is not None


def exact(value, fields):
    return type(value) is dict and set(value) == set(fields.split())


def producer(value):
    require(exact(value, 'bootUUID pid startedNs processEpoch keyId')
            and matches(value['bootUUID'], UUID) and integer(value['pid'], 1)
            and integer(value['startedNs'], 1) and matches(value['processEpoch'], GEN)
            and matches(value['keyId'], HASH), 'MOCK_EXACT_PRODUCER_IDENTITY')
    return value


def file_fact(info):
    return [info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns, stat.S_IMODE(info.st_mode)]


def owned_read(directory, name, maximum, *, readonly=False, missing=False):
    try:
        fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory)
    except FileNotFoundError:
        if missing:
            return None
        raise
    try:
        info = os.fstat(fd)
        require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and 0 < info.st_size <= maximum,
                'MOCK_BOUNDED_REGULAR_ORIGINAL')
        fact = file_fact(info)
        require(not readonly or fact[-1] == 0o444, 'MOCK_IMMUTABLE_SIDECAR_MODE')
        with os.fdopen(fd, 'rb', closefd=False) as stream:
            raw = stream.read(maximum + 1)
        require(len(raw) == info.st_size and file_fact(os.fstat(fd)) == fact
                and file_fact(os.stat(name, dir_fd=directory, follow_symlinks=False)) == fact,
                'MOCK_ORIGINAL_IDENTITY_CHANGED')
        return raw, fact
    finally:
        os.close(fd)


class Deadline:
    def __init__(self, now):
        self.now = now
        self.started = self.last = now()
        require(integer(self.started), 'MOCK_CLOCK_TYPE')

    def check(self):
        observed = self.now()
        require(integer(observed) and observed >= self.last, 'MOCK_CLOCK_REVERSED_OR_INVALID')
        if observed - self.started >= DEADLINE_NS:
            raise TimeoutError('MOCK_ATTEMPT_DEADLINE_2S')
        self.last = observed
        return observed


class MockRecovery:
    """One owned mock root and one persistent custody credit."""

    def __init__(self, root, *, anchor_sha, supervisor_sha, now=time.monotonic_ns, fault=None):
        root = Path(root)
        require(root.is_absolute() and root == root.resolve() and root.parent == HERE
                and root.name.startswith('open12-mock-') and root.is_dir(), 'MOCK_OWNED_SCRATCH_ONLY')
        require(matches(anchor_sha, HASH) and matches(supervisor_sha, HASH), 'MOCK_EXTERNAL_PROOF_SHA_REQUIRED')
        self.root = root
        self.anchor_sha = anchor_sha
        self.supervisor_sha = supervisor_sha
        self.now = now
        self.fault = fault if fault is not None else lambda _: None

    @contextmanager
    def _locked(self, deadline, *, create_lock=True):
        root = os.open(self.root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        sidecar = source = witness = lock = None
        try:
            sidecar = os.open('sidecar', os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=root)
            source = os.open('source', os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=root)
            witness = os.open('witness', os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=root)
            flags = os.O_RDWR | os.O_NOFOLLOW | os.O_NONBLOCK
            if create_lock:
                flags |= os.O_CREAT
            lock_started = deadline.check()
            lock_wall_started = time.monotonic_ns()
            lock = os.open('owner.lock', flags, 0o600, dir_fd=sidecar)
            info = os.fstat(lock)
            require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and info.st_size == 0
                    and stat.S_IMODE(info.st_mode) == 0o600, 'MOCK_OWNED_LOCK_FILE')
            while True:
                if max(deadline.check() - lock_started, time.monotonic_ns() - lock_wall_started) >= LOCK_DEADLINE_NS:
                    raise TimeoutError('MOCK_EXCLUSIVE_LOCK_DEADLINE_100MS')
                try:
                    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    if max(deadline.check() - lock_started, time.monotonic_ns() - lock_wall_started) >= LOCK_DEADLINE_NS:
                        raise TimeoutError('MOCK_EXCLUSIVE_LOCK_DEADLINE_100MS')
                    break
                except OSError as error:
                    if error.errno not in (errno.EAGAIN, errno.EACCES):
                        raise
                    time.sleep(.005)
            def namespace():
                for directory, parent, name in ((root, None, self.root), (source, root, 'source'),
                                                (sidecar, root, 'sidecar'), (witness, root, 'witness'),
                                                (lock, sidecar, 'owner.lock')):
                    held = os.fstat(directory)
                    actual = os.stat(name, dir_fd=parent, follow_symlinks=False)
                    require((actual.st_dev, actual.st_ino) == (held.st_dev, held.st_ino),
                            'MOCK_CUSTODY_NAMESPACE_CHANGED')
                require(set(os.listdir(sidecar)) <= NAMES and set(os.listdir(witness)) <= WATERMARKS,
                        'MOCK_UNKNOWN_SIDECAR_ENTRY')
            namespace()
            deadline.check()
            yield source, sidecar, witness, namespace
        finally:
            for fd in (lock, source, sidecar, witness, root):
                if fd is not None:
                    os.close(fd)

    def _inputs(self, source, deadline):
        deadline.check()
        raw, _ = owned_read(source, 'anchor.json', MAX_JSON)
        require(sha(raw) == self.anchor_sha, 'MOCK_EXTERNAL_ANCHOR_SHA_MISMATCH')
        anchor = decode(raw)
        require(exact(anchor, 'format version scope generation producer candidateSHA256 apkSHA256 sourceSHA256 '
                              'registryHead registrySHA256 tarSHA256 tarBytes statusSHA256 archiveReceiverSHA256')
                and anchor['format'] == 'aeris-open12-mock-source-anchor' and type(anchor['version']) is int
                and anchor['version'] == 1 and anchor['scope'] == SCOPE and matches(anchor['generation'], GEN)
                and integer(anchor['tarBytes'], 1024) and anchor['tarBytes'] <= MAX_TAR,
                'MOCK_SOURCE_ANCHOR_SCHEMA')
        hashes = ('candidateSHA256', 'apkSHA256', 'sourceSHA256', 'registryHead', 'registrySHA256',
                  'tarSHA256', 'statusSHA256', 'archiveReceiverSHA256')
        require(all(matches(anchor[name], HASH) and anchor[name] != ZERO for name in hashes), 'MOCK_ANCHOR_EXACT_DIGESTS')
        owner = producer(anchor['producer'])
        raw, _ = owned_read(source, 'supervisor.json', MAX_JSON)
        require(sha(raw) == self.supervisor_sha, 'MOCK_EXTERNAL_SUPERVISOR_SHA_MISMATCH')
        witness = decode(raw)
        require(exact(witness, 'format version scope generation producer supervisorEpoch currentBootUUID '
                               'observedNs fenceNonce producerConfirmedDead activeWriters independentWitness')
                and witness['format'] == 'aeris-open12-mock-supervisor-death' and type(witness['version']) is int
                and witness['version'] == 1 and witness['scope'] == SCOPE and witness['generation'] == anchor['generation']
                and producer(witness['producer']) == owner and matches(witness['supervisorEpoch'], GEN)
                and matches(witness['currentBootUUID'], UUID) and witness['currentBootUUID'] != owner['bootUUID']
                and matches(witness['fenceNonce'], GEN) and integer(witness['observedNs'], 1)
                and witness['observedNs'] <= deadline.check() and witness['producerConfirmedDead'] is True
                and type(witness['activeWriters']) is int and witness['activeWriters'] == 0
                and witness['independentWitness'] == 'MOCK_SUPERVISOR_DISTINCT_FROM_STATUS_PRODUCER',
                'MOCK_INDEPENDENT_DEATH_AND_NO_WRITER_REQUIRED')
        return anchor, witness

    def _fence_body(self, anchor, witness, created):
        return {'format': 'aeris-open12-mock-generation-fence', 'version': 1, 'scope': SCOPE,
                'anchorSHA256': self.anchor_sha, 'supervisorSHA256': self.supervisor_sha,
                'generation': anchor['generation'], 'producer': anchor['producer'],
                'currentBootUUID': witness['currentBootUUID'], 'supervisorEpoch': witness['supervisorEpoch'],
                'fenceNonce': witness['fenceNonce'], 'createdNs': created, 'persistentWriterRefusal': True}

    def _write(self, sidecar, name, data, deadline):
        deadline.check()
        fd = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600, dir_fd=sidecar)
        try:
            view = memoryview(data)
            while view:
                count = os.write(fd, view)
                if count <= 0:
                    raise OSError('MOCK_SIDECAR_SHORT_WRITE')
                view = view[count:]
            os.fchmod(fd, 0o444)
            os.fsync(fd)
            fact = file_fact(os.fstat(fd))
        finally:
            os.close(fd)
        self.fault(name + ':after-file-fsync')
        os.fsync(sidecar)
        self.fault(name + ':after-directory-fsync')
        require(owned_read(sidecar, name, len(data), readonly=True) == (data, fact),
                'MOCK_DURABLE_PUBLICATION_IDENTITY_CHANGED')
        deadline.check()
        return fact

    def _reconfirm_durable(self, sidecar, name, fact, deadline):
        fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=sidecar)
        try:
            require(file_fact(os.fstat(fd)) == fact, 'MOCK_EXISTING_CUSTODY_IDENTITY_CHANGED')
            os.fsync(fd)
        finally:
            os.close(fd)
        os.fsync(sidecar)
        deadline.check()

    def _read_fence(self, sidecar, anchor, witness, deadline):
        raw, fact = owned_read(sidecar, 'fence.json', MAX_JSON, readonly=True)
        fence = decode(raw)
        created = fence.get('createdNs')
        require(integer(created, 1) and 0 <= created - witness['observedNs'] <= DEATH_WITNESS_MAX_AGE_NS
                and created <= deadline.check()
                and raw == canonical(self._fence_body(anchor, witness, created)), 'MOCK_EXACT_PERSISTED_FENCE')
        return {'sha256': sha(raw), 'fileFact': fact, 'createdNs': created, 'fenceNonce': witness['fenceNonce']}

    def fence(self):
        deadline = Deadline(self.now)
        with self._locked(deadline) as (source, sidecar, watermarks, namespace):
            anchor, witness = self._inputs(source, deadline)
            existing = owned_read(sidecar, 'fence.json', MAX_JSON, readonly=True, missing=True)
            if existing is not None:
                proof = self._read_fence(sidecar, anchor, witness, deadline)
                self._reconfirm_durable(sidecar, 'fence.json', proof['fileFact'], deadline)
            else:
                require(not (set(os.listdir(sidecar)) - {'owner.lock'}) and not os.listdir(watermarks),
                        'MOCK_PERSISTENT_FENCE_ROLLBACK')
                created = deadline.check()
                require(0 <= created - witness['observedNs'] <= DEATH_WITNESS_MAX_AGE_NS, 'MOCK_DEATH_WITNESS_STALE')
                self._write(sidecar, 'fence.json', canonical(self._fence_body(anchor, witness, created)), deadline)
                proof = self._read_fence(sidecar, anchor, witness, deadline)
            identity = self._identity(anchor, proof)
            marker_fact = self._marker(watermarks, 'fence', identity, canonical(proof), deadline)
            namespace()
            require(self._read_fence(sidecar, anchor, witness, deadline) == proof
                    and self._read_marker(watermarks, 'fence', identity, canonical(proof)) == marker_fact,
                    'MOCK_FENCE_LOST_OR_CHANGED')
            return proof

    def producer_write_probe(self, generation, identity):
        """Pure fence observation under the mock writer lock. Returns no lease."""
        deadline = Deadline(self.now)
        with self._locked(deadline) as (source, sidecar, watermarks, _):
            anchor, _ = self._inputs(source, deadline)
            require(generation == anchor['generation'] and producer(identity) == anchor['producer'],
                    'MOCK_WRITER_GENERATION_OR_OWNER_MISMATCH')
            require(not (set(os.listdir(sidecar)) - {'owner.lock'}) and not os.listdir(watermarks),
                    'MOCK_PERSISTENT_GENERATION_FENCED')
            return {'mockProbeOnly': True, 'fencePresent': False, 'writeAuthorityGranted': False}

    def _cut(self, source, sidecar, namespace, anchor, witness, expected_fence, deadline):
        started = deadline.check()
        namespace()
        require(self._read_fence(sidecar, anchor, witness, deadline) == expected_fence, 'MOCK_FENCE_LOST_OR_CHANGED')
        files = {'journal.aj02': len(MAGIC), 'registry.aj17': MAX_JSON, 'original.tar': MAX_TAR,
                 'status.json': MAX_JSON, 'archive-receiver.json': MAX_JSON, 'anchor.json': MAX_JSON, 'supervisor.json': MAX_JSON}
        original = {name: owned_read(source, name, maximum) for name, maximum in files.items()}
        journal = original['journal.aj02'][0]
        registry = original['registry.aj17'][0]
        tar = original['original.tar'][0]
        status_raw = original['status.json'][0]
        receiver = original['archive-receiver.json'][0]
        generation = anchor['generation']
        require(journal == MAGIC, 'MOCK_EXACT_HEADER_ONLY_ZERO_RECORDS')
        require(len(tar) == anchor['tarBytes'] and sha(tar) == anchor['tarSHA256']
                and sha(registry) == anchor['registrySHA256'] and sha(status_raw) == anchor['statusSHA256']
                and sha(receiver) == anchor['archiveReceiverSHA256']
                and sha(original['anchor.json'][0]) == self.anchor_sha
                and sha(original['supervisor.json'][0]) == self.supervisor_sha, 'MOCK_ORIGINAL_SOURCE_SHA_OR_LENGTH')
        status = decode(status_raw)
        expected_status = {'format': 'aeris-open12-mock-original-open-status', 'version': 1, 'scope': SCOPE,
                           'generation': generation, 'producer': anchor['producer'],
                           'candidateSHA256': anchor['candidateSHA256'], 'apkSHA256': anchor['apkSHA256'],
                           'sourceSHA256': anchor['sourceSHA256'], 'registryHead': anchor['registryHead'],
                           'journalBytes': len(MAGIC), 'journalRecords': 0, 'journalHead': ZERO,
                           'journalSHA256': sha(MAGIC), 'journalDisposition': 'OPEN', 'closed': False,
                           'appendPending': False, 'unknownOutcome': False, 'authorityRestorable': False}
        require(status_raw == canonical(expected_status) and status == expected_status, 'MOCK_ORIGINAL_OPEN_STATUS_EXACT')
        scan = native_tar(self.root / 'source/original.tar', anchor['tarSHA256'], allow_empty_active=True)
        require(scan['inputOriginals'][INDEX] == registry and scan['journals'][generation]['raw'] == journal
                and scan['files'].get('files/open12-mock-source-status.json') == {'bytes': len(status_raw), 'sha256': sha(status_raw)}
                and scan['transportProfile']['rawSHA256'] == anchor['tarSHA256'], 'MOCK_EXACT_TAR_MEMBER_BINDING')
        proof = verify_archive_index_rc01(scan, anchor['registryHead'], source_candidate=anchor['candidateSHA256'],
                                         archive_receivers={sha(receiver): receiver}, approved_sources=[], node=None)
        require(proof['registryHead'] == anchor['registryHead'] and proof['pendingTransactions'] == 0,
                'MOCK_EXACT_TERMINAL_HEAD_AND_NO_PENDING')
        committed = []
        for row in registry[len(INDEX_MAGIC):].splitlines():
            ordinal, previous, kind, payload, row_hash = row.split(b'\t')
            values = base64.b64decode(payload, validate=True).split(b'\t')
            target = generation.encode('ascii')
            if kind == b'GEN_COMMIT' and values[1] == target:
                committed.append({'sequence': int(ordinal), 'previousHead': previous.decode('ascii'), 'rowSHA256': row_hash.decode('ascii')})
            if kind in (b'APPEND_BEGIN', b'CLOSE') and values[0] == target:
                raise ValueError('MOCK_SOURCE_MEMBER_IS_NOT_UNTOUCHED_OPEN')
        require(len(committed) == 1, 'MOCK_SOURCE_GENERATION_NOT_ORIGINAL_OPEN_COMMIT')
        offsets = scan['journals'][generation]
        require(offsets['records'] == 0 and offsets['head'] == ZERO, 'MOCK_AJ02_ZERO_HIGHWATER')
        for name, (_, fact) in original.items():
            require(file_fact(os.stat(name, dir_fd=source, follow_symlinks=False)) == fact,
                    'MOCK_SOURCE_CHANGED_DURING_CUT')
        namespace()
        require(self._read_fence(sidecar, anchor, witness, deadline) == expected_fence, 'MOCK_FENCE_LOST_OR_CHANGED')
        return {'startedNs': started, 'endedNs': deadline.check(), 'files': {name: fact for name, (_, fact) in original.items()},
                'sourceJournal': {'generation': generation, 'offset': 0, 'bytes': len(MAGIC), 'sha256': sha(MAGIC),
                                  'records': 0, 'head': ZERO, 'registryCommit': committed[0]}}, journal

    def _identity(self, anchor, fence):
        return {'scope': SCOPE, 'anchorSHA256': self.anchor_sha, 'supervisorSHA256': self.supervisor_sha,
                'generation': anchor['generation'], 'producer': anchor['producer'], 'fence': fence,
                'registryHead': anchor['registryHead'], 'tarSHA256': anchor['tarSHA256'],
                'registrySHA256': anchor['registrySHA256'], 'candidateSHA256': anchor['candidateSHA256'],
                'apkSHA256': anchor['apkSHA256'], 'sourceSHA256': anchor['sourceSHA256']}

    @staticmethod
    def _cut_matches(old, current, earliest, latest):
        require(exact(old, 'startedNs endedNs files sourceJournal') and integer(old['startedNs'])
                and integer(old['endedNs']) and earliest <= old['startedNs'] <= old['endedNs'] <= latest
                and old['endedNs'] - old['startedNs'] < DEADLINE_NS
                and canonical(old['files']) == canonical(current['files'])
                and canonical(old['sourceJournal']) == canonical(current['sourceJournal']),
                'MOCK_SOURCE_CUT_CHANGED_OR_CLOCK_INVALID')

    @staticmethod
    def _marker_body(phase, identity, row):
        return canonical({'format': 'aeris-open12-independent-mock-watermark', 'version': 1,
                          'phase': phase, 'identitySHA256': sha(canonical(identity)), 'rowSHA256': sha(row)})

    def _read_marker(self, watermarks, phase, identity, row):
        actual, fact = owned_read(watermarks, phase + '-watermark.json', MAX_JSON, readonly=True)
        require(actual == self._marker_body(phase, identity, row), 'MOCK_INDEPENDENT_WATERMARK_MISMATCH')
        return fact

    def _marker(self, watermarks, phase, identity, row, deadline):
        name = phase + '-watermark.json'
        expected = self._marker_body(phase, identity, row)
        existing = owned_read(watermarks, name, MAX_JSON, readonly=True, missing=True)
        if existing is None:
            return self._write(watermarks, name, expected, deadline)
        require(existing[0] == expected, 'MOCK_INDEPENDENT_WATERMARK_MISMATCH')
        self._reconfirm_durable(watermarks, name, existing[1], deadline)
        return existing[1]

    def _source_still_at_cut(self, source, sidecar, namespace, anchor, witness, fence, cut, deadline):
        namespace()
        require(self._read_fence(sidecar, anchor, witness, deadline) == fence, 'MOCK_FENCE_LOST_OR_CHANGED')
        for name, fact in cut['files'].items():
            info = os.stat(name, dir_fd=source, follow_symlinks=False)
            require(info.st_nlink == 1 and file_fact(info) == fact, 'MOCK_SOURCE_CHANGED_SINCE_CUT')

    def _prepare_body(self, identity, cut, created):
        return {'format': 'aeris-open12-custody-prepare', 'version': 1, 'identity': identity,
                'recoveryId': sha(canonical(identity)), 'firstOriginalCut': cut, 'preparedNs': created,
                'originalCredit': 1}

    def _commit_body(self, identity, prepared_raw, copy_fact, first, second, published):
        return {'format': 'aeris-open12-interrupted-preservation-receipt', 'version': 1,
                'identity': identity, 'recoveryId': sha(canonical(identity)), 'prepareSHA256': sha(prepared_raw),
                'firstFreshCut': first, 'secondFreshCut': second, 'commitPreparedNs': published,
                'retainedCopy': {'name': 'original.aj02', 'offset': 0, 'bytes': len(MAGIC),
                                 'sha256': sha(MAGIC), 'fileFact': copy_fact},
                'disposition': 'INTERRUPTED_PRESERVED', 'originalRegistryDisposition': 'OPEN',
                'originalCloseProven': False, 'preservationCreditConsumed': 1,
                'activeJournalQuotaStillCounted': True, 'archiveEligible': False, 'archiveAuthorized': False,
                'authorityRestorable': False, 'flightAcceptance': False,
                'rollbackScope': 'MOCK_WITNESS_SURVIVES_SIDECAR_ROLLBACK_ONLY'}

    def _validate_commit(self, existing, identity, prepared_raw, copy_fact, current, earliest, deadline):
        row = decode(existing)
        published = row.get('commitPreparedNs')
        require(integer(published) and published <= deadline.check(), 'MOCK_COMMIT_CLOCK')
        first = row.get('firstFreshCut')
        second = row.get('secondFreshCut')
        self._cut_matches(first, current, earliest, published)
        self._cut_matches(second, current, first['endedNs'], published)
        require(published - first['startedNs'] < DEADLINE_NS and
                existing == canonical(self._commit_body(identity, prepared_raw, copy_fact, first, second, published)),
                'MOCK_EXACT_ORIGINAL_COMMIT')
        return row

    def recover(self, fence):
        deadline = Deadline(self.now)
        with self._locked(deadline) as (source, sidecar, watermarks, namespace):
            anchor, witness = self._inputs(source, deadline)
            original_fence = self._read_fence(sidecar, anchor, witness, deadline)
            require(type(fence) is dict and canonical(fence) == canonical(original_fence), 'MOCK_EXACT_EXTERNAL_FENCE_REQUIRED')
            identity = self._identity(anchor, original_fence)
            fence_marker_fact = self._read_marker(watermarks, 'fence', identity, canonical(original_fence))
            first, journal = self._cut(source, sidecar, namespace, anchor, witness, original_fence, deadline)
            earliest = original_fence['createdNs']
            prepare = owned_read(sidecar, 'prepare.json', MAX_JSON, readonly=True, missing=True)
            copy = owned_read(sidecar, 'original.aj02', len(MAGIC), readonly=True, missing=True)
            commit = owned_read(sidecar, 'commit.json', MAX_JSON, readonly=True, missing=True)
            prepare_marker = owned_read(watermarks, 'prepare-watermark.json', MAX_JSON, readonly=True, missing=True)
            commit_marker = owned_read(watermarks, 'commit-watermark.json', MAX_JSON, readonly=True, missing=True)
            require((prepare is not None or copy is None and commit is None and prepare_marker is None)
                    and (copy is None or prepare_marker is not None)
                    and (commit_marker is None or commit is not None and prepare_marker is not None)
                    and (commit is None or copy is not None and prepare_marker is not None),
                    'MOCK_SIDECAR_ROLLBACK_OR_INVALID_PHASE')
            if prepare is None:
                prepared_raw = canonical(self._prepare_body(identity, first, deadline.check()))
                prepared_fact = self._write(sidecar, 'prepare.json', prepared_raw, deadline)
            else:
                prepared_raw, prepared_fact = prepare
                row = decode(prepared_raw)
                prepared = row.get('preparedNs')
                original = row.get('firstOriginalCut')
                require(integer(prepared) and prepared <= first['endedNs'], 'MOCK_PREPARE_CLOCK')
                self._cut_matches(original, first, earliest, prepared)
                require(prepared_raw == canonical(self._prepare_body(identity, original, prepared)),
                        'MOCK_EXACT_PREPARE_SAME_HEAD_OWNER_FENCE')
                self._reconfirm_durable(sidecar, 'prepare.json', prepared_fact, deadline)
            prepare_marker_fact = self._marker(watermarks, 'prepare', identity, prepared_raw, deadline)
            if copy is None:
                self._write(sidecar, 'original.aj02', journal, deadline)
                copy = owned_read(sidecar, 'original.aj02', len(MAGIC), readonly=True)
            else:
                require(copy[0] == journal, 'MOCK_RETAINED_COPY_CHANGED')
                self._reconfirm_durable(sidecar, 'original.aj02', copy[1], deadline)
            require(copy[0] == journal, 'MOCK_RETAINED_COPY_CHANGED')
            second, again = self._cut(source, sidecar, namespace, anchor, witness, original_fence, deadline)
            self._cut_matches(first, second, earliest, second['startedNs'])
            require(again == journal, 'MOCK_TWO_ORIGINAL_CUT_BYTES')
            self.fault('before-commit-publication')
            self._source_still_at_cut(source, sidecar, namespace, anchor, witness, original_fence, second, deadline)
            require(owned_read(sidecar, 'original.aj02', len(MAGIC), readonly=True) == copy,
                    'MOCK_RETAINED_COPY_CHANGED')
            if commit is None:
                result = self._commit_body(identity, prepared_raw, copy[1], first, second, deadline.check())
                committed_raw = canonical(result)
                committed_fact = self._write(sidecar, 'commit.json', committed_raw, deadline)
            else:
                committed_raw, committed_fact = commit
                result = self._validate_commit(committed_raw, identity, prepared_raw, copy[1], second, earliest, deadline)
                self._reconfirm_durable(sidecar, 'commit.json', committed_fact, deadline)
            def validate_publication():
                self._source_still_at_cut(source, sidecar, namespace, anchor, witness, original_fence, second, deadline)
                require(owned_read(sidecar, 'original.aj02', len(MAGIC), readonly=True) == copy
                        and owned_read(sidecar, 'prepare.json', MAX_JSON, readonly=True) == (prepared_raw, prepared_fact)
                        and owned_read(sidecar, 'commit.json', MAX_JSON, readonly=True) == (committed_raw, committed_fact),
                        'MOCK_DURABLE_RESULT_CHANGED')

            validate_publication()
            commit_marker_fact = self._marker(watermarks, 'commit', identity, committed_raw, deadline)
            validate_publication()
            for phase, row, fact in (('fence', canonical(original_fence), fence_marker_fact),
                                     ('prepare', prepared_raw, prepare_marker_fact), ('commit', committed_raw, commit_marker_fact)):
                require(self._read_marker(watermarks, phase, identity, row) == fact,
                        'MOCK_WATERMARK_PUBLICATION_IDENTITY_CHANGED')
            deadline.check()
            return result

    def verify_receipt(self, expected_receipt_sha):
        """Read back an externally remembered terminal custody receipt offline."""
        require(matches(expected_receipt_sha, HASH), 'MOCK_EXTERNAL_RECEIPT_SHA_REQUIRED')
        deadline = Deadline(self.now)
        with self._locked(deadline, create_lock=False) as (_, sidecar, watermarks, namespace):
            committed_raw, _ = owned_read(sidecar, 'commit.json', MAX_JSON, readonly=True)
            require(sha(committed_raw) == expected_receipt_sha, 'MOCK_EXTERNAL_RECEIPT_SHA_MISMATCH')
            result = decode(committed_raw)
            identity = result.get('identity')
            require(type(identity) is dict and identity.get('scope') == SCOPE
                    and identity.get('anchorSHA256') == self.anchor_sha
                    and identity.get('supervisorSHA256') == self.supervisor_sha,
                    'MOCK_OFFLINE_RECEIPT_ANCHOR')
            prepared_raw, _ = owned_read(sidecar, 'prepare.json', MAX_JSON, readonly=True)
            copy_raw, copy_fact = owned_read(sidecar, 'original.aj02', len(MAGIC), readonly=True)
            require(copy_raw == MAGIC and committed_raw == canonical(self._commit_body(
                identity, prepared_raw, copy_fact, result['firstFreshCut'], result['secondFreshCut'],
                result['commitPreparedNs'])), 'MOCK_OFFLINE_EXACT_RETAINED_COPY_AND_RECEIPT')
            for phase, row in (('fence', canonical(identity['fence'])), ('prepare', prepared_raw), ('commit', committed_raw)):
                self._read_marker(watermarks, phase, identity, row)
            namespace()
            deadline.check()
            return result
