# BETA-SIM RC02: metadata, fresh genesis and corpus runtime integration

7 November 2026. **CODE/MOCK PASS; BETA NOT READY. Android–SITL not run.**

The three requested bindings are now connected to the existing mutable runtime,
not only represented in a planning checker. Historical source/candidates,
ENDURE, the old g110 profile and the separate handoff repository were not edited.

## What changed

| Requirement | Implementation and result |
|---|---|
| Whole-campaign metadata | One durable escrow carries the unspent owner and closure pools across stages. Existing MetadataBudget handles live writes and the same per-owner counters. Pending/failed writers cannot transfer credit; local ledgers are fenced before the next stage. Control publications use preserved intent/commit records. Source fixed future space is reserved for all ledgers/control records. |
| Fresh-release genesis | SDK/native qualification now derives its anchor from the same candidate's install output, actual UID/APK path, owned profile proof and original private TAR. The old m1905 path cannot qualify another candidate or become a fallback when the integrated manifest is missing. |
| Corpus in runtime | One manifest drives 20 roles, profile selection, duration, kind, fixture SHA and journal runway. Six distinct polygon/corridor KML geometries pass through the actual public fixture handler and existing mission compiler with mock providers. Wrong kind, source hash and candidate are rejected. |
| Cold continuation | New-profile continuation uses PRESENT-only domain binding and fresh registry/TAR replay, without legacy installation/rollback state. Signed-input verification selects the generic original-byte verifier. Archive acceptance still requires real receiver evidence. |
| Journal safety | The earlier G0 schedule omitted the existing two-generation repair reserve. The corrected sequence keeps nominal direct journals at six or fewer, with four explicit archive boundaries. The eight-journal limit and two-generation reserve are unchanged. |

The 32 MiB artifact cap authorized previously is unchanged. Metadata remains
100 MiB, HostHealth 100 ms, writer/UI 200 ms, input freshness 250 ms, speedup 1,
catchup 500 ms, full frames, fsync-before-sensor and disk floor 10 GiB. Export
accounting carries its existing 192 MiB cap across the new stages. No guard was
relaxed to obtain a pass.

## Evidence

- [Verification03](../evidence/betasimrc02/verification03/report.json): **112
  scenarios pass**, comprising 20 runtime integration checks, 8 public-server
  corpus checks and 84 earlier product/contract/fresh-runner regressions. Tests
  are not real flights, and repeated runs are not counted again.
- [Exact source gate08](../evidence/betasimrc02/source-gate08.json): 175 runtime
  files, 286 writer sites, 14 owners, 16 frozen leaves and 301 product input pins.
  This is a source contract gate, not Android or independent human acceptance.
- [Dependency lineage](../evidence/betasimrc02/dependency-lineage01.json): 280
  obsolete forensic receipts are no longer fresh-runtime inputs. Every original
  file remains present with its old SHA. The original 152 input classifications
  and binary asset classification stay unchanged; physical history is retained.
- [Protected readback](../evidence/betasimrc02/protected-readback01.json): all
  68,626 protected paths checked; 68,624 match historical content and only the two
  previously recorded README/roadmap differences remain. Zero protected missing
  files, zero new differences, and all 49 guarded candidates / 9,647 references
  and content objects pass.

The escrow tests exercise twenty small synthetic transactions on the actual
modified budget with scratch filesystem fsync. They cover interruption, source
rebinding, duplicate commit, attempted quota refund, stale manifest, remaining
leases, disk refusal, exports and the absence of escrow calls in live writes.
They do not establish real video/payload storage consumption or input latency.

## Admission and what remains unproved

The active source/host metadata allocation plus future reservation is about
95.64 MiB, within 100 MiB. The exact software allocation preview is 25,808,896
bytes (about 24.61 MiB), within 32 MiB, and creates no candidate.

The full retained disk forecast requires **34,546,603,776 bytes (32.17 GiB)**.
Observed free space is about **17.7 GiB**. Disk admission therefore refuses the
campaign. The 10 GiB floor was not changed into a new fixed threshold: the larger
number is the retained budget for all planned operations, AVD and reserves.

No new AVD, Android install, Activity, SITL actor, camera/gimbal command, 600-second
interval, candidate selection or production signature was created. The old APK
is only reused as a source-held development artifact; no new APK was built.

There is also a known software gate: **the fresh-profile archive executor is not
ported into the new dispatch or qualified**. Root refuses this driver rather than running the legacy archive
procedure on fresh data. The readonly fresh continuation/receiver join is wired;
the mutation path still needs its dedicated mock/receiver proof and eventual
Android qualification before the complete G1–G4 chain can advance.

After that gate and resource admission are satisfied, qualify the same release
through fresh install, two cold boots and native journey first, then the short
Android–SITL flights. Real media FPS, 200/250 ms runtime behavior, fault/reboot
recovery and the single 600-second interval remain NOT CHECKED for this release.
Do not combine older passes or infer real photos/execution from an ACK.

No temporary project copy, dependency installation or Docker build was created.
All mock scratch directories were removed. Original failure/intermediate receipts
remain; no commit or push was requested or performed. Reviews are self-checks by
the implementing agent. [Entry point and reproduction](../planning/betasimrc02/README.md).
