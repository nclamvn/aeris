"""Corruption, exact role scope and guard-boundary tests against held data."""
import copy
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
import unittest
import warnings
from zipfile import ZIP_DEFLATED, ZipFile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from check import OLD_LEDGER, prepare_lineage
from polygon_capsule import ESCROW, canonical, sha, unpack
from policy import admit_capacity, disk_requirements
from read_selected import BASE_PATH, BUNDLE, base_manifest

DIGEST = '7b296a48839b3ede4fcbdf023ef4acd33f478c5c527fb524d312c96615e89f6e'


def recode(entries):
    out = BytesIO()
    with warnings.catch_warnings(), ZipFile(out, 'w', compression=ZIP_DEFLATED) as dst:
        warnings.simplefilter('ignore', UserWarning)
        for key, raw in entries:
            dst.writestr(key, raw)
    return out.getvalue()


class A0Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = base_manifest()
        cls.raw = BUNDLE.read_bytes()
        cls.seal, cls.source, _ = unpack(cls.raw, DIGEST, BASE_PATH, cls.base)
        with ZipFile(BytesIO(cls.raw)) as package:
            cls.parts = {key: package.read(key) for key in package.namelist()}

    def modified(self, *, manifest=None, delta=None):
        parts = dict(self.parts)
        m = copy.deepcopy(manifest or self.seal)
        if delta is not None:
            parts['changes.json'] = canonical(delta)
            m['members']['changes.json'] = sha(parts['changes.json'])
        parts['manifest.json'] = canonical(m)
        return recode(parts.items())

    def test_original_source_and_profile_replay(self):
        self.assertEqual(len(self.source), 19)
        self.assertEqual(self.seal['resolved'], {k: sha(v) for k, v in self.source.items()})
        child = subprocess.run([sys.executable, '-I', '-S', '-B', str(HERE / 'read_selected.py'), DIGEST],
                               capture_output=True, text=True, timeout=25, check=True)
        self.assertEqual(len(json.loads(child.stdout)['exercisedImports']), 4)

    def test_tamper(self):
        with self.assertRaisesRegex(ValueError, 'SHA_AND_BOUND'):
            unpack(self.raw[:-1], DIGEST, BASE_PATH, self.base)

    def test_duplicate(self):
        raw = recode([*self.parts.items(), ('manifest.json', self.parts['manifest.json'])])
        with self.assertRaisesRegex(ValueError, 'EXACT_MEMBER_SET'):
            unpack(raw, sha(raw), BASE_PATH, self.base)

    def test_unfunded_role(self):
        m = copy.deepcopy(self.seal)
        m['roles'][-1] = ['corridor', 'r902', 180]
        raw = self.modified(manifest=m)
        with self.assertRaisesRegex(ValueError, 'EXACT_STAGE_ROLES'):
            unpack(raw, sha(raw), BASE_PATH, self.base)

    def test_bad_delta_range(self):
        delta = json.loads(self.parts['changes.json'])
        delta['aeris_runtime/host_health.py'][0][1] = 10**9
        raw = self.modified(delta=delta)
        with self.assertRaisesRegex(ValueError, 'DELTA_RANGE'):
            unpack(raw, sha(raw), BASE_PATH, self.base)

    def test_preimage_drift(self):
        new_base = copy.deepcopy(self.base)
        new_base['sourceSHA256']['aeris_runtime/host_health.py'] = '0' * 64
        with self.assertRaisesRegex(ValueError, 'DELTA_BASE_DRIFT'):
            unpack(self.raw, DIGEST, BASE_PATH, new_base)

    def test_lineage_pinned_and_compact(self):
        raw = OLD_LEDGER.read_bytes()
        proposal = prepare_lineage(raw, DIGEST, self.seal['rolePlan'], ESCROW, 20480)
        self.assertLessEqual(len(canonical(proposal)), 768)
        self.assertEqual((proposal['quarantinedLeases'], proposal['quarantinedBytes'],
                          proposal['refundBytes'], proposal['writerAuthority']), (7, 1150976, 0, False))
        with self.assertRaisesRegex(ValueError, 'LINEAGE_ORIGINAL_ANCHOR'):
            prepare_lineage(raw + b' ', DIGEST, self.seal['rolePlan'], ESCROW, 20480)

    def budget(self):
        from aeris_runtime.integrated_release import roles
        from aeris_runtime.policy import case_budget
        from aeris_runtime.resource_model import project_funding
        from aeris_runtime.startup_budget import assess
        ledger = json.loads(OLD_LEDGER.read_bytes())
        old = roles()
        patched = json.loads(self.source['aeris_runtime/assets/release-plan-h13.json'])['roles']
        declared = {k: patched[k] for k in old}
        short, long = (case_budget(maximum_seconds=v) for v in (180, 760))
        req = disk_requirements(short, long, declared)
        return dict(declared=declared, short=short, long=long, free=req['stageRequiredBytes'],
                    power={'AC': False, 'batteryPercent': 30}, existing_artifact=36646912,
                    capsule_allocated=28672, historical_review_allocation=53248,
                    metadata_actual=42774528, ledger=ledger, profile=assess('fresh-install'),
                    campaign_need=339968, registry_charge=20480, future_files=2228224,
                    project_funding=project_funding, diagnostics_old=1646592,
                    diagnostics_used=1646592, diagnostic_bound=148 * 1024)

    def test_capacity_at_exact_boundary_never_grants_writer(self):
        values = self.budget()
        result = admit_capacity(**values)
        self.assertTrue(result['capacityAdmitted'])
        self.assertFalse(result['writerAuthority'])
        self.assertEqual(result['metadata']['blockers'], ['FAILED_OWNERSHIP_RETAINED'])
        self.assertEqual(result['disk']['integratedRequiredBytes'], 35197598080)
        self.assertEqual(result['disk']['stageRequiredBytes'], 23115535360)
        values['free'] -= 1
        self.assertEqual(admit_capacity(**values)['capacityBlockers'], ['DISK_STAGE'])

    def test_capacity_denies_power_artifact_diagnostics(self):
        values = self.budget()
        values.update(power={'AC': False, 'batteryPercent': 29}, capsule_allocated=53249,
                      diagnostics_used=values['diagnostics_used'] + 4096)
        self.assertEqual(admit_capacity(**values)['capacityBlockers'],
                         ['POWER', 'ARTIFACT_STAGE', 'DIAGNOSTIC_STAGE'])


if __name__ == '__main__':
    unittest.main()
