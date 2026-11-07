"""Mock the guarded transport and verify the fresh-install decision sequence."""

import base64
import hashlib
import io
from pathlib import Path
import shlex
import tarfile
import tempfile
import unittest

from guarded_transport import ACTIVITY_ARGS, GuardedTransport
from replay import DIRECTORIES, INDEX, LOCK, MAGIC, ZERO
from runner import Contract, FreshInstallRunner, Original

HERE = Path(__file__).resolve().parent
PKG = "vn.rtr.aeris.betasim09"
BASE = "/data/app/~~abcdef/vn.rtr.aeris.betasim09-hijklmn"
BOOT = "5a4f9893-e61c-4b4b-b489-f7c803e89743"
NONCE = "1" * 32
UID = 10141


def sha(data):
    return hashlib.sha256(data).hexdigest()


def mock_tar(index, extra=None):
    out = io.BytesIO()
    with tarfile.open(fileobj=out, mode="w", format=tarfile.USTAR_FORMAT) as archive:
        for name in sorted(DIRECTORIES):
            member = tarfile.TarInfo(name)
            member.type = tarfile.DIRTYPE
            member.mode = 0o771 if name == "files" else 0o700
            member.uid = member.gid = UID
            archive.addfile(member)
        for name, data in [(INDEX, index), (LOCK, b"")] + ([(extra, b"unexpected")] if extra else []):
            member = tarfile.TarInfo(name)
            member.uid = member.gid = UID
            member.mode = 0o600
            member.size = len(data)
            archive.addfile(member, io.BytesIO(data))
    return out.getvalue()


