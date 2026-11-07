# G3 integrated lifecycle, code/mock only

7 November 2026. User explicitly authorizes complete expected interruption,
producer-loss OPEN handling and new-AP read-only reboot observation. No Android,
SITL, AVD, APK build/signature or candidate creation in this task.

## Isolation and architecture

Every old candidate, its external pinned helpers and prior runtime source are
read-only. Derive only the 175-file runtime subset from the immutable code/mock
package into `g3/runtime/source`; no whole-project copy or dependency install.
New entry/adapter/tests live below `planning/betasimrc02/g3`. Originals and SHA
derivation are recorded under `evidence/betasim-g3`.

Implement one explicit lifecycle, not three standalone proof stubs:
ACTIVE -> EXPECTED_FAULT_REQUESTED -> ORIGINAL_EFFECT_OBSERVED -> REVOKED ->
INTERRUPTED_REVIEW_DURABLE -> PHYSICAL_ACTORS_CLOSED_WITHOUT_ACCEPTANCE ->
SDK_EXIT0 -> COLD_NATIVE_AND_RAW_VERIFIED -> ACCOUNTED. Full TAR, source, frame
and clock replay runs after hot actors close; physical closure alone is never
acceptance. A bounded, locked native recovery transaction still precedes a new
native producer; its full host-side proof is replayed at cold acceptance.
A real IO/writer/clock/guard error still takes the existing
FAILED path; no refund, retry, failure clearing or authority restoration.

Expected interruption is a test outcome, never normal mission completion. Bind
candidate, role, run, epoch, boot, mission, nonce and old/new actor identity to
original byte references. Require genuine original fault effect, revoked flight
and payload leases, accepted=false review, complete committed raw prefix with
EOF/physical disposal and independent replay before terminal/fence/escrow.
Do not reuse a nominal completed-mission seal or fabricate ground.

OPEN after producer loss remains OPEN until a separately authorized, evidence-
bound native recovery transaction actually commits. A host death proof alone
must not synthesize CLOSE. Implement generic same-release fence/replay/recovery
contracts with raw process/UID/kernel boot/lock identity and unchanged journal
bytes/head/counters. Used/partial/pending data stays unknown/unresolved and
unarchivable unless existing exact closed-proof requirements are fulfilled.
The original native CLOSED path and its guards remain unchanged for nominal
mission acceptance. Integrate cold capture/recovery into the G3 owner, not merely
add verifier functions that no entry calls.

AP reboot must first close the old context with its interruption preserved.
Use a separately source-held, budgeted read-only observation role if one-case
guard prevents reuse. No Activity, native ingress or permission; verify actual
CRC heartbeat/global-position boot clock in a distinct run/boot, original AP
launch/stage/EOF and no MAVLink application TX. PID/JSON labels are not boot proof.
The observation's normal managed actor closure may account its healthy budget,
but never grant flight/ground/mission/EEPROM-retention credit.

## Fixed constraints and verification

Keep 100/200/250 ms, speedup1/catchup500 ms, full frames, fsync-before-sensor,
artifact32 MiB, metadata100 MiB, export192 MiB, native/registry limits, counters,
single-case actor guard, disk floor10 GiB and all power guards. Rebudget explicit
role/ledger reservations under the existing caps, never hide new actors or reuse
legacy r301/r302 receipts. Preserve the existing code/mock execution hold.

Builder A owns the isolated expected-fault owner/scenario/runtime and role/budget
joins. Builder B owns generic native OPEN/fence/recovery adapter and tests in a
separate module; agree API before shared integration. Contractor owns integration,
source/protected readback and final evidence; independent QA reviews actual code
and adversarial tests. Never claim independent Android acceptance from fixtures.

Tests must execute actual adapters with mock transport and original-format byte
fixtures, including P256 where relevant: all three fault kinds, lost effect,
duplicate delivery, wrong target/boot, fake revocation, stale clock, OPEN/used/
pending/truncated journals, PID reuse, failed lock, partial recovery/commit,
writer/metadata/SDK failures, interrupted publication and immutable old source.
Show an executable mock sequence through all G3 stages and continuation to the
G4 prerequisite boundary; never synthesize a G4 flight acceptance.

Baseline is the actual old path: ExpectedInterruption -> fail_case -> permanently
active escrow. Improvement is a complete proved expected-interruption terminal
with unchanged failure barriers, not test count. Direct LLM control is not an
appropriate deterministic safety/byte-integrity baseline. Resource/performance
and Android acceptance remain NOT CHECKED until a later authorized live task.
