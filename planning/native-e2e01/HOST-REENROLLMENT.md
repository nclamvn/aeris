# Host identity after reboot: proposed one-time re-enrollment

## Observed blocker

Original selected runtime fails before any writer grant at
`ARTIFACT_COMPRESSED_STORAGE_SCOPE`. Five legacy compressed manifests exceed
the general128KiB source-object compression scope. They were authorized by an
exact historical physical-inode cut. Current stat differs from that cut only
in `st_dev`:16777231 is now16777229. Inode, mode, size, blocks and mtime match.
The runtime correctly refuses to invent a replacement physical identity.

Current APFS Data volume UUID:
`34810C78-64A8-4512-8682-873B9ECC43BC`.
This is a current observation. The old cut did not bind a volume UUID, so this
does not establish that the old device identifier belonged to that same UUID.
Do not claim retrospective proof of a stable volume identity from this alone.

Source/current-actor six-lock contracts also contain historical device IDs.
They must be inspected together, not patched only after each failure is reached.

## Proposed bounded change

1. Under a quiescent, exclusive cold verifier, read all protected originals and
   selected source/APK/profile by exact expected SHA. Verify original escrow,
   registry, ledger and35 lease records without adopting prior authority.
2. Observe the current APFS UUID, boot UUID, process epoch, nofollow identities
   and all-fork physical storage. Count the whole current footprint and all
   retained history/reserves. No historical compressed-size discount is inferred.
3. Acquire the six current kernel locks exclusively; prove all old producers
   absent relative to their historical boot (a reused PID is not the old actor).
   Publish a new receipt containing old references and current observed facts.
4. A successor candidate binds this new receipt and current exact lock/storage
   contracts. It treats the old cut as history, never rewrites its bytes, fakes
   `stat`, mutates frozen globals or fabricates the old device number.
5. The new bootstrap must cold-validate the original source graph without
   executing the obsolete current-host check as an authority grant. It then
   validates the successor's current-host guard before any writer or actor.
6. Mock the full bootstrap in two fresh processes plus corrupt SHA, wrong UUID,
   different inode, changed allocation/mode/mtime, symlink, busy lock, stale
   receipt, new boot and lease refund/recovery attempts. Refuse every mismatch.
7. Seal exactly one successor and its complete lifecycle budget within current
   caps before runtime. If it cannot fit, report the complete blocker; do not
   consume reserve or ask for piecemeal cap increases.

This is a trust-contract change, not permission to ignore device mismatch. It
preserves temporal, flight, quota and operational guards. It needs a one-time
explicit decision because the current instruction preserves every guard and
the existing source has no host re-enrollment rule. No re-enrollment or runtime
launch has been performed by this proposal.

## Whole-milestone budget disposition

The unused R1 had42,303,488 artifact bytes including5MiB reserve, leaving53,248
bytes. Re-attestation code, receipt, successor bootstrap and retained R1 must
all be included in a forecast before packaging, using the already reviewed
byte-preserving storage optimization only if required. Metadata remains101MiB.
No amount for a new successor is assumed admitted by this design.
