# G110 recovery: code/mock complete, Android pending artifact admission

07/11/2026. **Overall NOT READY for Android recovery or Beta acceptance.** The implementation, mock/fault tests, original-data replay and helper build are complete. Packaging was refused before candidate creation or any actor. No journal on Android has been changed in this milestone.

## Intended user outcome and implementation

Recover exactly g110 generation `bdee3859dfc841aaaa1e5e92e918e06d`, whose original STATUS and two complete m2405 cold TARs show zero records, one committed generation, no pending transaction and no CLOSE. Keep all original bytes and lifetime counts. No archive, reset, reinstall, authority restore or APK modification.

The new emulator-only helper uses the existing native whole-file FileChannel `guard.lock`, opened without creation or replacement and checked by descriptor/device/inode/UID. It requires the actual package UID and a genuinely different kernel from the original producer. It challenges the lock using a separate process, reads the exact registry/AJ02 originals twice while held, publishes an exclusive, fsynced recovery proof, then appends one Registry17 CLOSE with UNUSED disposition and a nonzero proof hash. The proof explicitly says external recovery, not successful flight or the original producer's normal closure.

The original OPEN rows stay intact. The AJ02 file remains byte-identical. The proof is kept separately in `files/recovery06/<generation>.record`. The full-private receiver permits only this new proof and one exact registry suffix; every prior file and every counter must be conserved. Prepared, torn, stale, wrong-source, changed-inode or missing-proof states do not become success. An existing proof refuses another write; inspection cannot truncate or retry the append.

The controlled driver is prepared for a new slot m2505, with source-bound staging inputs, full before/after TAR captures, original command records, receiver replay and managed closure. A short fixed guest wrapper keeps commands inside the existing 512-byte argument guard. The old candidate and its used slot m2405 are retained.

## Verification completed

65 unique tests passed, without adding repeated runs to the count:

- 33 recovery tests: real host-JVM processes and FileChannel/fcntl contention, original g110/m2405 replay, proof/append fault points, restart classification, full-private TAR comparison, torn row, quota, changed identity, same-kernel refusal, backwards/stale clock and late 200 ms commit.
- 7 mock orchestration-binding tests: plan bytes, guest scope, source/command joins, commit deadline, boot/inode mismatch and unchanged argument limit.
- 25 unchanged domain/journal/capture regressions rerun after the context-verifier extraction.

The host adapter's Android UID and boot facts are explicitly synthetic. Host JVM/process tests do not attest Android locks or durability. Full-private receiver fixtures are generated test TARs, not new Android captures. Original g110 STATUS and m2405 TAR replay are real retained evidence, not a new device run.

The Android helper compiles with Java release 8, D8 min API26. A second clean build produced identical bytes:

- Helper: 14.493 bytes.
- SHA256: `6dcad27c5e56d8a38dfb2b451984c1a0fb643795536954a4bf3874bcb7aa26eb`.
- No new APK build or signing.

Source closure passes: 171 runtime files, 555 product pins, 273 writer sites, 14 owners, 16 frozen leaves. HostHealth100ms, writer/UI200ms, freshness250ms, metadata100MiB, artifact24MiB, disk10GiB and remaining guards are unchanged.

One agent performed design, implementation and verification. This is not an independent reviewer report. A direct LLM baseline is not applicable to the deterministic byte/lock/lifecycle repair.

## Exact packaging block

| Allocation | Bytes |
|---|---:|
| All retained artifact pools | 25.124.864 |
| New immutable objects forecast | 475.136 |
| Manifest and namespace bound | 245.760 |
| Projected union | 25.845.760 |
| Current authorized cap, 24 MiB | 25.165.824 |
| Over cap | 679.936 (664 KiB) |

The pure freeze preflight refused before writing a candidate. No old object was deleted, excluded or rewritten to fit. A separate user decision is pending for artifact25MiB only; this report does not grant that change. Source bytes for a cap amendment would still require a fresh exact forecast before creation.

A separate source/resource estimate, explicitly not launch admission, passed metadata and disk: current42.172.416 + future60.686.336 =102.858.752 /104.857.600bytes. Power was observed on battery43%, without claiming AC. All power/disk/current inputs must be measured again before any actual launch. The zero digest used for this resource-only estimate is a non-created placeholder, not a candidate or authorization.

## Preserved and untested

The retained-candidate audit checked 49 manifests and all referenced source/object/frozen-input bytes in the11 pools. Original g110 and m2405 evidence replayed unchanged. ENDURE, old candidates, the handoff, installed APK, Registry17 and native journals were not written. Scratch build/test directories under betaandroid06 were removed; no project copy or Docker was used. This is a scoped preservation check, not a claim that the whole checkout is clean.

Required Android lock contention, actual recovery write, full-private before/after receive and a further cold boot are **NOT RUN**. m2505 does not exist. The latest actual state of g110 remains OPEN as verified by m2405; mock success does not close it.

After packaging permission and genuine admission, run one controlled recovery attempt, inspect originals, close normally and verify persistence on a new boot. If uncertain or torn, preserve and stop without automatic rewrite/archive/reset. A recovered baseline must remain explicitly different from pristine genesis. Existing fresh-genesis qualification has not been relaxed; same-candidate qualification and G1 must pass before short SITL, and the10minute run remains conditional on the short pass. No G1/SITL/Beta-ready result is claimed here.

## Evidence and implementation entrypoints

- `planning/betaandroid06/TIP.md`, `ADR.md`: scope, lifecycle meaning and stop conditions.
- `RecoveryCore06.java`, `AndroidRecovery06.java`, `JvmRecovery06.java`: actual core, Android boundary and host-only test adapter.
- `driver.py`, `run-guest.sh`, `replay.py`: finite device driver and independent original-data receiver.
- `planning/betaandroid01/runtime/source/aeris_runtime/recovery06.py`: original-command/runtime join verifier, in mutable isolated staging only.
- `evidence/betaandroid06/tests04.json`:65 tests, stdout/stderr/exit, no double counting.
- `helper-build02.json`: original rebuild commands and byte identity.
- `source-gate01.json`: exact source closure.
- `candidate-preview01.json`: packaging refusal, no candidate/actors.
- `resource-estimate01.json`: resource-only calculation, not launch authorization.
- `preservation01.json`: scoped byte-preservation audit.
