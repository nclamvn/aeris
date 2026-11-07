# G3 independent architecture audit

Scope: code/mock only, read-only review. No Android, SITL, AVD, source mutation,
APK/helper build, process launch, candidate or guard changes by this reviewer.

The old held 9b4b package's 456 external pins and 175 immutable modules match
before implementation; original readback is retained separately.

## Concrete required joins

1. The base create_case has an explicit one-case guard. New AP observation must
   be a separate declared owner/role, not resetting self.case or child maps.
   Four child and four diagnostic counters remain authoritative per owner.
2. A new AP boot is original CRC heartbeat and GLOBAL_POSITION_INT with bootMs,
   joined to a new owned AP launch/stage/EOF and distinct context. Replay raw
   wireHex via CommittedTransportReader/GroundWitness. A label/PID/h-p JSON is
   insufficient. Verify absence of native connection/RX/pending/forward or TX.
3. Original product end() already writes accepted=false review and PROVIDER_CLOSED
   after interruption. A dedicated seal may replay its exact workspace WAL,
   AJZ flight LINK_CLOSE and owner journal; it must not reuse nominal acceptance
   that requires failure=None and positive manual transactions.
4. Intentional AP retirement must be joined to old backend lifecycle: current
   AP-supervisor terminates AP immediately, while backend still waits for servo
   and raises SERVO_STALE_3S. Waiting 12s for UI then claiming healthy close would
   hide a real guard failure. Require source-bound capture retirement handshake
   or strict error-bound failure disposition; no blanket stale-error exemption.
5. Historical RecoveryCore06 is hardwired to one generation/three genesis rows
   and NEW_KERNEL death. A generic same-kernel loss path needs original process
   UID/boot/startTicks captured before kill, PID-reuse rejection, no-live-producer
   proof and same held guard inode/dev under lock plus bounded double reads.
6. EMPTY original OPEN can become UNUSED only after the actual evidence-bound
   recovery append/commit/readback. USED/partial/pending remains unknown and
   unarchivable without exact closed proof. A host death statement is not CLOSE.
7. Generic recovery must conserve the whole registry including prior archives
   and any new native generation, not reduce it to historical three rows.
8. A healthy expected-test terminal can advance only after original fault effect,
   lease revocation, interrupted review, complete raw/native preservation,
   normal managed writer/monitor/SDK exit0 and irreversible ledger fencing.
   Real IO/writer/clock/guard failure keeps the failed ledger and blocks escrow.
9. The code/mock holding label remains denied at Root, require_execution and
   WorkbenchRuntime.bootstrap. These source changes do not qualify live actors.

## Budget cautions

Twenty-one source-held steps still fit CONTROL1MiB (43 snapshots consume a
maximum 884736 bytes). Additional 128KiB ledger must remain in metadata100MiB.
External readInputs512 is unchanged: actual new runtime imports must be held;
redundant old stage imports may not be retained or dropped merely to fit a cap.
Old admission inserts old stage sys.path, so new G3 entry needs isolated admission
rather than mixed module origins. A copied source tree alone is not a running
integrated release or an Android acceptance.

Status: implementation/review pending. No code/mock pass or beta readiness claim.
