# CYBER65 · Contract and mock/replay completion

15/10/2026 · **DONE / READY_SCOPED_MOCK_REPLAY**. Seven authorized preparation requirements implemented and verified; this is not a hardware/customer acceptance or product readiness percentage. One agent performed specification, implementation and verification sequentially; no independent human audit claimed.

Delivered an isolated reusable module at [pilot/cyber65](../pilot/cyber65/README.md), typed contract, authored raw-frame corpus, replay/inspection functions, unit tests, independent Python wire oracle, scoped regression harness and [roadmap progress overlay](ROADMAP-CYBER65.md). No UI/server, native/Fly integration or signed release was added.

## Results and requirements

| REQ | Delivered / checked evidence |
|---|---|
| C65-01 Phase One contract | Versioned descriptor, null client model/firmware/lens/API/calibration, strict units/controls and explicit unsupported hardware seam. Unknown profile cannot send. Synthetic mapping is generic P22/T25 MAVLink, not a Phase One API implementation. Unit and unknown-profile corpus checks |
| C65-02 dual-operator | Local mock credentials, explicit exclusive per-scope claims, role checks, freeze/consented transfer/release/revoke/expiry, session/config/epoch tickets and no automatic restored ownership. Clock failure latches; operator/link/boot faults tested. No flight command mapper |
| C65-03 multipayload routing | Three camera fixtures (component100, proxy1/device2, component101), shared manager154/device1/2. Target explicit and independent of view, serialized ambiguous keys, wrong recipient/device/system rejected, no retry/failover. Independent raw TX oracle |
| C65-04 conservative review | Intent/send/accepted/in-progress/rejected/consistent-unattributed metadata/file declaration separated; actualImages=0. Explicit nonfinite tags retain raw command bytes; tamper/rehash/incomplete/false physical claims rejected with trusted replay digests. Import grants no authority |
| C65-05 corpus | 44 persisted authored scenarios with raw hex, fixed expected states/ownership/send counts; 180 assertions. Covers positive target routes, conflicts, transfers, stale/expired/foreign identity, link/operator loss, reboot, corrupt/fragmented/duplicate frames, capability loss, clock faults and uncertain send |
| C65-06 verification | 33 new unit tests +44 scenarios +157 inherited P22/T25 regression tests PASS; 234 canonical checks, zero final failures/skips. Independent Python oracle: 392 assertions across29 mock TX frames. Nine syntax/AST checks PASS; no full app build/type compilation |
| C65-07 preservation/resources | 24,510/24,510 protected paths exact; 5,051 ENDURE files exact; original P22 after-hook receipt unchanged. About24.45GiB free at final inventory check; new allocated artifacts about13.66MiB within16MiB budget |

Tests are counted once at their latest applicable version; 180 corpus assertions and 392 oracle assertions are not additional physical scenarios. Oracle uses a separate stdlib decoder/layout/CRC path, not the JS codec; it checks captured mock TX and computed endpoint exclusion, not actual peer execution. P22 reference C vectors were reused read-only, not rebuilt. Final-source replay reproduces retained attempt05 reviews with only the explicitly checked ACK-label correction described below.

## Retained failures and refinements

- Driver attempt01 failed before receipt publication because optional diagnostic fields were undefined and the canonical serializer refused them. Incident retained; no full raw scenario receipt is claimed for that attempt. Driver now uses explicit null/empty arrays.
- Attempt02 retained5 failed scenarios. Synthetic proxy discovery lacked a focus capability used by the positive fixture; the new corpus explicitly advertises that synthetic capability. Two expected-error patterns were narrower than the actual disconnected-authority refusal. Guards were not weakened; fixture/expectations changed only in the new module. Source/corpus snapshot retained in source-attempt02.
- Unit attempt01 retained1 failure: a raw-budget receive refusal could leave historyComplete=true. New wrapper now latches incomplete evidence, revokes local authority and prevents complete-history acceptance. Source snapshot retained in source-unit01; unit02 onward verifies the fix.
- ACK stage reporting was refined to distinguish IN_PROGRESS and REJECTED. Final-readback01 deliberately retained FAIL because it expected the previous aggregate label's exact digest; its44 scenario assertions themselves passed. Readback02 permits only the explicit label change in2 rejected transactions and verifies all44 final-source results. No old receipt was rewritten. Latest unit04 includes a separate ACK-in-progress check.

The inherited P22 test has an after-hook writing `evidence/protocol22/corpus-replay.json`. Its assertions were run through a new derived harness that changes only import/fixture paths and the output receipt to CYBER65. Verification checks exact derivation and the original protected corpus SHA. No old helper was run to overwrite frozen evidence.

## Limits and remaining customer gates

Phase One model/API/licence/gimbal/physical compatibility, actual capture/original image/video, production authentication, two physical stations/radios and receiver authority enforcement remain **NOT_CHECKED**. All contract camera IDs are fixtures. LiDAR is an unmapped slot; thermal/corona fixture labels do not establish sensor integrations. No four-payload physical capacity, endurance, environmental, NDAA or DJI/RAGAS superiority claim follows.

Mock authority policy is proposed engineering data, not approved CyberHawk flight behavior. Two identities share one synthetic GCS; CRC/local epochs and caller-bound context are not authenticated remote freshness. An unsigned same-key delayed remote reply after a new generation cannot be ruled out cryptographically. Application grant also cannot override missing gimbal-manager authority. Ambiguous keys remain fenced until explicit new generation; this discrete-transaction corpus is not qualified continuous-control UX.

Source/candidate/SOT/ENDURE, historical CYBER64 decisions and RESTORE125 records stayed byte-identical. No SDK/APK/install/build/SITL/emulator/soak/flight command, software signature, external contact or publication occurred. Existing AUTO63/Home gap remains PARTIAL. Hash endpoint checks do not prove continuous path presence or24h acceptance. No project/tmp copy or dependency/build directory was created; scoped source snapshots are retained evidence, not disposable full-project copies. No cleanup/deletion was required.

## Next gate

Use the contract to review exact customer Phase One inventory/API and the two-operator identity/handover/loss/emergency policy (U03–09/U18–20). Native interface preparation can reuse these seams under separate scope. Only after that, qualify actual device adapter, two-station bench/input/video, HIL faults and controlled flight with real media. Current module does not grant those integration or flight permissions.

Evidence: [verification](../evidence/cyber65/verification.json), final source pins, unit-attempt04.txt, regression-attempt01.txt, attempt05-replay.json, final-corpus-readback02.json, wire-oracle02.json, retained earlier failures/source snapshots and artifact-fingerprints.json.
