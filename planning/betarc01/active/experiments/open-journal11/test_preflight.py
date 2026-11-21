"""Original cold positives and bounded protocol mocks for the offline tool."""
import base64
import copy
import io
import json
from pathlib import Path
import shutil
import signal
import tarfile
import tempfile
import unittest
from unittest.mock import patch

import preflight as audit

ORPHAN = '08774b1ad5e0452abbf1f6ebf17c11b2'
ZERO = '0' * 64
NEW = '9' * 32


def pins(name):
    return audit.decode((audit.HERE / ('pins-' + name + '.json')).read_bytes())


def ref(path):
    raw = path.read_bytes()
    return {'path': str(path), 'bytes': len(raw), 'sha256': audit.sha(raw)}


def append(index, kind, *fields):
    rows = index.splitlines()
    previous = rows[-1].split(b'\t')[-1].decode('ascii')
    body = '\t'.join((str(len(rows)), previous, kind,
                      base64.b64encode('\t'.join(fields).encode('ascii')).decode('ascii'))).encode('ascii')
    head = audit.sha(body)
    return index + body + b'\t' + head.encode('ascii') + b'\n', head


def close(index, generation, disposition='UNUSED'):
    return append(index, 'CLOSE', generation, '0', str(len(audit.MAGIC)), ZERO, disposition, audit.sha(audit.MAGIC), ZERO)


