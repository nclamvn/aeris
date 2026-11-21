"""Detached G109-shape fixtures. No Android, ADB, archive, or production writes."""
import base64
import fcntl
import io
import os
from pathlib import Path
import signal
import subprocess
import sys
import tarfile
import tempfile
import time
import unittest

import recovery as r

G109 = r.decode((r.HERE.parent / 'open-journal11/pins-g109.json').read_bytes())
GENERATION = '08774b1ad5e0452abbf1f6ebf17c11b2'
OWNER = {'bootUUID': 'aabbccdd-1000-4000-8000-000000000001', 'pid': 2113, 'startedNs': 500,
         'processEpoch': 'a' * 32, 'keyId': 'b' * 64}
NOW = 10_000_000_000


def append(index, kind, *fields):
    rows = index.splitlines()
    previous = rows[-1].split(b'\t')[-1].decode('ascii')
    payload = base64.b64encode('\t'.join(fields).encode('ascii')).decode('ascii')
    body = '\t'.join((str(len(rows)), previous, kind, payload)).encode('ascii')
    head = r.sha(body)
    return index + body + b'\t' + head.encode('ascii') + b'\n', head


class Fixture:
    def __init__(self, root, *, change_index=None, change_status=None, change_witness=None,
                 now=lambda: NOW, observed_ns=NOW - 1):
        self.root, self.now = Path(root), now
        self.source = self.root / 'source'
        self.sidecar = self.root / 'sidecar'
        self.witness = self.root / 'witness'
        for directory in (self.source, self.sidecar, self.witness):
            directory.mkdir()
        original = Path(G109['originalTar']['path']).read_bytes()
        self.assert_original(original, G109['originalTar'])
        receiver = Path(G109['archiveReceivers'][0]['path']).read_bytes()
        self.assert_original(receiver, G109['archiveReceivers'][0])
        source_ids = {'candidateSHA256': G109['candidateSHA256'], 'apkSHA256': G109['nativeAPKSHA256'],
                      'sourceSHA256': G109['nativeSourceSHA256']}
        with tarfile.open(fileobj=io.BytesIO(original), mode='r:') as src:
            index = src.extractfile(r.INDEX).read()
            head = G109['expectedRegistryHead']
            if change_index:
                index, head = change_index(index)
            owner = OWNER.copy()
            identity = {'version': 1, 'scope': r.SCOPE, 'generation': GENERATION, 'producer': owner}
            status = dict(identity, format='aeris-open12-mock-original-open-status', registryHead=head,
                          journalBytes=len(r.MAGIC), journalRecords=0, journalHead=r.ZERO,
                          journalSHA256=r.sha(r.MAGIC), journalDisposition='OPEN', closed=False,
                          appendPending=False, unknownOutcome=False, authorityRestorable=False, **source_ids)
            if change_status:
                status.update(change_status)
            status_raw = r.canonical(status)
            tar_output = io.BytesIO()
            with tarfile.open(fileobj=tar_output, mode='w:', format=tarfile.GNU_FORMAT) as dst:
                for member in src:
                    data = src.extractfile(member).read() if member.isfile() else None
                    if member.name == r.INDEX:
                        data = index
                        member.size = len(data)
                    dst.addfile(member, io.BytesIO(data) if data is not None else None)
                member = tarfile.TarInfo('files/open12-mock-source-status.json')
                member.uid = member.gid = 10141
                member.mode = 0o600
                member.size = len(status_raw)
                dst.addfile(member, io.BytesIO(status_raw))
        tar = tar_output.getvalue()
        anchor = dict(identity, format='aeris-open12-mock-source-anchor', registryHead=head,
                      registrySHA256=r.sha(index), tarSHA256=r.sha(tar), tarBytes=len(tar), statusSHA256=r.sha(status_raw),
                      archiveReceiverSHA256=r.sha(receiver), **source_ids)
        witness = dict(identity, format='aeris-open12-mock-supervisor-death', supervisorEpoch='c' * 32,
                       currentBootUUID='aabbccdd-1000-4000-8000-000000000002', observedNs=observed_ns,
                       fenceNonce='d' * 32, producerConfirmedDead=True, activeWriters=0,
                       independentWitness='MOCK_SUPERVISOR_DISTINCT_FROM_STATUS_PRODUCER')
        if change_witness:
            witness.update(change_witness)
        files = {'anchor.json': r.canonical(anchor), 'supervisor.json': r.canonical(witness), 'journal.aj02': r.MAGIC,
                 'registry.aj17': index, 'status.json': status_raw, 'archive-receiver.json': receiver, 'original.tar': tar}
        for name, data in files.items():
            (self.source / name).write_bytes(data)
        self.anchor_sha, self.supervisor_sha = r.sha(files['anchor.json']), r.sha(files['supervisor.json'])

    @staticmethod
    def assert_original(raw, ref):
        if len(raw) != ref['bytes'] or r.sha(raw) != ref['sha256']:
            raise ValueError('DETACHED_FIXTURE_ORIGINAL_MISMATCH')

    def open(self, *, fault=None):
        return r.MockRecovery(self.root, anchor_sha=self.anchor_sha, supervisor_sha=self.supervisor_sha,
                              now=self.now, fault=fault)

    def source_facts(self):
        return {p.name: (r.file_fact(p.stat()), r.sha(p.read_bytes())) for p in self.source.iterdir()}

    def swap(self, path, data=None):
        replacement = self.root / 'new-owned-file'
        replacement.write_bytes(path.read_bytes() if data is None else data)
        replacement.chmod(path.stat().st_mode & 0o777)
        os.replace(replacement, path)


