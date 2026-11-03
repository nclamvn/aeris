# H13: integrated source, code/mock only

This turn authorizes source, bounded mock/replay and pure calculations only.
No candidate creation, APK/build/sign/install, SDK/emulator/AP/browser actor or
G1/G2/G3/G4 run is authorized. Mock success does not authorize a live case.
H11/H12, G106 failure, ENDURE and both handoffs remain unchanged. G106's deadline
cause is UNKNOWN. H12 diagnostics and double-snapshot behavior are preserved.

## One finite plan and CLI

Selected `aeris_runtime/assets/release-plan-h13.json` owns all slot/run/duration,
kind, generation and archive-boundary mappings. Python caches an immutable plan
at the cold boundary; Node binds the same asset to the selected manifest for
cold proof verification. No plan parsing is added to health, physics or frames.

| Role | Slot | Role | Slot |
| --- | --- | --- | --- |
| sdk-first / sdk-second | m1101 / m1102 | native-gate | g107 |
| unused-maintenance / used-maintenance | m1103 / m1104 | forensic | m1105 |
| polygon / polygon-repair | g201 / g202 | corridor / corridor-repair | g203 / g204 |
| link-loss / ap-reboot | g301 / g302 | native-restart / native-restart-repair | g303 / g304 |
| integrated / integrated-repair | g401 / g402 | | |

Each slot has one attempt. The plan reserves two repair generations; it creates
no automatic retry, archive, reset or authority restore. There is no g108 role.
All original guards remain: HostHealth100 ms, writer200 ms, freshness250 ms,
lease200 ms, speedup1/catchup500 ms, all frames,8 live journals,14 owners,
future60,686,336 bytes, all11 artifact pools20/100 MiB, disk10 GiB plus original
reserve/forecast, power, native/export and identity bounds.

One Root CLI, **future use only after new user authorization**:

    python3 -B planning/betarc01/runtime-h13/root-release-h13.py --candidate C --candidate-sha D --role ROLE --spec S [role arguments] --inspect

`--inspect` performs source/prerequisite/pure checks and launches no actor. It
may refuse if a future prerequisite does not yet exist. Slot/run/seconds/scenario/
remaining-generations are derived internally; duplicate identity and role-derived
overrides are refused, including `=` forms and abbreviations. Direct drivers
also verify their planned role and require an execution capsule before actors.

No execution capsule is created in this turn. Later Root must first obtain user
resume, qualify host conditions and inspect real admission, then supply
`--execute-authorization P --execute-authorization-sha SHA` without `--inspect`.
Exact capsule format is `aeris-h13-root-role-execution-authorization`,version1,
status `ROOT_USER_RESUMED_ACTUAL_EXECUTION_HOST_QUALIFIED_ONE_FRESH_CASE`, fields
candidateSHA256/role/slot/rolePlanSHA256, userResumedActualExecution:true,
automaticRetry:false, authorityRestorable:false, hostQualificationRef exact
path/bytes/sha256. This is Root's explicit authorization record, not a measured
host real-time guarantee. A mapped role or QA/source gate grants no permission.

## Same-release progression and evidence

SDK role arguments:

    --intent I --intent-sha ISHA --install-stage-proof P --install-stage-proof-sha PSHA

Intent format `aeris-h13-root-sdk-positive-intent`, existing status
`ROOT_SOURCE_QUALIFIED_SDK_ONLY_POSITIVE_CLOSE_NOT_FLIGHT`, exact
candidateSHA256/specSHA256/entrySHA256/slot/run/prerequisiteSHA256. EntrySHA256
binds `root-sdk-h13.py`; slot/run derive from the plan.

Prerequisite format `aeris-h13-root-sdk-prerequisite`,version1, fields
status/candidateSHA256/role/slot/selectedAPKSHA256/priorSlot/priorCandidateSHA256/
priorReportSHA256/priorKernelBootUUID/priorWasMeasurement/authorityRestorable:false.
sdk-first status `NORMAL_M1001_MEASUREMENT_NOT_QUALIFICATION`: prior is actual
m1001/D8fbcd6, report SHA20494dd946a368783cf88be8e59fff76b23cf1dcec00fbbf0f6859e0657cd76e,
actual boot fe4c97a1-63fe-49bc-9fee-66d107c01374, priorWasMeasurement:true.
Full83-file/9-directory original m1001/m801 bytes and normal source-bound SDK/IPC
closure are replayed. M1001 remains measurement-only and is not one of the pair.
sdk-second status `SAME_H13_FIRST_SDK_NORMAL_NOT_FLIGHT`: prior is newly closed
sdk-first on the **same new candidate**, priorWasMeasurement:false. Both new SDK
reports are `reports/coldboot-h13.json`, with fresh stable0/30-second boot reads,
complete original private TAR, root/cold/package SHA checks and normal closure.

