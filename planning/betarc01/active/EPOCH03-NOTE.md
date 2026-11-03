# Guardian causal observation epoch03

Preparation only. This note supersedes only the SDK slot/run and history-count references in the preserved RUNBOOK. It does not authorize actors, freeze a candidate, repair HostHealth, or accept Beta.

The one cross-process component observation accepted355/355 mock exchanges in20.380s. It did not reproduce the100ms failure. Its C-wrapper wall/CPU markers cannot distinguish kernel time from OS/GIL scheduling. The failed m1101 and its immutable candidate/HOLD02 remain failed and unchanged.

The same active runtime now records an optional `peer_c` observation. Original peer PID calls, schema/nonce/source/endpoint/liveness checks, double snapshots and100ms timing boundary are unchanged. There is no warm connection, PID cache, timer subtraction or priority change. The current thread's existing profiler is never replaced. An observer fault cannot mask the original peer/transport exception; inability to retire our own hook latches the existing recorder failure path. The optional C-wrapper row is added at cold export only after all original auxiliary rows. With28 original rows, it is explicitly C_NOT_RETAINED_NO_CAPACITY. Original29th-row overflow still fails. All8/1024/4096/49152-byte bounds remain. `interpreterAtColdExport` is an export-time observation, not retrospective proof of an earlier failed call.

Version3 uses an exact source-owned descriptor and coverage join. Historical version2 is accepted only for the immutable m1001/m1101 candidate identities and exact legacy descriptor; new C rows grafted into legacy data and version3 claiming those old identities refuse. The old originals are not rewritten. A C span must match its original outer peer interval within microsecond quantization; a C exception may end before the original failure finish when peer_end was not reached.

The finite plan retains18 roles. Only sdk-first and sdk-second changed:

| Role | Fresh slot | Exact run | Seconds/new generations |
|---|---|---|---|
| sdk-first | m1201 | beta-rc01-sdk-causal-epoch03-first |180/0|
| sdk-second | m1202 | beta-rc01-sdk-causal-epoch03-second |180/0|

The first prerequisite still cold-replays genuine normally closed m1001 as measurement only, qualification:false. The second requires a genuine normal same-new-candidate m1201 and a distinct actual kernel boot. Failed m1101 is now the24th closed historical storage root, never executable or promoted. Existing G1/G2/G3/G4 and physical/native/private-TAR gates are unchanged. No G1 or SITL follows merely because instrumentation or mocks pass.

After HOLD03 and independent QA, Root alone may freeze a new immutable candidate, prepare exact existing prerequisite/intent/execution capsules and repeat original admission. One CLI is retained:

    python3 -B planning/betarc01/active/root.py --candidate C --candidate-sha D --role sdk-first --execute-authorization AUTH --execute-authorization-sha AUTH_SHA --spec evidence/nativejournal17/emulator-spec.json --intent INTENT --intent-sha INTENT_SHA --install-stage-proof PRIOR --install-stage-proof-sha PRIOR_SHA

Use `--inspect` and omit execution authorization for the exact read-only driver preview. SDK intent slot/run must be the table above; `priorWasMeasurement:true` remains mandatory for the first. Do not reuse the spent m1101 intent or slot. Root may invoke sdk-second only after independent first cold acceptance. Any original failure stops the epoch and preserves all original EOF/log/disposal evidence; no automatic retry.

Reproducible bounded source mocks, with no SDK/emulator/AP actors:

    PYTHONDONTWRITEBYTECODE=1 python3 -B planning/betarc01/active/test-guardian-epoch03.py -q
    PYTHONDONTWRITEBYTECODE=1 python3 -B planning/betarc01/active/test-health-inherited.py -q
    PYTHONDONTWRITEBYTECODE=1 python3 -B planning/betarc01/active/test-release-plan-h13.py -q
    PYTHONDONTWRITEBYTECODE=1 python3 -B planning/betarc01/active/prepare-source-gate.py --node /usr/local/bin/node

The22 new methods exercise real Unix credential calls/C exceptions, socket filtering, foreign profilers, before/after-effect cleanup faults and primary exception identity, the original two-send fault path with all28 original rows,100 seeded maximum-width metadata fixtures, actual legacy raw replay/crossgraft negatives, exact fresh SDK mapping and24-root history. Existing17 socket and12 role/prior methods are regressions, not new product acceptance. All fixtures are inside the checkout and removed. Do not mutate source, run mocks or write QA during actual actors.
