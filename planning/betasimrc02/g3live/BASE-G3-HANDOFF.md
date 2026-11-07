# G3 integrated lifecycle: code/mock handoff

This implementation is isolated under `planning/betasimrc02/g3`. It does not
replace any historical runtime, source-held candidate, APK or ENDURE receipt.
No Android, emulator, SITL, helper compilation or software signature is part of
this handoff. All live acceptance remains outstanding.

## One lifecycle

1. Admit the exact source-held role, profile, candidate, context and budget.
2. Observe the original fault effect and revoke flight/payload ingress.
3. Persist interrupted review with `accepted=false`; never manufacture landing
   or reuse the nominal completed-mission seal.
4. Retire the simulator context with all admitted frames, original clock/WAL
   anchors and the next unadmitted servo preserved. Physics capture drains
   before intentional AP termination. Host and guest timestamps are compared
   only through the original bounded clock correlation.
5. Close owned writers/actors and obtain normal SDK exit 0 without granting
   mission acceptance. Heavy source, TAR, raw-frame and clock replay runs cold.
6. Publish a typed expected-interruption terminal only after successful replay.
   Metadata/escrow settlement is a separate final gate. Failed proof, SDK exit,
   writer, clock or guard leaves failure preserved and blocks continuation.

## Producer loss and OPEN journals

Producer identity is captured before its loss. Recovery requires original
kernel boot, UID, PID/start ticks, lock identity, command receipts, byte hashes,
registry head/counters and the actual native transaction. A death label alone
does not close a journal or restore any authority.

Only an exact empty journal with a verified locked native `RECOVER_UNUSED`
transaction may pass the bounded gate before the next Activity. The transaction
consumes the existing request allowance. Used, pending or partial journals are
preserved as UNKNOWN/unresolved and block continuation; they are not silently
archived, reset or treated as empty. Final host-side verification replays the
original transaction and the subsequent genuinely closed generation after SDK
exit. Source-only helper code is present, but its Android compilation and
execution have not been tested.

## AP reboot observation

A separately budgeted read-only role follows the old context's verified close.
It requires a distinct run/boot, original CRC heartbeat and position/boot-time
records, fresh observation event, actual AP launch/stage/EOF, no application
MAVLink TX and no Activity/native command ingress. It grants no flight,
mission-completion, ground-state or EEPROM-retention credit. It cannot borrow
old r301/r302 receipts or reset a single-case runtime for reuse.

## Reproduce code/mock checks

From the repository root, use `python3 -B planning/betasimrc02/g3/verify.py`.
It runs separate Python processes to prevent old/new runtime module-cache
mixing, records raw outputs and hashes, runs prior regressions, and inspects
helper source without compiling it. Fixture generators are included in this
source tree; tests do not depend on ignored QA evidence files.

The campaign-ledger test executes the real reservation, file-write and escrow
state machine against mock inventory/free-space readings and a mocked SDK
boundary. Its 16 predecessor closures are explicitly synthetic placeholders;
the four G3 roles use the actual cold verifiers, followed only by a G4 quota
claim. This is not qualification of 21 product journeys, the SDK or G0–G2.

`prepare.py` seals only the new source graph and writer contract. A PASS there
means source consistency, not live admission. `protect.py` reads original
protected manifests, candidate copies and held external helpers; it never
restores or rewrites them. `admission.py` is a read-only whole-campaign forecast.
None of these tools may be used to label the product beta-stable.

## Fixed limits

HostHealth 100 ms; writer/UI 200 ms; input freshness 250 ms; speedup 1; catch-up
cap 500 ms; full frame retention; fsync before sensor send; cumulative artifact
32 MiB; metadata 100 MiB; shared exports 192 MiB; disk floor 10 GiB plus the
existing operation reserves; original power guards and all native/registry,
request, actor and per-owner limits. The new observation role is accounted
inside these existing caps. No retry, failure reset or counter refund is added.

## Next live gate, outside this authorization

Build and source-bind the helper using existing Android tools, qualify its
lock/process/commit behavior on the exact emulator, then perform short G3
Android–SITL qualification. Only a new independently qualified artifact may
advance toward the integrated 10-minute beta test. Keep the code/mock execution
hold until all those actual gates pass.
