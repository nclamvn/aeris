"""Use the admitted Android owner and its existing durable command recorder."""

import hashlib
import json
from pathlib import Path
import re
import shlex

if __package__:
    from planning.betaandroid01.fresh import runner as protocol
    from planning.betaandroid01.fresh.runner import Contract, FreshInstallRunner, Original
    from planning.betaandroid01.fresh.replay import read_index
    from .admission import FRESH_ARTIFACT_CAP, FRESH_METADATA_CAP, SECONDS, SLOT, assess_resources
else:
    import runner as protocol
    from runner import Contract, FreshInstallRunner, Original
    from replay import read_index
    from admission import FRESH_ARTIFACT_CAP, FRESH_METADATA_CAP, SECONDS, SLOT, assess_resources

HERE = Path(__file__).resolve().parent
PACKAGE = "vn.rtr.aeris.betasim09"
ACTIVITY = PACKAGE + "/vn.rtr.aeris.mission.ProductActivity"
SERIAL = "emulator-5582"
ACTIVITY_ARGS = ("shell", "am", "start", "-W", "-n", ACTIVITY)


def require(ok, reason):
    if not ok:
        raise ValueError("FRESH_OWNER_" + reason)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def source_pin(owner, path):
    relative = str(path.relative_to(owner.repo))
    data = read_index(path, 131072)
    require(owner.manifest["productSourceSHA256"].get(relative) == sha(data), "INPUT_PIN")
    return data


def require_fresh_capacity(owner, *, preboot):
    from aeris_runtime.candidate import CAP, allocated_artifact_union
    from aeris_runtime.metadata_budget import CAP as METADATA_CAP
    from aeris_runtime.monitor import host_power
    from aeris_runtime.policy import case_budget
    import shutil

    require(owner.root == owner.repo / "evidence/betarc01" / SLOT
            and owner.planned_seconds == SECONDS and not owner.budget.mock
            and CAP == FRESH_ARTIFACT_CAP and METADATA_CAP == FRESH_METADATA_CAP
            and owner.manifest["artifactCapBytes"] == FRESH_ARTIFACT_CAP, "FRESH_SLOT_AND_CAPS")
    owner.budget.require_real_actor()
    artifact_bytes = allocated_artifact_union(owner.candidate.parent)
    require(artifact_bytes <= FRESH_ARTIFACT_CAP, "LIVE_ARTIFACT_CAP")
    if not preboot:
        return
    free = shutil.disk_usage(owner.repo).free
    assessment = assess_resources(case_budget(free, SECONDS), artifact_bytes, host_power())
    require(not assessment["blockers"], "LIVE_ADMISSION:" + ",".join(assessment["blockers"]))
    return assessment


def start_guardian(owner, argv):
    """Single fresh-owner hook at the existing Guardian dispatch boundary."""
    from importlib import import_module
    import sys

    capacity = require_fresh_capacity(owner, preboot=True)
    for name in ("admission.py", "avd_gate.py", "guarded_transport.py"):
        source_pin(owner, HERE / name)
    verify_selected_receiver(owner)
    spec_raw = source_pin(owner, owner.spec_path)
    require(sha(spec_raw) == owner.specSHA256 and json.loads(spec_raw) == owner.spec,
            "ORIGINAL_SPEC_BEFORE_GUARDIAN")
    expected_argv = [sys.executable, "-P", "-B", "-m", "aeris_runtime.emulator",
                     "--spec", str(owner.spec_path), "--root", str(owner.root / "guardian"),
                     "--campaign", str(owner.root / "campaign-clock.json"),
                     "--evidence", str(owner.root), "--planning", str(owner.planning),
                     "--avd-baseline", str(owner.root / "avd-baseline.json"),
                     "--artifact-root", str(owner.artifacts), "--seconds", str(SECONDS)]
    require(argv == expected_argv, "EXACT_GUARDIAN_DRIVER_ARGV")
    baseline_raw = read_index(owner.root / "avd-baseline.json", 131072)
    baseline = json.loads(baseline_raw)
    proof_path = owner.root / "reports/fresh-pre-guardian.json"
    gate = import_module(".avd_gate", __package__) if __package__ else import_module("avd_gate")
    preboot = gate.verify_pre_guardian(owner.repo, owner.spec)
    require(baseline["path"] == preboot["path"]
            and baseline["fileAllocations"] == preboot["fileAllocations"]
            and baseline["observedHostNs"] <= preboot["observedHostNs"], "EXACT_PREBOOT_BASELINE")
    original = json.dumps({"candidateSHA256": owner.digest, "specSHA256": sha(spec_raw),
                           "baselineSHA256": sha(baseline_raw), "guardianArgv": argv,
                           "preboot": preboot, "resourceScreen": capacity}, sort_keys=True).encode()
    owner.budget.write("external_task", proof_path, original)
    require(read_index(proof_path, 32768) == original, "PRE_GUARDIAN_PROOF_READBACK")
    require_fresh_capacity(owner, preboot=True)
    owner.check_deadline()
    latest = gate.verify_pre_guardian(owner.repo, owner.spec)
    require({**latest, "observedHostNs": preboot["observedHostNs"]} == preboot
            and source_pin(owner, owner.spec_path) == spec_raw, "PRE_GUARDIAN_NO_DRIFT")
    return owner.guardian.start(argv)


