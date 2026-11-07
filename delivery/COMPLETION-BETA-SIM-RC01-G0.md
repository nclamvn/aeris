# BETA-SIM RC01: G0 review and code/mock handoff

7 November 2026. **NOT READY. The integrated G0–G4 milestone is not complete.**

The user authorized artifact 32 MiB for this milestone. Metadata remains 100 MiB,
HostHealth 100 ms, writer/UI 200 ms, freshness 250 ms, speedup 1, catchup 500 ms,
full frames, fsync-before-sensor and the 10 GiB disk floor remain unchanged.

## Implemented and checked

- [TIP/ADR](../planning/betasimrc01/TIP.md) locks the integrated outcome, release
  identity, operation sequence, explicit archive boundaries and finite repairs.
- [Campaign contract](../planning/betasimrc01/campaign.json) covers fresh install,
  two cold boots, native journey, two short flights, three polygon and three
  corridor corpus flights, link/AP/app faults and one integrated 600-second
  interval within a 760-second recording budget.
- The reservation checker proves the proposed nominal sequence stays within
  eight direct journals: three planned archive batches retain eighteen original
  generations and six remain direct at the end. These are reservations, not
  observations of actual native close or archive operations.
- The new genesis verifier recomputes the anchor from original install commands,
  selected APK/path/UID, bootstrap authorization and original TAR. It rejects
  substituting candidate/profile/certificate, summary-only UID/head, clock
  reversal, wrong device, incomplete capture and corrupted TAR. The regression
  uses historical m1905 originals; it gives a new candidate no gate credit.
- Only four files in the already mutable staging runtime changed: the artifact
  cap, its policy arithmetic and two refreshed source-closure assets. Preimages
  and authorization are retained. No previous candidate was rewritten.
- [Bounded verification](../evidence/betasimrc01/verification02/report.json):
  **84 scenarios passed** across 22 contract/raw-replay checks, 46 actual product
  module tests with mock providers, and 16 existing fresh-runner fault checks.
  The repeated verification is regression, not another 84 unique scenarios.
- [Source-only gate03](../evidence/betasimrc01/source-budget-gate03.json) checks
  171 staged runtime files, 273 writer sites, 14 owners and 16 frozen leaves.
  It is not proof that the new campaign is integrated or Android-qualified.

## Why G0 still blocks launch

| Open issue | Evidence and required resolution |
|---|---|
| Metadata lifecycle across the whole release | The current per-owner future envelope is 60,686,336 bytes. Its nineteen-owner conservative sum is 1,153,040,384 bytes against a global 104,857,600-byte cap; each owner currently bounds two cases. This is a cap-sum incompatibility, not a measurement proving that all attempts used that memory/storage. Implement and source-check shared whole-campaign metadata ownership under the existing cap before promising the full sequence. |
| Genesis still coupled to an old attempt | The selected runtime still loads static m1905 genesis. The new raw verifier is implemented but is not yet wired through SDK qualification, native descriptors and continuation checks. |
| Corpus not represented by held execution roles | The old role plan has one polygon and one corridor launch role. Six separate corpus launch roles and their inventory/duration/driver bindings are absent. One campaign manifest must drive all of these together. |
| Whole-run disk reservation does not fit | Conservative retained-cap reservation is 33,905,046,656 bytes, about 31.58 GiB. The final audit observed about 17.81 GiB free. This is the full campaign budget including originals, new AVD and short diagnostic reserves, not a change to the 10 GiB floor. |

The approved artifact budget now fits: eleven retained pools use 25,124,864 bytes;
the exact source/allocation preview projects 25,919,488 bytes (24.71875 MiB), below
32 MiB. The full-version plan reserves 2 MiB for the initial version and 2 MiB
for each of two diagnostic repair versions, leaving 2,138,112 bytes unassigned.
The preview creates no candidate and does not authorize a launch.

## PM disposition

Do not start G1 merely because the latest short mock suite is green. Continue
within **this milestone**, implementing the shared metadata lifecycle, release-
derived genesis binding and complete role manifest as one runtime integration.
Then rerun mock and freeze one exact development release. Qualify its two cold
boots and native journey before the first short flight; G2 and G3 must pass
before the single G4 interval. A changed release invalidates runtime gate credit.
Do not add another per-fix launch branch or increase metadata to hide this gap.

No Android emulator, SITL flight, new APK, software candidate, production
signature, manual takeover or 600-second acceptance run was created in this
increment. G0 remains BLOCKED; G1–G4 remain NOT CHECKED for this release.

## Preservation and limitations

[Readback02](../evidence/betasimrc01/protected-readback02.json) rechecked all 68,626
protected paths: 68,624 match historical content, with only the two unchanged,
previously recorded README/roadmap differences. There are zero protected missing
paths, zero new differences and no wrong explicit symlink target. All 49
candidates in the eleven guarded pools and 9,647 references/content objects pass.
The original source/candidates and ENDURE histories were not rewritten; no claim
of continuous historical path presence or 24-hour ENDURE acceptance is made.

The first broader scan also inspected nineteen older candidates outside those
guarded pools and found 32 missing references. Their age/cause is unknown; no
restoration or deletion was performed. Its FAIL receipt is retained, with the
scope difference recorded in [preparation notes](../evidence/betasimrc01/preparation-notes01.json).
These findings are not silently counted as protected-pool passes.

This is self-verification by the implementing agent. Actual Android UI, media
FPS, flight performance, SAF receiver flow and hardware readiness are untested
in this increment. No temporary project copy, dependency install, compiler scratch
or Docker image was created, so no scratch cleanup was required. No commit/push
was requested or performed.

Entry point: [README and reproducible checks](../planning/betasimrc01/README.md).
