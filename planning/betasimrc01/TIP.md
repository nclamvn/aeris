# BETA-SIM RC01: one integrated release

## Outcome and scope

One development APK, one held host runtime, one new owned Android profile and one
mission/session model must complete G0–G4. The final result is an internal
simulation beta, not hardware readiness. Flight, payload and camera execution are
reported separately. Synthetic captures remain `actualImages=0`.

Contractor decision, implementation and verification are performed sequentially
by one agent. This is self-verification, not independent human or agent review.

## ADR: replace per-fix qualification with a release transaction

Reuse the existing ProductActivity, mission compiler, managed terminal observer,
native input, Guardian, writer, raw replay and receiver. Do not add another flight
engine, UI stack, per-case runtime copy or parallel controller. The campaign owns
ordering and resource reservations; existing owners retain all flight authority.

The release is bound before execution to APK, certificate, runtime, firmware,
physics, profile, scenario corpus and guard policy hashes. Cold-install genesis
is an output of this selected release, not a frozen input copied from m1905.
Its UID/APK installation path and registry head must come from raw commands and
the original complete private TAR. Two different cold boots must preserve those
bytes before Activity. An anchor assembled from summaries alone cannot qualify.

All later registry checks continue from the latest verified head. They never
pretend the profile is pristine again. An OPEN/pending/unresolved journal stops
the run; historical g110 recovery remains outside this release's critical path.
There is no automatic archive, reset, retry, permission restoration or resume of
an uncertain flight. A process crash is an unresolved attempt requiring replay.

## G0–G4 and journal allocation

1. G0: source closure, unchanged protected paths, signature, source-bound launch
   roles, actual resource inventory, full remaining-budget admission and mock.
2. G1: new profile/bootstrap, two cold boots, native journey/restart. Two native
   journals must prove UNUSED before a separately recorded cold archive boundary.
3. G2: polygon and corridor short flights, then three polygon and three corridor
   corpus flights. Each uses the shared KML model through preflight, semantic
   upload/readback, AUTO, landed/disarmed review and SAF/independent receiver.
   Video/payload are concurrent. With two generations per case, perform a planned
   cold archive after each group of four cases, only after original UNUSED proof,
   complete backup and receiver validation. Archive retains every original byte.
4. G3: link loss, AP reboot and Android restart, with revocation and persistence.
   Budget 1+1+2 new generations; retain them directly and never infer closed
   disposition from an empty journal or from an ACK.
5. G4: manual/assisted checks within one integrated >=600-second interval, with
   760 seconds recording capacity, video/payload and final export/restart review.
   Two additional generations leave six direct journals after G3, below eight.
   No stitched intervals, earlier APKs or other profiles count as G4.

This sequence needs at most three archive batches (18 generations archived) and
six direct journals in the successful nominal path. Every boundary is explicit;
the scheduler does not execute archive automatically. A journal with actual input
in an AUTO tranche fails the UNUSED precondition. Used-journal archive support is
not silently assumed and cannot unblock this release.

## Budget and stop rules

User authorized artifact 32 MiB for this milestone, retaining all eleven older
pools. Initial candidate growth <=2 MiB, two repair-version reservations <=2 MiB
each, plus 2 MiB unassigned margin; metadata remains 100 MiB. These reservations
are bounded estimates, not permission to grow an existing artifact or reuse a
failed slot. A changed release invalidates runtime gate credit; it cannot collect
passes from earlier releases. No automatic launch of a repair version.

Whole-run disk reservation sums the existing per-case raw/clock/main/transport
caps, shared pools once, AVD initial userdata/cache, closure reserves and two
short diagnostic allowances. Retained evidence is never credited as free space.
The measured per-launch admission remains mandatory even after this forecast.
Existing HostHealth 100 ms, writer/UI 200 ms, input freshness 250 ms, speedup 1,
catchup cap 500 ms, full frame recording and fsync-before-sensor remain intact.

At most one reproducer, one causal change and one recheck per hypothesis; at most
two such blocks before a recorded PM architecture decision. Infrastructure
refusals are BLOCKED, not flight failures or passes. If the complete budget or a
required runtime binding does not fit, stop before creating an AVD or flight slot.

## Build / verify deliverables

- Machine-readable campaign sequence and resource arithmetic against current
  policy, including the complete retained history and candidate forecast.
- Dynamic genesis/cold-boot verifier using raw recorded commands and existing TAR
  replay, with substituted UID/path/profile/candidate/boot and truncated evidence
  rejected in tests.
- Journal reservation simulator enforcing all boundary preconditions before any
  launch; crash/restart and failed gates cannot silently advance the campaign.
- Source-held runtime adaptation and exact candidate closure, then actual G0
  admission. Do not label the planning controller a completed flight integration.
- G1–G4 original records, checked by existing semantic, crypto, raw and SAF
  verifiers. No gate credit from a supplied `status: PASS` summary.

The direct-tool baseline is the existing manual launch/replay sequence. This
increment aims to remove operator sequencing errors and quota surprises; its
benefit is not yet measured on actual full-campaign execution. No LLM is needed
on the deterministic flight or acceptance path, and no DJI superiority is claimed.
