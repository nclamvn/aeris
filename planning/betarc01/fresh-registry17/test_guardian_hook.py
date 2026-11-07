"""Mock the fresh owner's exact dispatch point without starting an actor."""

import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from admission import FRESH_ARTIFACT_CAP, MIB, assess_resources
from guarded_transport import sha, stage_guardian_hook, start_guardian


REPO = Path(__file__).resolve().parents[3]


class TestGuardianHook(unittest.TestCase):
    def test_derive_only_the_guardian_call(self):
        original = (REPO / "planning/betarc01/active/source/aeris_runtime/product_runtime.py").read_bytes()
        staged = stage_guardian_hook(original)
        compile(staged, "staged_product_runtime.py", "exec")
        self.assertNotIn(b";self.guardian.start(argv)\n", staged)
        self.assertIn(b".start_guardian(self,argv)\n", staged)
        with self.assertRaisesRegex(ValueError, "EXACT_GUARDIAN_HOOK_PREIMAGE"):
            stage_guardian_hook(staged)

    def test_resource_boundary_and_scope(self):
        reference = 12_663_480_960
        required = reference + (6144 + 32 - 512 + 2) * MIB
        short = {"categories": {"newIsolatedAPKAndArchiveReserve": 20 * MIB,
                                "globalMetadata": 100 * MIB, "nativeAVDAllocatedGrowth": 512 * MIB},
                 "floorBytes": 10240 * MIB, "maximumSeconds": 180, "admitted": True,
                 "actualFreeBytes": required, "requiredFreeBytes": reference}
        power = {"AC": True, "batteryPercent": 20}
        self.assertEqual(assess_resources(short, FRESH_ARTIFACT_CAP, power)["blockers"], [])
        self.assertEqual(assess_resources({**short, "actualFreeBytes": required - 1},
                                          FRESH_ARTIFACT_CAP + 1, {"AC": False, "batteryPercent": 29})["blockers"], [
            "FRESH_AVD_DISK_BELOW_BOOTSTRAP_REQUIREMENT", "FRESH_ARTIFACT_POOL_OVER_22_MIB",
            "POWER_BELOW_ENTRY_REQUIREMENT"])
        with self.assertRaisesRegex(ValueError, "ORIGINAL_GUARDS"):
            assess_resources({**short, "floorBytes": 9 * 1024 * MIB}, 0, power)

    def test_guardian_waits_for_persisted_current_proof(self):
        root = REPO / "evidence/betarc01/m1905"
        owner = SimpleNamespace(repo=REPO, root=root, spec_path=root / "profile.json",
                                artifacts=REPO / "evidence/nativejournal17/candidates", digest="1" * 64,
                                planning=REPO / "planning/betarc01", budget=Mock(), guardian=Mock(),
                                check_deadline=Mock(), spec={"AVD": "/mock/fresh.avd"})
        spec_raw = json.dumps(owner.spec).encode()
        owner.specSHA256 = sha(spec_raw)
        allocations = {"config.ini": {"device": 1, "inode": 2, "allocatedBytes": 4096}}
        baseline = json.dumps({"path": owner.spec["AVD"], "observedHostNs": 1,
                               "fileAllocations": allocations}).encode()
        profile = {"path": owner.spec["AVD"], "observedHostNs": 2, "fileAllocations": allocations}
        argv = [sys.executable, "-P", "-B", "-m", "aeris_runtime.emulator",
                "--spec", str(owner.spec_path), "--root", str(root / "guardian"),
                "--campaign", str(root / "campaign-clock.json"), "--evidence", str(root),
                "--planning", str(owner.planning), "--avd-baseline", str(root / "avd-baseline.json"),
                "--artifact-root", str(owner.artifacts), "--seconds", "180"]

        for fault in (None, "capacity", "late_capacity", "argv", "avd", "drift"):
            with self.subTest(fault=fault):
                owner.guardian.start.reset_mock()
                owner.budget.write.reset_mock()
                saved = {}
                owner.budget.write.side_effect = lambda kind, path, raw: saved.update({path: raw})
                def read_proof(path, maximum):
                    return baseline if path.name == "avd-baseline.json" else saved[path]
                latest = {**profile, "observedHostNs": 3}
                if fault == "drift":
                    latest["path"] = "/mock/old.avd"
                result = [ValueError("wrong userdata")] if fault == "avd" else [profile, latest]
                capacity_ok = {"blockers": []}
                refused = ValueError("capacity refused")
                capacity = [refused if fault == "capacity" else capacity_ok,
                            refused if fault == "late_capacity" else capacity_ok]
                with (patch("guarded_transport.require_fresh_capacity", side_effect=capacity),
                      patch("guarded_transport.source_pin", return_value=spec_raw),
                      patch("guarded_transport.verify_selected_receiver"),
                      patch("guarded_transport.read_index", side_effect=read_proof),
                      patch("avd_gate.verify_pre_guardian", side_effect=result)):
                    if fault:
                        with self.assertRaises(ValueError):
                            start_guardian(owner, argv + ["--unexpected"] if fault == "argv" else argv)
                        owner.guardian.start.assert_not_called()
                    else:
                        start_guardian(owner, argv)
                        owner.guardian.start.assert_called_once_with(argv)
                        self.assertEqual(json.loads(next(iter(saved.values())))["baselineSHA256"], sha(baseline))


if __name__ == "__main__":
    unittest.main()
