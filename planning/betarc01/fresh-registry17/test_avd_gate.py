"""Actor-free negative fixtures for the host AVD gate."""

import hashlib
import os
from pathlib import Path
import tempfile
import unittest

import avd_gate as gate


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


class PreGuardianTest(unittest.TestCase):
    def setUp(self):
        root = tempfile.TemporaryDirectory(prefix="codex-tmp-fresh-avd-20261104-", dir=Path(__file__).resolve().parent)
        self.addCleanup(root.cleanup)
        self.repo = Path(root.name)
        self.home = self.repo / ".local/betaintegrated01/fresh-registry17"
        self.avd = self.home / "avd/aeris-beta-m1.avd"
        self.avd.mkdir(parents=True)
        self.index = self.avd.parent / "aeris-beta-m1.ini"
        self.config = self.avd / "config.ini"
        self.index.write_bytes(gate.expected_index(self.repo))
        self.config.write_bytes(gate.expected_config(self.repo))
        self.sdk = self.repo / ".local/native86-android/sdk"
        self.image = self.sdk / "system-images/android-33/default/arm64-v8a"
        self.image.mkdir(parents=True)
        self.seed = self.image / "userdata.img"
        self.seed.write_bytes(b"\0" * 2**20)
        (self.image / "system.img").write_bytes(b"mock only")
        (self.image / "source.properties").write_bytes(b"mock only")
        adb = "/opt/homebrew/share/android-commandlinetools/platform-tools/adb"
        self.spec = {"AVD": str(self.avd), "ANDROID_USER_HOME": str(self.home), "SDK": str(self.sdk),
                     "ADB": adb, "argv": gate.expected_argv(self.repo),
                     "AVDConfigSHA256": sha(self.config.read_bytes()), "prerequisites": {
                         "avdIndex": {"path": str(self.index), "sha256": sha(self.index.read_bytes())},
                         "userdataSeed": {"path": str(self.seed), "sha256": gate.USERDATA_SEED_SHA256},
                         "emulator": {"path": str(self.sdk / "emulator/emulator"), "sha256": "2" * 64},
                         "systemImage": {"path": str(self.image / "system.img"), "sha256": "3" * 64},
                         "systemImageProperties": {"path": str(self.image / "source.properties"), "sha256": "4" * 64},
                         "adb": {"path": adb, "sha256": gate.ADB_SHA256},
                     }}

    def verify(self):
        return gate.verify_pre_guardian(self.repo, self.spec)

    def test_clean_profile(self):
        before = self.config.stat()
        result = self.verify()
        self.assertEqual(result["fileAllocations"], {"config.ini": {
            "device": before.st_dev, "inode": before.st_ino, "allocatedBytes": before.st_blocks * 512}})
        self.assertEqual(result["AVDConfigSHA256"], self.spec["AVDConfigSHA256"])
        self.assertEqual(result["AVDIndexSHA256"], self.spec["prerequisites"]["avdIndex"]["sha256"])
        self.assertEqual(result["path"], str(self.avd))
        self.assertFalse(result["admission"])
        self.assertFalse(result["actorStarted"])
        self.assertEqual(self.config.stat().st_ctime_ns, before.st_ctime_ns)

    def test_reject_any_mutation_to_argv(self):
        original = self.spec["argv"]
        mutations = ([*original, "-data", "/old/userdata.img"], [*original, "-wipe-data"],
                     [*original, "-qemu", "-drive", "file=/old/userdata.img"],
                     [*original, "-snapstorage", "/old/snapshots.img"],
                     [value for value in original if value != "-no-snapshot"],
                     ["/alternate/emulator", *original[1:]])
        for argv in mutations:
            with self.subTest(argv=argv), self.assertRaisesRegex(ValueError, "EXACT_ISOLATED_SPEC"):
                self.spec["argv"] = argv
                self.verify()

    def test_reject_path_and_config_even_when_rehashed(self):
        for raw in (self.index.read_bytes().replace(str(self.avd).encode(), b"/old/avd"),
                    self.index.read_bytes() + b"path.rel=../old.avd\n"):
            with self.subTest(raw=raw), self.assertRaisesRegex(ValueError, "EXACT_FRESH_AVD_INDEX"):
                self.index.write_bytes(raw)
                self.spec["prerequisites"]["avdIndex"]["sha256"] = sha(raw)
                self.verify()
        self.index.write_bytes(gate.expected_index(self.repo))
        self.spec["prerequisites"]["avdIndex"]["sha256"] = sha(self.index.read_bytes())
        for key in ("disk.dataPartition.path", "disk.systemPartition.initPath", "snapshot.present"):
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "EXACT_FRESH_AVD_CONFIG"):
                raw = gate.expected_config(self.repo) + f"{key} = /old/userdata.img\n".encode()
                self.config.write_bytes(raw)
                self.spec["AVDConfigSHA256"] = sha(raw)
                self.verify()

    def test_reject_preexisting_data_and_extra_index(self):
        for extra in (self.avd / "userdata-qemu.img", self.avd / "snapshots",
                      self.avd.parent / "old.ini", self.home / "repositories.cfg"):
            with self.subTest(extra=extra):
                extra.touch()
                with self.assertRaisesRegex(ValueError, "UNEXPECTED_PREBOOT_ENTRY"):
                    self.verify()
                extra.unlink()

    def test_reject_profile_link_aliases(self):
        alternate = self.repo / "alternate"
        self.avd.rename(alternate)
        self.avd.symlink_to(alternate, target_is_directory=True)
        with self.assertRaises(OSError):
            self.verify()
        self.avd.unlink()
        alternate.rename(self.avd)
        config_copy = self.repo / "config-copy.ini"
        os.link(self.config, config_copy)
        with self.assertRaisesRegex(ValueError, "BOUNDED_SINGLE_LINK_FILE"):
            self.verify()
        config_copy.unlink()
        self.index.rename(alternate)
        self.index.symlink_to(alternate)
        with self.assertRaises(OSError):
            self.verify()

    def test_reject_wrong_or_aliased_sdk_seed(self):
        self.seed.write_bytes(b"1" * 2**20)
        self.spec["prerequisites"]["userdataSeed"]["sha256"] = sha(self.seed.read_bytes())
        with self.assertRaisesRegex(ValueError, "EXACT_USERDATA_SEED_PIN"):
            self.verify()
        self.spec["prerequisites"]["userdataSeed"]["sha256"] = gate.USERDATA_SEED_SHA256
        with self.assertRaisesRegex(ValueError, "EXACT_USERDATA_SEED_BYTES"):
            self.verify()
        self.seed.unlink()
        alternate = self.repo / "alternate-seed.img"
        alternate.write_bytes(b"\0" * 2**20)
        self.seed.symlink_to(alternate)
        with self.assertRaises(OSError):
            self.verify()

    def test_reject_changed_profile_pins_and_wrong_sdk(self):
        self.spec["AVDConfigSHA256"] = "b" * 64
        with self.assertRaisesRegex(ValueError, "EXACT_FRESH_AVD_CONFIG"):
            self.verify()
        self.spec["AVDConfigSHA256"] = sha(self.config.read_bytes())
        self.spec["prerequisites"]["avdIndex"]["sha256"] = "c" * 64
        with self.assertRaisesRegex(ValueError, "EXACT_FRESH_AVD_INDEX"):
            self.verify()
        self.spec["SDK"] = str(self.repo / "other-sdk")
        with self.assertRaisesRegex(ValueError, "EXACT_ISOLATED_SPEC"):
            self.verify()


if __name__ == "__main__":
    unittest.main()
