"""Compile the isolated development sources and replay mock genesis evidence."""

import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import tarfile
import xml.etree.ElementTree as ET

from replay import DIRECTORIES, INDEX, LOCK, MAGIC, replay, read_index, replay_private_tar

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
JDK = Path("/opt/homebrew/opt/openjdk/libexec/openjdk.jdk/Contents/Home/bin")
SDK = Path("/opt/homebrew/share/android-commandlinetools")
RECEIPT = REPO / "evidence/nativejournal17/candidates/418e0c1edd044433e8fc63f6d2bd64b22bcfc423740fdeeeefed52e353a27110/native-build-receipt.json"
RECEIPT_SHA = "160a489374e8087c0594c46c135145628d0dea53cb77e0c4e1946ef2e8e6ee13"
ENV = {key: value for key, value in os.environ.items()
       if key not in {"JAVA_TOOL_OPTIONS", "JDK_JAVA_OPTIONS", "_JAVA_OPTIONS"}}
AUTHORIZATION = "a" * 64


def run(*argv):
    return subprocess.check_output(argv, cwd=REPO, env=ENV, text=True, timeout=60)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def manifest_with_receiver(original):
    fragment = (HERE / "manifest-receiver.xml").read_bytes().strip()
    if original.count(b"</application>") != 1:
        raise ValueError("EXACT_ORIGINAL_MANIFEST_REQUIRED")
    manifest = original.replace(b"</application>", fragment + b"</application>")
    parsed = ET.fromstring(manifest)
    namespace = "{http://schemas.android.com/apk/res/android}"
    application = parsed.find("application")
    receiver = [item for item in application.findall("receiver")
                if item.get(namespace + "name") == "vn.rtr.aeris.mission.FreshRegistryReceiver17"]
    if (len(receiver) != 1 or receiver[0].get(namespace + "permission") != "android.permission.DUMP"
            or receiver[0].get(namespace + "exported") != "true"
            or application.get(namespace + "debuggable") != "true"
            or application.get(namespace + "allowBackup") != "false"):
        raise ValueError("EXACT_DEVELOPMENT_RECEIVER_SCOPE")
    return manifest


def checked_originals():
    original_receipt = RECEIPT.read_bytes()
    if sha(original_receipt) != RECEIPT_SHA:
        raise ValueError("FROZEN_NATIVE_RECEIPT_DRIFT")
    pins = json.loads(original_receipt)["sourcePins"]
    for name, expected in pins.items():
        if sha((REPO / name).read_bytes()) != expected:
            raise ValueError("FROZEN_SOURCE_DRIFT " + name)
    return pins


def verify_replay(index):
    raw = read_index(index)
    good = replay(raw, AUTHORIZATION)
    if replay(raw, AUTHORIZATION, good["registryHead"]) != good:
        raise AssertionError("external-head replay changed")
    invalid = (
        (raw, "b" * 64, None),
        (raw, AUTHORIZATION, "b" * 64),
        (raw[:-1], AUTHORIZATION, None),
        (raw + raw[len(MAGIC):], AUTHORIZATION, None),
        (raw.replace(b"FRESH_INIT", b"ENROLL_BEGIN"), AUTHORIZATION, None),
        (raw[:-3] + b"zz\n", AUTHORIZATION, None),
    )
    for arguments in invalid:
        try:
            replay(*arguments)
        except ValueError:
            continue
        raise AssertionError("invalid genesis replay accepted")
    return good, len(invalid)


def mock_tar(index, extra=None):
    output = io.BytesIO()
    with tarfile.open(fileobj=output, mode="w", format=tarfile.USTAR_FORMAT) as archive:
        for name in sorted(DIRECTORIES):
            directory = tarfile.TarInfo(name)
            directory.type = tarfile.DIRTYPE
            archive.addfile(directory)
        for name, body in [(LOCK, b""), (INDEX, index)] + ([(extra, b"old")] if extra else []):
            member = tarfile.TarInfo(name)
            member.size = len(body)
            archive.addfile(member, io.BytesIO(body))
    return output.getvalue()


def verify_tar(index, head):
    raw = read_index(index)
    valid = mock_tar(raw)
    result = replay_private_tar(valid, sha(valid), AUTHORIZATION, head)
    if result["privateMembers"] != 5:
        raise AssertionError("wrong pristine private scope")
    extra = mock_tar(raw, "files/product-input01/old.aj02")
    bad_tail = valid[:-1] + b"x"
    negatives = [(extra, sha(extra)), (bad_tail, sha(bad_tail)), (valid, "b" * 64)]
    for body, digest in negatives:
        try:
            replay_private_tar(body, digest, AUTHORIZATION, head)
        except ValueError:
            continue
        raise AssertionError("invalid private TAR accepted")
    return result["privateMembers"], len(negatives)


def main():
    if shutil.disk_usage(REPO).free < 10 * 2**30 + 256 * 2**20 + 32 * 2**20:
        raise SystemExit("Host below floor and reserve for bounded compiler scratch")
    before = checked_originals()
    originals = {Path(name).name: REPO / name for name in before if name.endswith(".java")}
    legacy_fixture = REPO / "planning/nativejournal17/registry-tests/Registry17Test.java"
    with tempfile.TemporaryDirectory(prefix="codex-tmp-fresh-registry17-20261104-", dir=HERE) as temporary:
        work = Path(temporary)
        derived = work / "JournalRegistry17.java"
        derived_sha = run(sys.executable, "-B", HERE / "stage-registry17.py", "--output", derived).strip()
        if derived_sha != sha(derived.read_bytes()):
            raise AssertionError("materialized source digest")
        java = [derived if key == derived.name else path for key, path in originals.items()]
        (work / "AndroidManifest.xml").write_bytes(
            manifest_with_receiver((REPO / "native/nativejournal17/AndroidManifest.xml").read_bytes()))
        run(JDK / "javac", "-J-Xmx256m", "-source", "8", "-target", "8", "-bootclasspath",
            os.pathsep.join((str(SDK / "build-tools/36.0.0/core-lambda-stubs.jar"),
                             str(SDK / "platforms/android-37.0/android.jar"))),
            "-d", work / "android-classes", *java, HERE / "FreshRegistryReceiver17.java")

        classes = work / "jvm-classes"
        run(JDK / "javac", "-J-Xmx256m", "-d", classes, derived,
            originals["JournalGuard17.java"], originals["JournalLifecycle17.java"],
            legacy_fixture, HERE / "FreshRegistry17Test.java")
        execution = [JDK / "java", "-Xmx128m", "-cp", classes]
        print(run(*execution, "vn.rtr.aeris.mission.FreshRegistry17Test", work), end="")
        legacy = run(*execution, "vn.rtr.aeris.mission.Registry17Test", work)
        print(next(line for line in legacy.splitlines() if line.startswith("RESULT ")))
        report, negatives = verify_replay(work / "original-fresh.aj17")
        members, tar_negatives = verify_tar(work / "original-fresh.aj17", report["registryHead"])
        report.update(derivedRegistrySHA256=derived_sha, rejectedReplayCases=negatives,
                      mockPrivateTARMembers=members, rejectedMockPrivateTARCases=tar_negatives,
                      androidJavaCompile=True, runtimeScope="HOST_JVM_AND_ANDROID_SOURCE_COMPILE")
    if before != checked_originals():
        raise AssertionError("original source pins changed")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
