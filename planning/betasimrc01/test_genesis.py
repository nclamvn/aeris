"""Readonly regression on actual historical bytes; never new-release credit."""
import copy
import hashlib
import json
import os
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
os.environ['AERIS_REPOSITORY_ROOT'] = str(ROOT)
sys.path.insert(0, str(ROOT/'planning/betaandroid01/runtime/source'))
from aeris_runtime.status15_reader import command
from planning.betasimrc01.genesis import derive


class OriginalGenesis(unittest.TestCase):
    def setUp(self):
        p = ROOT/'evidence/betarc01/m1905/reports/fresh-install-cold-verification.json'
        self.report = json.loads(p.read_bytes())
        self.root = p.parent
        self.store = p.parents[1]/'sessions/beta-rc01-fresh-install01/android-api'
        self.candidate = self.report['candidateSHA256']
        self.directory = ROOT/'evidence/nativejournal17/candidates'/self.candidate
        self.manifest = json.loads((self.directory/'candidate.json').read_bytes())

    def proof(self, ref):
        self.assertIn(ref['name'], ('fresh-install-intent.json', 'fresh-registry17-authorization.json'))
        b = (self.root/ref['name']).read_bytes()
        self.assertEqual(hashlib.sha256(b).hexdigest(), ref['sha256'])
        return b

    def run_derive(self, report=None, reader=None, **changes):
        args = dict(candidate=self.candidate, candidate_path=self.directory,
                    certificate_sha='3b3652341ec954f4640892e73df124f41cbb0efc81ace1d6ba83cfdddd319800',
                    profile_sha=self.report['profileSHA256'],
                    profile_proof_sha=self.report['ownedProfileProofSHA256'],
                    adb='/opt/homebrew/share/android-commandlinetools/platform-tools/adb',
                    read_command=reader or (lambda ref: command(self.store, ref)), read_proof=self.proof)
        args.update(changes)
        return derive(report or self.report, self.manifest, **args)

    def test_actual_historical_originals_derive_same_anchor_not_beta_credit(self):
        got = self.run_derive()
        self.assertEqual(got['registryHead'], self.report['registryHead'])
        self.assertEqual(got['originalCommands'], 32)
        self.assertFalse(got['flightAcceptance'])
        self.assertFalse(got['oldGenesisBindingRequired'])

    def test_old_installer_cannot_qualify_another_candidate(self):
        with self.assertRaises(ValueError): self.run_derive(candidate='0'*64)

    def test_substituted_profile(self):
        with self.assertRaises(ValueError): self.run_derive(profile_sha='0'*64)

    def test_substituted_certificate(self):
        with self.assertRaises(ValueError): self.run_derive(certificate_sha='0'*64)

    def test_uid_cannot_come_from_summary_only(self):
        report = copy.deepcopy(self.report)
        report['privateUID'] += 1
        with self.assertRaises(ValueError): self.run_derive(report)

    def test_head_cannot_come_from_summary_only(self):
        report = copy.deepcopy(self.report)
        report['registryHead'] = '0'*64
        with self.assertRaises(ValueError): self.run_derive(report)

    def test_missing_command_cannot_pass(self):
        report = copy.deepcopy(self.report)
        report['originals'].pop()
        with self.assertRaises(ValueError): self.run_derive(report)

    def test_partial_capture_rejected(self):
        def reader(ref):
            row, argv, remote, out = command(self.store, ref)
            return {**row, 'captureComplete':False}, argv, remote, out
        with self.assertRaises(ValueError): self.run_derive(reader=reader)

    def test_wrong_device_rejected(self):
        def reader(ref):
            row, argv, remote, out = command(self.store, ref)
            return row, [argv[0], '-s', 'other-device', *argv[3:]], remote, out
        with self.assertRaises(ValueError): self.run_derive(reader=reader)

    def test_clock_reversal_rejected(self):
        def reader(ref):
            row, argv, remote, out = command(self.store, ref)
            return {**row, 'endedHostNs':row['startedHostNs']-1}, argv, remote, out
        with self.assertRaises(ValueError): self.run_derive(reader=reader)

    def test_actual_tar_corruption_rejected(self):
        target = next(r['ref']['sha256'] for r in self.report['originals'] if r['name']=='initial-private-tar')
        def reader(ref):
            row, argv, remote, out = command(self.store, ref)
            if ref['sha256'] == target: out = out[:-1] + b'\x01'
            return row, argv, remote, out
        with self.assertRaises(ValueError): self.run_derive(reader=reader)


if __name__ == '__main__': unittest.main()