def stage_guardian_hook(raw):
    """Materialize the exact hook in a new source derivative only."""
    marker = b";self.guardian.start(argv)\n"
    require(raw.count(marker) == 1, "EXACT_GUARDIAN_HOOK_PREIMAGE")
    return raw.replace(marker, b"\n  from importlib import import_module\n"
                       b"  import_module('planning.betarc01.fresh-registry17.guarded_transport').start_guardian(self,argv)\n", 1)


def verify_selected_receiver(owner):
    # RC02 reuses the existing APK. Its selected native source is NOT adjacent
    # to this derived runtime helper; do not create a second native source tree.
    receiver = owner.repo / "planning/betaandroid01/native/src/vn/rtr/aeris/mission/FreshRegistryReceiver17.java"
    require(owner.manifest["native"]["sourcePins"].get(str(receiver.relative_to(owner.repo)))
            == sha(read_index(receiver, 16384)), "FRESH_RECEIVER_IN_SELECTED_APK")


def verify_owned_profile(owner):
    """A separately provisioned AVD using the cached, source-pinned SDK."""
    spec = json.loads(source_pin(owner, owner.spec_path))
    avd_home = owner.repo / ".local/betaintegrated01/betasim-g3-live"
    avd = avd_home / "avd/aeris-beta-m1.avd"
    require(spec == owner.spec and spec["AVD"] == str(avd)
            and spec["ANDROID_USER_HOME"] == str(avd_home)
            and spec["prerequisites"]["avdIndex"]["path"] == str(avd.parent / "aeris-beta-m1.ini")
            and not any(path.is_symlink() for path in (avd, *avd.parents))
            and spec["argv"][1:5] == ["-avd", "aeris-beta-m1", "-port", "5582"]
            and "-no-snapshot" in spec["argv"] and "-wipe-data" not in spec["argv"], "ISOLATED_AVD")
    baseline_raw = read_index(owner.root / "avd-baseline.json", 131072)
    launch_raw = read_index(owner.root / "guardian/launch.json", 16384)
    preboot_raw = read_index(owner.root / "reports/fresh-pre-guardian.json", 32768)
    baseline, launch = json.loads(baseline_raw), json.loads(launch_raw)
    preboot = json.loads(preboot_raw)
    require(preboot["candidateSHA256"] == owner.digest
            and preboot["specSHA256"] == owner.specSHA256
            and preboot["baselineSHA256"] == sha(baseline_raw), "PRE_GUARDIAN_ORIGINAL_PROOF")
    config = avd / "config.ini"
    config_stat = config.stat()
    config_allocation = baseline["fileAllocations"].get("config.ini", {})
    require(baseline["path"] == str(avd)
            and set(baseline["fileAllocations"]) == {"config.ini"}
            and config_allocation.get("device") == config_stat.st_dev
            and config_allocation.get("inode") == config_stat.st_ino
            and sha(read_index(config, 16384)) == spec["AVDConfigSHA256"]
            and baseline["observedHostNs"] < launch["startedHostNs"], "CLEAN_PREBOOT_AVD_BASELINE")
    require(launch["argv"] == spec["argv"]
            and launch["guardianPID"] == owner.guardian.process.pid
            and launch["ADBExecutableSHA256"] == spec["prerequisites"]["adb"]["sha256"],
            "EXACT_GUARDIAN_ORIGINAL")
    return sha(baseline_raw), sha(launch_raw), sha(preboot_raw)