class OfflinePreflight(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory(prefix='open11-owned-', dir=audit.HERE)
        self.addCleanup(scratch.cleanup)
        self.repo = Path(scratch.name)

    def model(self, base, alter, *, drop=(), extra=None):
        current = pins(base)
        original = Path(current['originalTar']['path'])
        candidate = current['candidateSHA256']
        candidate_relative = Path(audit.NATIVE_ROOT) / candidate / 'candidate.json'
        target = self.repo / candidate_relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(audit.REPO / candidate_relative, target)
        archive = self.repo / 'evidence/betarc01/receiver-original.json'
        archive.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(current['archiveReceivers'][0]['path'], archive)
        current.update(scope='OFFLINE_ORIGINAL_OBSERVATION', archiveReceivers=[ref(archive)])
        output = self.repo / 'evidence/betarc01/g900/sessions/beta-rc01-model/native-closed.tar'
        output.parent.mkdir(parents=True, exist_ok=True)
        with tarfile.open(original, 'r:') as source, tarfile.open(output, 'w:', format=tarfile.GNU_FORMAT) as target_tar:
            for member in source:
                if member.name in drop:
                    continue
                data = source.extractfile(member).read() if member.isfile() else None
                if member.name == audit.INDEX:
                    data, head = alter(data)
                    current['expectedRegistryHead'] = head
                    member.size = len(data)
                target_tar.addfile(member, io.BytesIO(data) if data is not None else None)
            for name, data in (extra or {}).items():
                member = tarfile.TarInfo(name)
                member.uid = member.gid = 10141
                member.mode = 0o600
                member.size = len(data)
                target_tar.addfile(member, io.BytesIO(data))
        current['originalTar'] = ref(output)
        report = output.parents[2] / 'reports/native-closed-inputs-01.json'
        report.parent.mkdir(exist_ok=True)
        report.write_bytes(audit.canonical({'format': 'aeris-root-closed-native-inputs', 'version': 1,
                                           'candidateSHA256': candidate, 'tar': current['originalTar'],
                                           'authorityRestorable': False}) + b'\n')
        current['captureOriginal'] = ref(report)
        return current

    def test_actual_g109_original_cold_open_blocks_all_six(self):
        result = audit.evaluate(pins('g109'))
        self.assertEqual(result['status'], 'BLOCKED_DIRECT_OPEN_OR_UNRESOLVED')
        self.assertEqual(len(result['directMembers']), 6)
        self.assertEqual([m['generation'] for m in result['directMembers'] if m['registryDisposition'] == 'OPEN'], [ORPHAN])
        self.assertEqual(result['sourceClosedStatusReplay'], 'NOT_RUN_BLOCKED_BY_REGISTRY')
        self.assertFalse(result['archiveAuthorized'])

    def test_actual_m801_two_source_closed_g105_generations(self):
        with patch.object(audit, 'verify_archive_index_rc01', wraps=audit.verify_archive_index_rc01) as verifier:
            result = audit.evaluate(pins('m801'))
        self.assertEqual(verifier.call_args.kwargs['require_selected_closed'],
                         [m['generation'] for m in result['directMembers']])
        self.assertEqual(result['scope'], 'HISTORICAL_M801_OBSERVATION')
        self.assertTrue(result['status'].startswith('OFFLINE_ALL_DIRECT_'))
        self.assertEqual(len(result['directMembers']), 2)
        self.assertTrue(all(m['originalSourceCloseVerified'] for m in result['directMembers']))
        self.assertFalse(result['archiveAuthorized'] or result['liveDeviceStateEstablished'])

    def test_valid_chain_synthetic_close_cannot_replace_source_close(self):
        current = self.model('g109', lambda index: close(index, ORPHAN))
        self.assertEqual(audit.evaluate(current, repo=self.repo)['status'], 'UNKNOWN_MISSING_ORIGINAL_SOURCE_CLOSE')

    def test_explicit_unresolved_close_is_still_blocked(self):
        current = self.model('g109', lambda index: close(index, ORPHAN, 'UNRESOLVED'))
        result = audit.evaluate(current, repo=self.repo)
        self.assertEqual(result['status'], 'BLOCKED_DIRECT_OPEN_OR_UNRESOLVED')
        self.assertEqual(result['directMembers'][0]['registryDisposition'], 'UNRESOLVED')

    def test_stale_valid_ancestor_head_and_missing_member_refused(self):
        current = self.model('g109', lambda index: close(index, ORPHAN))
        current['expectedRegistryHead'] = pins('g109')['expectedRegistryHead']
        with self.assertRaisesRegex(ValueError, 'ACTUAL_TERMINAL'):
            audit.evaluate(current, repo=self.repo)
        reduced = self.model('g109', lambda index: (index, pins('g109')['expectedRegistryHead']),
                             drop=('files/product-input01/' + ORPHAN + '.aj02',))
        with self.assertRaisesRegex(ValueError, 'ALL_ORIGINAL_MEMBER_SET'):
            audit.evaluate(reduced, repo=self.repo)

    def test_pending_registry_and_recover_option_refused(self):
        current = self.model('g109', lambda index: append(index, 'GEN_BEGIN', NEW))
        with self.assertRaisesRegex(ValueError, 'INDEX_PENDING'):
            audit.evaluate(current, repo=self.repo)
        would_archive = self.model('g109', lambda index: append(
            index, 'ARCHIVE_BEGIN', 'd' * 64, '1', ORPHAN, str(len(audit.MAGIC)),
            audit.sha(audit.MAGIC), 'UNUSED', ZERO))
        with self.assertRaisesRegex(ValueError, 'INDEX_ARCHIVE_ORIGINAL_BINDING'):
            audit.evaluate(would_archive, repo=self.repo)
        current = pins('g109')
        current['operation'] = 'RECOVER'
        with self.assertRaisesRegex(ValueError, 'EXACT_OFFLINE_PINS_SCHEMA'):
            audit.evaluate(current)

    def test_source_ids_wrong_capture_wrong_tar_and_scope_refused(self):
        for key, value in [('nativeSourceSHA256', ZERO), ('nativeAPKSHA256', ZERO),
                           ('candidateSHA256', pins('m801')['candidateSHA256']),
                           ('scope', 'HISTORICAL_M801_OBSERVATION')]:
            current = pins('g109')
            current[key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                audit.evaluate(current)
        current = pins('g109')
        current['originalTar']['sha256'] = ZERO
        with self.assertRaisesRegex(ValueError, 'ORIGINAL_CAPTURE_EXACT_TAR_JOIN'):
            audit.evaluate(current)

    def test_source_store_digest_mismatch_fails_before_positive(self):
        current = pins('m801')
        current['sourceStores'][0]['storeSHA256'] = ZERO
        with self.assertRaisesRegex(ValueError, 'ORIGINAL_STATUS_STORE_SHA'):
            audit.evaluate(current)

    def test_positive_model_runs_original_registry_tar_and_closed_status_join(self):
        historical = pins('m801')
        native = audit.expected_manifest(audit.REPO, historical['candidateSHA256'])['native']
        originals = audit._verified_original_rows(audit.REPO, historical['sourceStores'], native)
        model = copy.deepcopy(originals[-1][1])
        model['pid'] = 11111
        model['processEpoch'] = 'a' * 32
        model['requestNonce'] = 'b' * 32
        model['input'].update(processEpoch=model['processEpoch'], producerKeyId='e' * 64)
        model['input']['journal']['generation'] = NEW
        raw = audit.canonical(model)
        name = 'files/product-observations01/status-' + model['requestNonce'] + '.json'

        def registry(index):
            index, begin = append(index, 'GEN_BEGIN', NEW)
            index, _ = append(index, 'GEN_COMMIT', begin, NEW, str(len(audit.MAGIC)), ZERO, '65055', '200001')
            return close(index, NEW)

        current = self.model('m801', registry, extra={'files/product-input01/' + NEW + '.aj02': audit.MAGIC, name: raw})
        current['sourceStores'] = historical['sourceStores']
        evidence = originals + [(historical['candidateSHA256'], model, raw)]
        with patch.object(audit, '_verified_original_rows', return_value=evidence):
            result = audit.evaluate(current, repo=self.repo)
        self.assertEqual(result['status'], 'OFFLINE_ALL_DIRECT_UNUSED_CLOSED_EVIDENCE_ELIGIBLE_FOR_REVIEW')
        self.assertFalse(result['archiveAuthorized'])
        self.assertEqual(len(result['directMembers']), 3)
        # Rebinding real closed DTO to a different generation or changing its
        # nonce does not create that generation's original captured bytes.
        model['requestNonce'] = originals[-1][1]['requestNonce']
        graft = originals + [(historical['candidateSHA256'], model, audit.canonical(model))]
        with patch.object(audit, '_verified_original_rows', return_value=graft), self.assertRaisesRegex(ValueError, 'NOT_IN_PINNED_TAR'):
            audit.evaluate(current, repo=self.repo)


if __name__ == '__main__':
    signal.alarm(20)
    unittest.main(verbosity=2)
