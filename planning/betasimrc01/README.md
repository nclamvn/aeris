# BETA-SIM RC01

Status: **NOT READY, G0 blocked**. This directory contains the architecture and
budget contract, bounded code/mock verification and a read-only admission audit.
It is not a second flight runtime and is not an accepted Android release.

The user authorized artifact 32 MiB on 7 November 2026. Only the mutable staging
runtime's artifact cap and corresponding reserve arithmetic have been changed.
Historical candidates, the old profile/g110 and ENDURE are not altered. Metadata
stays 100 MiB; timing stays 100/200/250 ms; the disk floor remains 10 GiB.

Read [TIP/ADR](TIP.md) and [the exact campaign sequence](campaign.json).

## What the current code actually does

- `control.py` validates the complete sequence, computes retained disk/artifact
  budgets and models journal reservations. Its sequence object is an in-process
  precondition model; it does not persist a campaign, issue flight commands or
  accept raw flight evidence. It must not be used as a release acceptance API.
- `genesis.py` recomputes a new-install anchor using original command receipts,
  the bootstrap authorization, selected APK/path/UID and original private TAR.
  It reuses the existing strict Registry17 replay. Its current regression checks
  historical m1905 bytes without granting credit to a new candidate. It still
  needs wiring into the selected runtime's qualification/descriptor path.
- `stage_budget.py` records the explicit authorization and preimages before
  applying the 32 MiB amendment. It is one-shot and must not be rerun to reset a
  campaign. `prepare.py` refreshes source closure and appends a source-only gate;
  it does not claim a complete release integration or select a candidate.
- `audit.py` checks current policy, source closure, full reservations and existing
  runtime bindings. It reports all G0 blockers before any runtime launch.
- `verify.py` records original output from the new contract tests, actual product
  modules with mock providers, existing fresh-runner faults and read-only audit.
- `protect.py` rehashes historical protected paths and retained candidates. It
  exposes the pre-existing README/roadmap differences rather than calling every
  historical hash a match.

From the repository root:

```sh
python3 -B planning/betasimrc01/audit.py
python3 -B planning/betasimrc01/verify.py
```

No new dependencies, AVD, SDK install, production signature or external service is
required for these commands. `verify.py` creates a new numbered evidence folder;
its final status remains NOT READY while G0 has blockers.

## G0 findings and the implementation still required

1. The selected qualification route still reads static m1905 genesis. The new
   raw verifier must be wired to the actual install output of the same release,
   then used by SDK/native descriptors and continuation checks. The new verifier
   explicitly rejects carrying m1905 evidence into another candidate.
2. The current source-held role plan lacks six distinct corpus launch roles.
   Qualification, nominal-duration lookup, restart continuation, inventory and
   driver selection must consume one campaign manifest. Adding only display
   entries or mutating a manifest after qualification is forbidden.
3. The current owner reserves 60,686,336 bytes of future metadata and bounds two
   cases per owner. Nineteen fresh owners cannot be assumed to fit one retained
   100 MiB campaign merely because each individual owner can start. The strict
   sum of their future envelopes is 1,153,040,384 bytes; this is a conservative
   bound, not observed usage. The whole-campaign envelope/owner lifecycle needs
   implementation and source-checked partitioning under the same 100 MiB cap.
   Raising that cap or issuing another per-slot quota patch is not the decision.
4. The current conservative disk reservation is 33,905,046,656 bytes (about
   31.58 GiB) for all originals, a fresh AVD and two short diagnostic allowances.
   This is a whole-milestone retained-cap sum, not a new disk floor. Per-launch
   admission remains mandatory and cannot be replaced by this arithmetic.

The next implementation belongs to this same milestone: close these three
runtime bindings together, run mock, freeze one exact release, then qualify G1
and continue G2–G4 when actual admission passes. Do not start another per-fix
release or claim G0 from code/mock counts. Existing valid intermediates remain.

## Verification provenance

The first completed bounded verification has 84 scenarios: 22 new contract/raw
regression checks, 46 actual product module tests with mock providers, and 16
fresh-runner fault tests. These are three distinct suites, not 84 real flights.
No new Android boot, SITL flight, 600-second run or beta acceptance is claimed.
All reviews in this increment are self-verification by the implementing agent.