class GuardedTransport:
    def __init__(self, owner, device):
        self.owner = owner
        self.device = device
        self.dispatching = False
        self.proofs = {}
        self.mutations = set()
        self.completed_mutations = set()
        self.runner = None

    def bind_runner(self, runner):
        require(self.runner is None and type(runner) is FreshInstallRunner
                and runner.transport is self, "EXACT_BOUND_RUNNER")
        self.runner = runner

    def now_ns(self):
        return self.device.now()

    def live_check(self):
        self.owner.check()

    def execute(self, args, *, max_bytes, timeout_ms):
        args = tuple(args)
        key = None if self._is_read(args) else self._admit_mutation(args)
        result = self._capture(args, max_bytes, timeout_ms)
        if key is not None:
            self.completed_mutations.add(key)
        return result

    def _is_read(self, args):
        if args in {
            protocol.BOOT, protocol.PROFILE, protocol.LIST_PACKAGE, protocol.PM_PATH,
            protocol.DUMP_PACKAGE, protocol.TAR, ("shell", "id", "-u"),
            ("shell", "am", "get-current-user"), ("shell", "getprop", "sys.boot_completed"),
            ("shell", "run-as", PACKAGE, "id", "-u"),
            *(("shell", "sh", "-c", script) for script in
              (protocol.PRIVATE_ABSENT, protocol.PRIVATE_STAT, protocol.FILES_EMPTY, protocol.COLD)),
        }:
            return True
        return len(args) == 3 and args[:2] == ("shell", "sha256sum") and (
            args[2].endswith("/base.apk") and
            protocol.CODE_PATH.fullmatch(args[2].removesuffix("/base.apk")) is not None
        )

    def _admit_mutation(self, args):
        install = self.proofs.get("fresh-install-intent.json")
        authorization = self.proofs.get("fresh-registry17-authorization.json")
        if install and args == protocol.install_args(self.owner.candidate / "native.apk"):
            key = "install"
            self.read_proof(install)
        elif authorization and args[:3] == ("shell", "am", "broadcast"):
            key = "bootstrap"
            original = json.loads(self.read_proof(authorization))
            require("install" in self.completed_mutations and
                    args == protocol._broadcast_args(authorization["sha256"], original["requestNonce"]),
                    "EXACT_BOOTSTRAP_AUTHORIZATION")
        elif args == protocol.FORCE_STOP and "bootstrap" in self.completed_mutations:
            key = "force-stop"
        else:
            raise ValueError("FRESH_OWNER_COMMAND_NOT_AUTHORIZED")
        require(key not in self.mutations, "NO_MUTATION_RETRY")
        self.mutations.add(key)
        return key

    def _capture(self, args, maximum, timeout_ms, *, latest_ns=None):
        require(not self.dispatching and type(maximum) is int and 0 < maximum <= 65536
                and type(timeout_ms) is int and 0 < timeout_ms <= 70000, "COMMAND_BOUND")
        self.dispatching = True
        self.device.fresh_command = (args, maximum)
        try:
            self.live_check()
            deadline = self.now_ns() + timeout_ms * 1_000_000
            if latest_ns is not None:
                deadline = min(deadline, latest_ns)
            raw = self.device.command(list(args), deadline_ns=deadline, maximum_bytes=maximum)
            return raw, self.device.last_command_ref
        finally:
            self.device.fresh_command = None
            self.dispatching = False

    def original(self, ref):
        from aeris_runtime.once_reader import read_ref
        from aeris_runtime.status15_reader import command

        row, argv, _, raw = command(self.device.root, ref)
        require(argv[:3] == [self.device.adb, "-s", SERIAL], "RECORDED_ADB_TARGET")
        return Original(tuple(argv), raw, read_ref(self.device.root, row["stderrRef"]),
                        row["exit"], row["captureComplete"], row["startedHostNs"], row["endedHostNs"])

    def write_proof(self, name, raw):
        require(re.fullmatch(r"fresh-[a-z0-9-]{1,48}\.json", name)
                and 0 < len(raw) <= 32768, "PROOF_PATH_AND_BOUND")
        path = self.owner.root / "reports" / name
        self.owner.budget.write("external_task", path, raw)
        ref = {"name": name, "sha256": sha(raw)}
        self.proofs[name] = ref
        return ref

    def read_proof(self, ref):
        name = ref["name"]
        require(re.fullmatch(r"fresh-[a-z0-9-]{1,48}\.json", name), "PROOF_PATH")
        raw = read_index(self.owner.root / "reports" / name, 32768)
        require(sha(raw) == ref["sha256"], "PROOF_DIGEST")
        return raw

    def open_activity(self, runner, permit):
        require(self.runner is not None and runner is self.runner, "EXACT_BOUND_RUNNER")
        dispatch = runner.consume_activity(permit)
        require(dispatch.args == ACTIVITY_ARGS and self.now_ns() <= dispatch.dispatch_deadline_ns,
                "ACTIVITY_PERMIT_DEADLINE_OR_ARGV")
        # The frozen recorder checks its deadline immediately before Popen.
        # Its separate dispatch deadline supports only touch input, so this
        # Activity command uses the absolute expiry for the whole capture.
        return self._capture(ACTIVITY_ARGS, 2048, 250, latest_ns=dispatch.dispatch_deadline_ns)


