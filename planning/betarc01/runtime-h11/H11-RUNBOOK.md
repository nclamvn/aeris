# H11 source continuation and finite actual gates

No actual SDK/AP/native actor is launched by Builder. Root owns admission, independent cold acceptance and all actual commands. This runbook is a source/metadata contract, not admission. Keep original H10/H9/older source/candidates and all raw/ENDURE/handoffs unchanged.

## Selected source and pure preview/freeze

Use fresh interpreter with `PYTHONDONTWRITEBYTECODE=1`, `AERIS_REPOSITORY_ROOT` exact repository, source root `planning/betarc01/runtime-h11/source` before repo on sys.path (use -P for -c/stdin). Read-only source contract `aeris_runtime.pipeline_contract.require_closed_contract()` must PASS. `prepare-source-gate.py --node /usr/local/bin/node --write` is PRE-HOLD ONLY, uses existing atomic COW for exact two new generated assets; never run it after HOLD/freeze.

Root creates an independent QA gate JSON with status PASS, `sourceSHA256` exactly every selected source file as candidate.freeze computes, `nativeBuildReceiptSHA256` of original H10 native-build-receipt.json, and `productSourceSHA256` equal new product-input-closure pins. Use original predecessor `evidence/nativejournal17/candidates/5e3c5d69967e415867848208f76e8a9a5b5877a24f36497d2b825d3e64159810/native-build-receipt.json` with `aeris_runtime.candidate.freeze(root,receipt,qa_gate,label='beta-rc01-h11-evolved-continuation',preview_only=True)`. It computes exact same prospective manifest/allocation without writes. Only Root may call freeze without preview after independent QA/current resource pass. No APK build or signature is required; original APK remains eed4ba7851897af3fb57cd29005a84df41e39a5d97b5ae510baf02321ddc5c17.

Pure casepreview: `aeris_runtime.preview10.preview(candidate,digest,R/'evidence/betarc01'/slot,R/'planning/betarc01',spec,seconds=180)` before any slot creation. Keep all11 artifact pools, caps20/100MiB, owner14/future60686336, disk10GiB+reserve/forecast, all timing/power guards.

## SDK m901/m902

Entry `root-reconcile-h11.py`:
`--candidate C --candidate-sha D --spec S --intent I --intent-sha ID --install-stage-proof P --install-stage-proof-sha PD --slot m901|m902 [--inspect]`.

Intent format `aeris-h11-root-sdk-positive-intent`, status `ROOT_SOURCE_QUALIFIED_SDK_ONLY_POSITIVE_CLOSE_NOT_FLIGHT`, candidateSHA256 D/specSHA256/entrySHA256/slot/run/prerequisiteSHA256. Runs stay `beta-rc01-sdk-reconcile01` and `beta-rc01-sdk-reconcile02` respectively within fresh slot namespaces.

Prerequisite format `aeris-h11-root-sdk-prerequisite` version1. m901 status `ROOT_COLD_VERIFIED_PRIOR_FORENSIC_NORMAL_CLOSE_NOT_QUALIFICATION`, priorSlot m801, actual priorKernelBootUUID from original m801 last sample. m902 status `ROOT_COLD_VERIFIED_NORMAL_SDK_CLOSE_NOT_FLIGHT`, priorSlot m901, priorReportSHA256 of m901/reports/coldboot-h11.json, normalSDKExit0NoForcedKill true. Both bind candidateSHA256, selectedAPKSHA256, authorityRestorable:false and4–8 originalEvidence file refs. Original refs use exact path/bytes/sha256. Both SDK reports `reports/coldboot-h11.json` keep original commands/TAR/0and30s observations and actual normal SDK closure; no Activity/install/APPLY/AP. Each new cold table must be exact83file/9dir anchor, not just pending0 or logical generation count.

Root cold-qualified proof for G1: format `aeris-h11-root-reconciled-sdk-cold-acceptance` version1; status `ROOT_COLD_VERIFIED_RECONCILED_TWO_NORMAL_SDK_BOOTS_NOT_FLIGHT`; candidateSHA256 D; slots [m901,m902]; actualKernelBootUUIDs two distinct observed boots; SDKExitZeroNoForcedKillBoth:true; authorityRestorable:false; 8 roles m901Observation/m901Guardian/m901SDKProcess/m901Private/m902Observation/m902Guardian/m902SDKProcess/m902Private exact refs. Additional anchor fields: anchorRawSHA256 m801SHA, anchorFileTableSHA256 SHA(canonical(sortedJSONrichTable)+'\n'), APKSHA256 and nativeSourceSHA256 from selected shared asset. `continuation_h11.anchor.source_replay()` yields raw/table values for independent comparison, not an acceptance by itself.