class FakeTransport:
    def __init__(self, test_case, fault=None):
        self.spec = test_case
        self.fault = fault
        self.clock = 100_000_000
        self.installs = self.broadcasts = self.tars = 0
        self.events = []
        self.receipts = {}
        self.proofs = {}
        self.head = self.tar = None

    def now_ns(self):
        return self.clock

    def live_check(self):
        if self.fault == "live_guard":
            raise ValueError("guard refused")

    def write_proof(self, name, raw):
        assert name not in self.proofs
        self.events.append(("proof", name))
        self.proofs[name] = raw
        return {"name": name, "sha256": sha(raw)}

    def read_proof(self, ref):
        return self.proofs[ref["name"]]

    def original(self, ref):
        return self.receipts[ref["sequence"]]

    def execute(self, args, *, max_bytes, timeout_ms):
        args = tuple(args)
        self.events.append(args)
        data = self.output(args)
        assert len(data) <= max_bytes and timeout_ms > 0
        argv = ("shell", shlex.join(args[1:])) if args[0] == "shell" else args
        started = self.clock
        self.clock += 1_000_000
        if self.fault == "slow_final_boot" and self.tars == 2 and args[-1] == "/proc/sys/kernel/random/boot_id":
            self.clock += 250_000_001
        seq = len(self.receipts) + 1
        exit_code = 1 if self.fault == "install_exit" and args[0] == "install" else 0
        self.receipts[seq] = Original(
            (self.spec.adb, "-s", self.spec.serial, *argv), data, b"", exit_code, True, started, self.clock)
        return data, {"sequence": seq}

    def output(self, args):
        import runner

        if args[0] == "install":
            self.installs += 1
            assert args == ("install", "--streaming", "-R", "--user", "0", str(self.spec.apk))
            return b"Performing Streamed Install\nSuccess\n"
        if args[0] == "exec-out":
            self.tars += 1
            if self.fault == "extra_tar_member":
                return mock_tar(self.index, "files/old.aj02")
            if self.fault == "nonzero_tar_padding":
                raw = bytearray(self.tar)
                raw[raw.index(self.index) + len(self.index)] = 1
                return bytes(raw)
            if self.fault == "changed_second_tar" and self.tars == 2:
                return self.tar + bytes(512)
            return self.tar
        if args[:3] == ("shell", "am", "broadcast"):
            self.broadcasts += 1
            auth = args[args.index("authorizationSHA256") + 1]
            nonce = args[args.index("requestNonce") + 1]
            prefix = b"\t".join((b"1", ZERO, b"FRESH_INIT", base64.b64encode(auth.encode())))
            self.head = sha(prefix)
            self.index = MAGIC + prefix + b"\t" + self.head.encode() + b"\n"
            self.tar = mock_tar(self.index)
            echo = "2" * 32 if self.fault == "wrong_nonce" else nonce
            head = "b" * 64 if self.fault == "wrong_head" else self.head
            assert "--include-stopped-packages" in args
            return (f'Broadcasting: Intent {{ act={runner.ACTION} flg=0x400020 cmp={runner.COMPONENT} (has extras) }}\n'
                    f'Broadcast completed: result=-1, data="FRESH_INIT_OK {echo} {head}"\n').encode()
        if args[:3] == ("shell", "am", "force-stop"):
            return b""
        if args[-1] == "/proc/sys/kernel/random/boot_id":
            boot = "1" * 36 if self.fault == "late_boot" and self.tars else BOOT
            return (boot + "\n").encode()
        if args[:2] == ("shell", "getprop"):
            if args[-1] == "sys.boot_completed":
                return b"1\n"
            return b"wrong-avd\n" if self.fault == "wrong_avd" else b"aeris-beta-m1\n"
        if args in (("shell", "id", "-u"), ("shell", "am", "get-current-user")):
            return b"0\n"
        if args[:4] == ("shell", "run-as", PKG, "id"):
            return f"{UID if self.fault != 'wrong_uid' else UID + 1}\n".encode()
        if args[:3] == ("shell", "sh", "-c"):
            script = args[-1]
            if script == runner.PRIVATE_ABSENT:
                return b"ABSENT\n"
            if script == runner.PRIVATE_STAT:
                return f"directory {UID} {UID} 11\n".encode()
            if script == runner.FILES_EMPTY:
                return b"CONTENTS\nABSENT\n" if self.fault == "sentinel_file" else b"CONTENTS\n"
            if script == runner.COLD:
                return b"ABSENT\n"
        if "list" in args and "packages" in args:
            return f"package:{PKG}\n".encode() if self.fault == "package_present" or self.installs else b""
        if args[:3] == ("shell", "pm", "path"):
            return f"package:{BASE}/base.apk\n".encode()
        if args[:3] == ("shell", "dumpsys", "package"):
            return (f"Packages:\n  Package [{PKG}] (111):\n    userId={UID}\n"
                    f"    codePath={BASE}\n    pkg=Package{{111}}\n    versionCode=13017 minSdk=26 targetSdk=33\n"
                    "    User 0: installed=true hidden=false suspended=false stopped=true\n").encode()
        if args[:2] == ("shell", "sha256sum"):
            digest = "b" * 64 if self.fault == "wrong_installed_apk" else self.spec.apk_sha
            return f"{digest}  {BASE}/base.apk\n".encode()
        raise AssertionError(args)