G1 role arguments:

    --node N --install-closure-proof Q --install-closure-proof-sha QSHA

Q format `aeris-h13-root-reconciled-sdk-cold-acceptance`,version1,status
`ROOT_COLD_VERIFIED_TWO_NEW_H13_NORMAL_SDK_BOOTS_NOT_FLIGHT`,candidateSHA256 D,
slots [m1101,m1102], actualKernelBootUUIDs two distinct new boots,
SDKExitZeroNoForcedKillBoth:true,authorityRestorable:false, anchorRawSHA256,
anchorFileTableSHA256,APKSHA256,nativeSourceSHA256. Its eight originalEvidence
roles are sdkFirstObservation/Guardian/SDKProcess/Private and
sdkSecondObservation/Guardian/SDKProcess/Private, each `{role,ref}`. Source code
replays both actual reports, full private originals, same-candidate IPC and
normal closures. Old H11/H12 proof formats or candidates refuse. Root still
needs independent cold acceptance and explicit host-qualified authorization.

G1 uses the unchanged current83/gen10/direct2 anchor and exactly two fresh native
PID/epoch/key sessions. Normal source seal, full exports/results, crypto/clock
and closure consumers remain required. Empty journals earn no input/flight credit.
If g107 fails, preserve it and stop. Never infer a fix from m1001 or source tests.

Only after independently accepted g107 and a fresh exact Root capsule may
unused-maintenance consider all four proven CLOSED/UNUSED generations. Its
`--storage-anchor A --storage-anchor-sha ASHA --unused-capsule U --unused-capsule-sha USHA --node N`
uses H13 capsule formats with sourceG1Slot derived from native-gate. Original
G105 STATUS and genuine g107 closures/zero journals are replayed; G105/G106 stay
FAIL. Used-maintenance instead requires existing nonempty-source verification
after G2; it cannot use the UNUSED route. Neither runs automatically.

Owner roles use `--node N --image IMAGE --storage-anchor A --storage-anchor-sha ASHA --gate-proof P:SHA`
plus the existing gate prerequisites; integrated also requires
`--accepted-short P --accepted-short-sha SHA`. Public UI scenario, durations,
remaining requirements and capacity come from the plan. Forensic uses
`--intent I --intent-sha SHA --prerequisite P --prerequisite-sha SHA` and preserves
the finite read-only H10 capture semantics, with H13 failed-closure status and
current planned failed slots. It grants no qualification, archival or G1 credit.

## Source preparation and next gate

Reproduce bounded mocks from the repository, using existing tools only. Each
Python script selects H13/source itself; no Android/runtime dependency starts:

    PYTHONDONTWRITEBYTECODE=1 python3 -B planning/betarc01/runtime-h13/test-health-inherited.py
    PYTHONDONTWRITEBYTECODE=1 python3 -B planning/betarc01/runtime-h13/test-prior-inherited.py
    PYTHONDONTWRITEBYTECODE=1 python3 -B planning/betarc01/runtime-h13/test-continuation-h13.py
    PYTHONDONTWRITEBYTECODE=1 python3 -B planning/betarc01/runtime-h13/test-unused-guard-h13.py
    PYTHONDONTWRITEBYTECODE=1 python3 -B planning/betarc01/runtime-h13/test-release-plan-h13.py
    NODE_OPTIONS='' NODE_PATH='' /usr/local/bin/node planning/betarc01/runtime-h13/test-full-unused-h13.mjs

Expected:52 Python methods,19 full Node synthetic scenarios. The11-method
current-state suite contains24 Node predicate bites, already inside its count.
Scope: actual source/socket fault mocks, historical raw replay, wrong
candidate/boot/slot/role/quota/STATUS/crypto-context refusals and explicit
code/mock-only authorization. Six historical-prior methods remain historical;
three close/slot methods were updated for H13's new live scopes. Source test
counts are not SDK, host, G1 or Beta acceptance. Scratch is bounded inside the
checkout and removed by each test.

Before HOLD only, `prepare-source-gate.py --node /usr/local/bin/node --write`
regenerates the exact two new assets. After HOLD, inspect
`aeris_runtime.pipeline_contract.require_closed_contract()` in a fresh interpreter
with repository env and H13/source before repo on sys.path. No vendor install or
full-project copy is needed. Pure packing estimates are not candidate creation.

This handoff proves code/mock consistency only. Beta remains NOT READY. Next
actual work requires user resume, independent source qualification and original
live power/disk/host admission, then the finite same-release progression above.
