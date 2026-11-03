# H12 measurement baseline

Root alone owns actual actors, candidate freeze and independent acceptance.
Keep H11, G106 failure, ENDURE and all handoffs unchanged. This revision adds
diagnostic attribution; it preserves the redundant second snapshot deliberately.
There is no performance repair claim and no automatic G1 retry.

## Selected source and source gate

Use `PYTHONDONTWRITEBYTECODE=1`, `AERIS_REPOSITORY_ROOT` set to the repository,
and `planning/betarc01/runtime-h12/source` before the repository on sys.path.
Before HOLD only, run `prepare-source-gate.py --node /usr/local/bin/node --write`
to atomically generate the exact two new source contract assets. After HOLD,
only inspect `aeris_runtime.pipeline_contract.require_closed_contract()`.

Root's pure candidate freeze uses source root `planning/betarc01/runtime-h12/source`,
the original native-build-receipt from candidate
`5e3c5d69967e415867848208f76e8a9a5b5877a24f36497d2b825d3e64159810`,
and an independent QA gate matching all source files and product pins. Call
`aeris_runtime.candidate.freeze(root,receipt,qa_gate,label='beta-rc01-h12-health-measurement',preview_only=True)`.
No new APK, signature, native source or build is needed. Root may freeze only
after independent QA and original cap/resource checks. All11 historical artifact
pools,14 owners, future60,686,336 bytes,20/100 MiB caps,100/200 ms guards,
250 ms input freshness, disk/power/native/export bounds remain unchanged.

## One admitted measurement

Only fresh slot `m1001`, run `beta-rc01-health-measure01`, seconds180, is added.
Future m1002/g107/m1003/m1004/m1005 are not admitted by this decision or entry.
Historical slots retain historical evidence and are not permission to repeat them.

Entry:

    root-measure-h12.py --candidate C --candidate-sha D --spec S --intent I --intent-sha ID --install-stage-proof P --install-stage-proof-sha PD --slot m1001 [--inspect]

Intent: format `aeris-h12-root-status-measurement-intent`, status
`ROOT_SOURCE_QUALIFIED_STATUS_ONLY_MEASUREMENT_NOT_QUALIFICATION`, fields
candidateSHA256/specSHA256/entrySHA256/slot/run/prerequisiteSHA256, exact hashes.

Prerequisite is an exact object, no invented G106 boot:

    format: aeris-h12-root-measurement-prerequisite
    version: 1
    status: ROOT_LAST_VERIFIED_M902_PLUS_FAILED_G106_CLOSED_NO_G106_BOOT_CLAIM
    candidateSHA256: <new H12 D>
    selectedAPKSHA256: <unchanged selected native APK>
    authorityRestorable: false
    lastVerifiedSlot: m902
    lastVerifiedCandidateSHA256: 7dedae72939ba8b573d2fc56dfe4bd9786dada70a8d3a5467690397121aa491d
    lastVerifiedReportSHA256: 30e5aa303a6c84ea25449dffea84188b443f514611c6a7897520674d84e2b706
    lastVerifiedKernelBootUUID: e283e3ba-2b14-4d6d-9cbb-d447c0f2e50a
    failedSlot: g106
    failedKernelBootUUIDCaptured: false

Source-bound prior-originals asset fingerprints every input used. The prior
consumer replays full actual m902 SDK/commands/TAR and normal physical closure;
separately it requires G106 failed pre-Activity command prefix and exceptional
physical closure. G106 emulator exit0 is not successful campaign acceptance:
guardian process exit1, failure disposition and original owner failure remain.

`--inspect` validates source/intent/prerequisite and pure preview without actors.
Actual entry requires current admission before creating the fresh scope. It uses
STATUS-only root reads, no Activity/install/admin/AP/archive/control permission.
It observes a new stable boot at0/30 seconds, captures complete private original
TAR, and requires exact original m801 TAR SHA plus full83-file/9-directory table.
Different current bytes refuse. It closes SDK/guardian normally, retaining raw
commands, original IPC traces and `reports/coldboot-h12.json`. Closure and terminal
say measurement, not qualification or G1. Failure is not retried automatically.

## Diagnostic interpretation

New `AHIPC12` version2 framing keeps8 exchange slots, META1024, HEADER4096,
MAX_FILE49152 and original request/response bytes. Guard/IPC clocks remain exact
nanoseconds. At most28 auxiliary wall/thread-CPU spans per exchange are retained
in preallocated memory; only cold export packs/compresses timing. Auxiliary
start/wall/CPU are floored to1 microsecond, with explicit overflow failure.
Cold decompression has a fixed output bound. Old H11 framing remains unchanged
and is not silently accepted by the new decoder.

`accept` includes accept call idle wait/return; cross-process original client
send/server begin clocks locate queue delay. `parse` includes request receive
and parse. `check`, two failure checks, audit/state wait/hold, liveness, two
snapshots, encoding/send, client receive/socket close/error annotation/finalize
provide measured boundaries. Wall minus thread CPU combines waiting/scheduling;
it does not identify GIL, OS scheduler, storage, or another process as the cause.
The completed-client-exchange maximum is a bounded sequence/elapsed counter.
It explicitly excludes timeouts without exchange_end and post-error cleanup.
When rawRetained is false it is not a replayable original or a whole-run stage
maximum. Retained raw remains the finite final8/first client failure context.

Recorder faults remain visible and fail closed. A fault discovered after a
successful server send cannot retract bytes already delivered or retroactively
revoke a client response; server finalization clears server acceptance and
latches endpoint/health failure. Original client deadline/freshness/binding
checks remain authoritative. Never report auxiliary data as health authority.

After Root's original raw/physical review of m1001, choose an evidence-backed
repair or host resource qualification. Success alone authorizes neither G1 nor
any second automatic measurement.