def run_owned(owner, attempt_nonce, code_uid=None, *, open_activity=False):
    """Install in one previously admitted owner. The owner manages its closure."""
    from aeris_runtime.candidate import CERT, load
    from aeris_runtime.once_reader import read_ref
    from planning.betarc01.diagnostics.package_device01 import ReadOnlyPackageDevice

    case = owner.case
    require(owner.root.name == SLOT and case is not None
            and case["phase"] == "CREATED" and case["APStarted"] is False
            and case["companion"] is None and case["device"].sequence == 0
            and owner.guardian is not None
            and not owner.budget.mock, "EXACT_FRESH_ROLE_ONLY")
    owner.check()
    require_fresh_capacity(owner, preboot=False)
    require(load(owner.candidate, owner.digest) == owner.manifest, "SELECTED_CANDIDATE")
    for name in ("guarded_transport.py", "runner.py", "replay.py"):
        source_pin(owner, HERE / name)
    verify_selected_receiver(owner)
    baseline_sha, launch_sha, preboot_sha = verify_owned_profile(owner)
    profile_sha = sha(owner.spec_path.read_bytes())

    class Device(ReadOnlyPackageDevice):
        fresh_command = None

        def _command_bound(self, args):
            if self.fresh_command is not None and tuple(args) == self.fresh_command[0]:
                return self.fresh_command[1]
            return super()._command_bound(args)

    device = Device(owner.spec["ADB"], SERIAL, case["device"].root,
                    budget=owner.budget, observer_tag="AERIS_PRODUCT_STATUS")
    try:
        device.live_check = owner.check
        device.wait_owned_ready(deadline_ns=device.now() + 60_000_000_000)
        device.prepare_content_reader(deadline_ns=device.now() + 30_000_000_000)
        prep_ref = device.content_reader_preparation
        prep = json.loads(read_ref(device.root, prep_ref))
        require(prep["actualUID0"] is True and prep["serial"] == SERIAL, "ORIGINAL_GUEST_ROOT")
        transport = GuardedTransport(owner, device)
        profile_raw = json.dumps({
            "slot": owner.root.name, "candidateSHA256": owner.digest, "specSHA256": profile_sha,
            "prebootAVDBaselineSHA256": baseline_sha, "guardianLaunchSHA256": launch_sha,
            "preGuardianProofSHA256": preboot_sha,
            "contentReaderRef": prep_ref, "bootUUID": prep["kernelBootUUID"], "attemptNonce": attempt_nonce,
        }, sort_keys=True).encode()
        profile_ref = transport.write_proof("fresh-owned-profile.json", profile_raw)
        require(transport.read_proof(profile_ref) == profile_raw, "ORIGINAL_PROFILE_PROOF")
        native = owner.manifest["native"]
        contract = Contract(candidate_sha=owner.digest, apk=owner.candidate / "native.apk",
                            apk_sha=native["APK_SHA256"], certificate_sha=CERT,
                            source_sha=native["sourceSHA256"], profile_sha=profile_sha,
                            profile_proof_sha=profile_ref["sha256"],
                            profile_name="aeris-beta-m1", code_uid=code_uid,
                            expected_boot=prep["kernelBootUUID"], attempt_nonce=attempt_nonce,
                            adb=owner.spec["ADB"], serial=SERIAL)
        runner = FreshInstallRunner(contract, transport)
        transport.bind_runner(runner)
        initial = runner.initialize()
        permit = runner.before_activity()
        if open_activity:
            raw, ref = transport.open_activity(runner, permit)
            recorded = transport.original(ref)
            require(recorded.argv == (device.adb, "-s", SERIAL, "shell", shlex.join(ACTIVITY_ARGS[1:]))
                    and recorded.stdout == raw and recorded.exit_code == 0 and recorded.complete
                    and recorded.stderr == b"" and b"Status: ok" in raw.splitlines()
                    and ("Activity: " + ACTIVITY).encode() in raw.splitlines(), "ACTIVITY_ORIGINAL_RESULT")
            return {"initial": initial, "activityCommandRef": ref}
        return {"initial": initial, "activityReady": True, "activityStarted": False}
    finally:
        device.close_observer()