## G1 g106

Entry `root-native-h11.py --candidate C --candidate-sha D --spec S --node N --run beta-rc01-native01 --slot g106 --install-closure-proof Q --install-closure-proof-sha QD [--inspect]`.

G1 exact current source: initial83cold replay, two fresh native sessions/public mission save/open/close/rollover, original current cold export, exact old83conservation/declared newSTATUS/AJ02/workspace and append-only registry, lossless source seal, Nodeunused proof using source-bound shared prior10/direct2 +2fresh arithmetic, managed writer drain/normal companion/SDK closure. No flight or signature-input credit from two empty native journals. Full Node mock is only synthetic file/ref model, never actual SDK/ADB acceptance.

Root's G1 independent acceptance may be recorded for maintenance as format `aeris-h11-root-native-gate-acceptance`,version1,status `ROOT_COLD_G1_ACCEPTED_NO_FLIGHT`, slot g106,candidateSHA256 D,closedNativeTARSHA256 exact,authorityRestorable:false,flightAcceptance:false, original raw refs and independent full semantic/physical review. It is not generated automatically by Builder.

## Explicit capacity boundary m903, then used boundary m904

`root-maintenance-h11.py --candidate C --candidate-sha D --spec S --node N --run <fresh-owned-run> --campaign-slot m903 --storage-anchor A --storage-anchor-sha AD --unused-capsule U --unused-capsule-sha UD [--inspect]`.

m903 only after independent G1 acceptance and new exact cold full state. Root unusedcapsule format `aeris-h11-root-unused-maintenance-acceptance`,version1,status `ROOT_VERIFIED_ALL_CURRENT_DIRECT_CLOSED_UNUSED_NOT_FLIGHT`,candidateSHA256 D,sourceG1Slot:g106,authorityRestorable:false,historicalG105Accepted:false,current registryHead,closedNativeTableSHA256 SHA(canonical(g106fullrichTable)+'\n'),generations sorted4exact. originalEvidence exact6roles: g1Acceptance/g1Terminal/g1CaseClosure/g1GuardianClosure/g1SDKClosure/g1ClosedNative refs. Required original paths g106 reports/owner-terminal.json,reports/native17-case-closure.json,guardian/closure.json,diagnostics/guardian-process/close.json,sessions/beta-rc01-native01/native-closed.tar. Guard replays original G105sixSTATUS + freshG1allboundedSTATUS/keys/zerojournals/normalclosure/currentcold exact before first administrative action; g105 stays FAIL. Source receipt asserts only CLOSED/UNUSED current generations, not a successful old campaign. Existing generic receiver keeps UNUSED/sourceClosedStatusBound:false honestly. PREVIEW/APPLY attempted once each; unknown outcomes stop, never resend. All4 originals move exact to archive; expected active0. No automatic m903 invocation in G1.

m904 uses the same explicit maintenance entry with `--campaign-slot m904`, no unusedcapsule flags, and existing actual-used-source storage anchor/approved-source capsules. Used-source signed STATUS/P256/RC/clock/Root-original inventory replay cannot be replaced by this UNUSED guard. Root needs separate actual G2 accepted source capsules before m904. G2/G3/G4 source workflow remains existing root-owner-h11.py and source-held scenario-rc01.py with new actual storage anchors, no old75decoder fallback.

## Forensic fallback m905

Entry `root-capture-h11.py --candidate C --candidate-sha D --spec S --intent I --intent-sha ID --prerequisite P --prerequisite-sha PD --slot m905 [--inspect]`.

Retains H10 finite forensic schema `aeris-h10-root-forensic-intent`/`aeris-h10-root-forensic-prerequisite`, but source-held slot m905 and fresh failed H11 priorSlot in g106/g201/g202/g203/g204/g301/g302/g303/g304/g401/g402. Prerequisite status `ROOT_COLD_VERIFIED_H11_FAILED_PHYSICALLY_CLOSED_NOT_QUALIFICATION`; binds currentcandidate/sameAPK/baseAPK/actualpriorboot and4–8 rawphysicalclosure refs; exact Rootintent binds entry/spec/prereq. No Activity/install/admin/archive/AP. Root64MiBbounded fulloriginalTAR capture + genuineSDKclose, explicit forensic NOTqualification/NOTG1, no registry/pending/private-conservation claims. Normal SDK qualification remains exact83; this fallback never relaxes it or auto-continues a failed slot.