class TestFreshRunner(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="codex-tmp-fresh-runner-20261104-", dir=HERE)
        self.addCleanup(self.temp.cleanup)
        self.apk = Path(self.temp.name) / ("a" * 64) / "native.apk"
        self.apk.parent.mkdir()
        self.apk.write_bytes(b"mock APK")
        self.apk.chmod(0o444)

    def runner(self, fault=None):
        contract = Contract(candidate_sha="a" * 64, apk=self.apk, apk_sha=sha(b"mock APK"),
                            certificate_sha="b" * 64, source_sha="c" * 64,
                            profile_sha="d" * 64, profile_proof_sha="e" * 64, profile_name="aeris-beta-m1",
                            code_uid=UID, expected_boot=BOOT, attempt_nonce=NONCE,
                            adb="/pinned/adb", serial="emulator-5582")
        transport = FakeTransport(contract, fault)
        return FreshInstallRunner(contract, transport), transport

    def test_exact_install_and_two_tars_before_single_activity_permit(self):
        runner, transport = self.runner()
        runner.initialize()
        permit = runner.before_activity()
        dispatch = runner.consume_activity(permit)
        self.assertEqual(dispatch.args, ACTIVITY_ARGS)
        self.assertEqual((transport.installs, transport.broadcasts, transport.tars), (1, 1, 2))
        with self.assertRaises((RuntimeError, ValueError)):
            runner.consume_activity(permit)
        with self.assertRaises((RuntimeError, ValueError)):
            runner.initialize()

    def test_preinstall_refusals(self):
        for fault in ("wrong_avd", "package_present", "live_guard"):
            with self.subTest(fault=fault):
                runner, transport = self.runner(fault)
                with self.assertRaises((RuntimeError, ValueError)):
                    runner.initialize()
                self.assertEqual(transport.installs, 0)

    def test_postinstall_refusals(self):
        for fault in ("install_exit", "wrong_uid", "wrong_installed_apk", "wrong_nonce",
                      "wrong_head", "extra_tar_member", "nonzero_tar_padding", "sentinel_file"):
            with self.subTest(fault=fault):
                runner, transport = self.runner(fault)
                with self.assertRaises((RuntimeError, ValueError)):
                    runner.initialize()
                self.assertEqual(transport.installs, 1)
                with self.assertRaises((RuntimeError, ValueError)):
                    runner.before_activity()

    def test_rechecks_and_expiry(self):
        for fault in ("late_boot", "changed_second_tar", "slow_final_boot"):
            with self.subTest(fault=fault):
                runner, transport = self.runner()
                runner.initialize()
                transport.fault = fault
                with self.assertRaises((RuntimeError, ValueError)):
                    runner.before_activity()
        runner, transport = self.runner()
        runner.initialize()
        permit = runner.before_activity()
        transport.clock += 250_000_001
        with self.assertRaises((RuntimeError, ValueError)):
            runner.consume_activity(permit)

    def test_adapter_refuses_direct_activity(self):
        transport = GuardedTransport(None, None)
        for args in (ACTIVITY_ARGS, ("shell", "pm", "clear", PKG),
                     ("install", "--streaming", "-R", "--user", "0", str(self.apk)),
                     ("install", str(self.apk))):
            with self.assertRaises(ValueError):
                transport.execute(args, max_bytes=2048, timeout_ms=1000)
        with self.assertRaisesRegex(ValueError, "EXACT_BOUND_RUNNER"):
            transport.open_activity(object(), object())

    def test_adapter_keeps_absolute_activity_deadline_after_guard_work(self):
        runner, clock = self.runner()
        runner.initialize()
        permit = runner.before_activity()

        class Owner:
            calls = 0

            def check(self):
                self.calls += 1
                if self.calls == 2:
                    clock.clock += 250_000_001

        class Device:
            def now(self):
                return clock.now_ns()

            def command(self, args, *, deadline_ns, maximum_bytes):
                self_outer.assertEqual(tuple(args), ACTIVITY_ARGS)
                self_outer.assertEqual(deadline_ns, permit.valid_until_ns)
                self_outer.assertLess(deadline_ns, self.now())
                raise TimeoutError("pre-dispatch deadline")

        self_outer = self
        transport = GuardedTransport(Owner(), Device())
        transport.read_proof = clock.read_proof
        runner.transport = transport
        transport.bind_runner(runner)
        with self.assertRaisesRegex(TimeoutError, "pre-dispatch deadline"):
            transport.open_activity(runner, permit)
        with self.assertRaisesRegex(ValueError, "ONE_ACTIVITY_PERMIT_ONLY"):
            transport.open_activity(runner, permit)


if __name__ == "__main__":
    unittest.main()