class RecoveryTests(unittest.TestCase):
    def fixture(self, **kwargs):
        scratch = tempfile.TemporaryDirectory(prefix='open12-mock-', dir=r.HERE)
        self.addCleanup(scratch.cleanup)
        return Fixture(scratch.name, **kwargs)

    def test_byte_exact_custody_is_idempotent_and_non_authoritative(self):
        f = self.fixture()
        before = f.source_facts()
        owner = f.open()
        self.assertEqual(owner.producer_write_probe(GENERATION, OWNER),
                         {'mockProbeOnly': True, 'fencePresent': False, 'writeAuthorityGranted': False})
        fence = owner.fence()
        with self.assertRaisesRegex(ValueError, 'PERSISTENT_GENERATION_FENCED'):
            f.open().producer_write_probe(GENERATION, OWNER)
        result = owner.recover(fence)
        self.assertEqual(result['disposition'], 'INTERRUPTED_PRESERVED')
        self.assertEqual(result['preservationCreditConsumed'], 1)
        self.assertTrue(result['activeJournalQuotaStillCounted'])
        for field in ('originalCloseProven', 'archiveEligible', 'archiveAuthorized', 'authorityRestorable', 'flightAcceptance'):
            self.assertIs(result[field], False)
        self.assertEqual(result['firstFreshCut']['sourceJournal'], result['secondFreshCut']['sourceJournal'])
        self.assertEqual((f.sidecar / 'original.aj02').read_bytes(), r.MAGIC)
        self.assertEqual((f.sidecar / 'original.aj02').stat().st_mode & 0o777, 0o444)
        self.assertEqual(before, f.source_facts())
        raw = (f.sidecar / 'commit.json').read_bytes()
        self.assertEqual(f.open().fence(), fence)
        self.assertEqual(f.open().recover(fence), result)
        self.assertEqual((f.sidecar / 'commit.json').read_bytes(), raw)
        self.assertEqual(f.open().verify_receipt(r.sha(raw)), result)
        f.swap(f.source / 'journal.aj02')
        with self.assertRaisesRegex(ValueError, 'CUT'):
            f.open().recover(fence)
        self.assertEqual(f.open().verify_receipt(r.sha(raw)), result)

    def test_untrusted_death_clock_pid_reuse_and_external_proofs_refused(self):
        for changed in ({'producerConfirmedDead': False}, {'activeWriters': 1}, {'activeWriters': False},
                        {'observedNs': NOW + 1}, {'currentBootUUID': OWNER['bootUUID']},
                        {'producer': dict(OWNER, startedNs=501, processEpoch='e' * 32)}):
            with self.subTest(changed=changed):
                f = self.fixture(change_witness=changed)
                with self.assertRaisesRegex(ValueError, 'INDEPENDENT_DEATH'):
                    f.open().fence()
                self.assertFalse((f.sidecar / 'fence.json').exists())
        stale = self.fixture(observed_ns=NOW - r.DEATH_WITNESS_MAX_AGE_NS - 1)
        with self.assertRaisesRegex(ValueError, 'DEATH_WITNESS_STALE'):
            stale.open().fence()
        good = self.fixture()
        with self.assertRaisesRegex(ValueError, 'EXTERNAL_ANCHOR'):
            r.MockRecovery(good.root, anchor_sha=r.ZERO, supervisor_sha=good.supervisor_sha).fence()
        fence = good.open().fence()
        with self.assertRaisesRegex(ValueError, 'EXTERNAL_FENCE'):
            good.open().recover(dict(fence, fenceNonce='e' * 32))
        self.assertFalse((good.sidecar / 'prepare.json').exists())

    def test_source_semantic_and_wire_refusals(self):
        closed = lambda index: append(index, 'CLOSE', GENERATION, '0', str(len(r.MAGIC)), r.ZERO,
                                      'UNUSED', r.sha(r.MAGIC), r.ZERO)
        pending = lambda index: append(index, 'GEN_BEGIN', 'f' * 32)
        stale = lambda index: (index, index.splitlines()[-2].split(b'\t')[-1].decode('ascii'))
        cases = [({'change_index': closed}, 'NOT_UNTOUCHED_OPEN'), ({'change_index': pending}, 'INDEX_PENDING'),
                 ({'change_index': stale}, 'EXACT_TERMINAL_HEAD'),
                 ({'change_status': {'appendPending': True}}, 'ORIGINAL_OPEN_STATUS'),
                 ({'change_status': {'unknownOutcome': True}}, 'ORIGINAL_OPEN_STATUS'),
                 ({'change_status': {'closed': True}}, 'ORIGINAL_OPEN_STATUS'),
                 ({'change_status': {'producer': dict(OWNER, keyId='e' * 64)}}, 'ORIGINAL_OPEN_STATUS')]
        for args, reason in cases:
            with self.subTest(args=args):
                f = self.fixture(**args)
                fence = f.open().fence()
                with self.assertRaisesRegex(ValueError, reason):
                    f.open().recover(fence)
                self.assertFalse((f.sidecar / 'prepare.json').exists())
        for bad in (r.MAGIC[:-1], r.MAGIC + b'nonzero'):
            f = self.fixture()
            fence = f.open().fence()
            (f.source / 'journal.aj02').write_bytes(bad)
            with self.assertRaisesRegex(ValueError, 'HEADER_ONLY|BOUNDED_REGULAR'):
                f.open().recover(fence)

    def test_alias_and_source_drift_even_with_same_bytes(self):
        for mode in ('hardlink', 'symlink', 'before', 'after'):
            with self.subTest(mode=mode):
                f = self.fixture()
                fence = f.open().fence()
                journal = f.source / 'journal.aj02'
                if mode == 'hardlink':
                    os.link(journal, f.root / 'alias')
                if mode == 'symlink':
                    journal.unlink()
                    journal.symlink_to(f.sidecar / 'original.aj02')
                point = {'before': 'before-commit-publication', 'after': 'commit.json:after-directory-fsync'}.get(mode)
                with self.assertRaises((ValueError, OSError)):
                    f.open(fault=lambda hook: f.swap(journal) if hook == point else None).recover(fence)
                self.assertFalse((f.witness / 'commit-watermark.json').exists())
                with self.assertRaises((ValueError, OSError)):
                    f.open().recover(fence)

    def test_last_fence_and_retained_copy_mutations_refused(self):
        for filename, point, data in (
                ('fence.json', 'before-commit-publication', None),
                ('fence.json', 'commit-watermark.json:after-directory-fsync', None),
                ('commit.json', 'commit.json:after-directory-fsync', None),
                ('original.aj02', 'commit-watermark.json:after-directory-fsync', b'x' * len(r.MAGIC))):
            with self.subTest(filename=filename, point=point):
                f = self.fixture()
                fence = f.open().fence()
                with self.assertRaisesRegex(ValueError, 'FENCE_LOST_OR_CHANGED|DURABLE_RESULT_CHANGED|DURABLE_PUBLICATION_IDENTITY_CHANGED'):
                    f.open(fault=lambda hook: f.swap(f.sidecar / filename, data) if hook == point else None).recover(fence)
                if filename == 'commit.json':
                    self.assertFalse((f.witness / 'commit-watermark.json').exists())
                    self.assertEqual(f.open().recover(fence)['preservationCreditConsumed'], 1)
                else:
                    with self.assertRaises((ValueError, OSError)):
                        f.open().recover(fence)

    def test_faults_preserve_originals_and_resume_one_credit(self):
        for point in ('prepare.json:after-file-fsync', 'prepare-watermark.json:after-directory-fsync',
                      'original.aj02:after-file-fsync', 'commit.json:after-file-fsync',
                      'commit.json:after-directory-fsync', 'commit-watermark.json:after-file-fsync'):
            with self.subTest(point=point):
                f = self.fixture()
                before = f.source_facts()
                fence = f.open().fence()
                def fail(hook):
                    if hook == point:
                        raise OSError('MOCK_INJECTED_POWER_LOSS')
                with self.assertRaisesRegex(OSError, 'MOCK_INJECTED_POWER_LOSS'):
                    f.open(fault=fail).recover(fence)
                original_prepare = (f.sidecar / 'prepare.json').read_bytes()
                result = f.open().recover(fence)
                self.assertEqual(result['preservationCreditConsumed'], 1)
                self.assertEqual((f.sidecar / 'prepare.json').read_bytes(), original_prepare)
                self.assertEqual(before, f.source_facts())
                self.assertEqual(f.open().recover(fence), result)

    def test_subprocess_crash_after_commit_file_before_directory_sync(self):
        f = self.fixture()
        before = f.source_facts()
        fence = f.open().fence()
        child = '''
import json, os, sys
from recovery import MockRecovery
def crash(point):
    if point == 'commit.json:after-file-fsync':
        os._exit(77)
MockRecovery(sys.argv[1], anchor_sha=sys.argv[2], supervisor_sha=sys.argv[3],
             now=lambda: 10000000000, fault=crash).recover(json.loads(sys.argv[4]))
'''
        result = subprocess.run([sys.executable, '-B', '-c', child, str(f.root), f.anchor_sha, f.supervisor_sha,
                                 r.canonical(fence).decode()], cwd=r.HERE, capture_output=True, timeout=5)
        self.assertEqual((result.returncode, result.stdout, result.stderr), (77, b'', b''))
        visible = (f.sidecar / 'commit.json').read_bytes()
        with self.assertRaises(FileNotFoundError):
            f.open().verify_receipt(r.sha(visible))
        accepted = f.open().recover(fence)
        self.assertEqual((f.sidecar / 'commit.json').read_bytes(), visible)
        self.assertEqual(f.open().verify_receipt(r.sha(visible)), accepted)
        self.assertEqual(before, f.source_facts())

    def test_sidecar_only_rollback_cannot_refence_or_repeat_credit(self):
        for terminal in (False, True):
            f = self.fixture()
            owner = f.open()
            fence = owner.fence()
            if terminal:
                owner.recover(fence)
            for path in f.sidecar.iterdir():
                if path.name != 'owner.lock':
                    path.unlink()
            with self.assertRaisesRegex(ValueError, 'PERSISTENT_FENCE_ROLLBACK'):
                f.open().fence()
            with self.assertRaisesRegex(ValueError, 'PERSISTENT_GENERATION_FENCED'):
                f.open().producer_write_probe(GENERATION, OWNER)
            with self.assertRaises(FileNotFoundError):
                f.open().recover(fence)
        f = self.fixture()
        fence = f.open().fence()
        f.open().recover(fence)
        (f.sidecar / 'commit.json').unlink()
        with self.assertRaisesRegex(ValueError, 'SIDECAR_ROLLBACK'):
            f.open().recover(fence)

    def test_exclusive_lock_and_attempt_deadlines(self):
        f = self.fixture()
        fd = os.open(f.sidecar / 'owner.lock', os.O_RDWR | os.O_CREAT, 0o600)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            started = time.monotonic()
            with self.assertRaisesRegex(TimeoutError, 'LOCK_DEADLINE_100MS'):
                f.open().fence()
            self.assertLess(time.monotonic() - started, .5)
            self.assertFalse((f.sidecar / 'fence.json').exists())
        finally:
            os.close(fd)
        clock = [NOW]
        f = self.fixture(now=lambda: clock[0])
        fence = f.open().fence()
        def slow(point):
            if point == 'original.aj02:after-directory-fsync':
                clock[0] += r.DEADLINE_NS
        with self.assertRaisesRegex(TimeoutError, 'ATTEMPT_DEADLINE_2S'):
            f.open(fault=slow).recover(fence)
        self.assertFalse((f.sidecar / 'commit.json').exists())
        self.assertEqual(f.open().recover(fence)['preservationCreditConsumed'], 1)

if __name__ == '__main__':
    signal.alarm(20)
    unittest.main(verbosity=2)
