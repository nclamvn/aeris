# SDK console source and lifetime review

Review only. The sealed predecessor 557965382eb930487daae8b3732043cc0b2e43431dab79792ae8581b17868522 is unchanged. No candidate, C0, slot, AVD, Android or SITL actor is authorized by this document.

## Existing behavior

Actual selected emulator.py reserves child_output 500*1024+16384 before SDK Popen, binds the child PID, and constructs SDKConsoleOutput for exactly guardian/console.txt with maximum_each500KiB. The selected SDKConsoleOutput registers a failure producer and uses BoundedCapture plus the original OwnedOutput drain. Live stdout and stderr are merged. Up to32KiB is buffered; buffer is cleared only after the encoded record commits. EOF, byte counts and rolling SHA must agree. Failure drain preserves the original held lease; physical EOF is not a refund.

The selected storage profile reserves CONSOLE_WINDOW516KiB in child_output. A polygon additionally needs AP/backend2080768 bytes. Available2080768 cannot also fund the SDK528384. This is a real overlapping lifetime, not an arithmetic rounding issue.

raw_retention.py does not solve the live overlap. It runs only after a mission case is DRAINED, AP/backend resources are closed, a normal sealed Guardian member exists and exit0/durable drainage are verified. Fresh installation has no mission session receipt when the SDK starts. Its existing post-close copy explicitly grants zero Guardian credit.

## Smallest valid change in principle

Introduce one finite source-declared SDK console raw domain per selected slot. Bind it to the exact candidate/source/slot, Guardian writer lifetime and actual SDK producer. Reserve its full worst-case raw/task/disk cost before Popen. Stream raw console originals directly into this domain; metadata contains bounded references and state transitions, rather than the complete500KiB member. Keep the same500KiB logical capture limit and failure behavior. Preserve stderr merging and all bytes within that original limit.

This requires explicit source changes across the capture, accounting and evidence readers. It cannot be implemented by changing CONSOLE_WINDOW to zero, treating the current file as an already registered mission case, adding an unrestricted raw-path exclusion, reclassifying prior failures or refunding their leases. No new pool/cap is created. Root must prove the existing campaign raw/task/disk budget covers all retained consoles for all six roles plus physical allocation, directories and any temporary copy.

Raw payload is the original uninterpreted SDK byte stream. Source identity, launch arguments, boot/PID/start identity, progress, EOF/exit, offsets, sizes, SHA, failure/closure receipt and source-held authority bindings remain metadata under existing metadata owners/limits. The old normal-evidence.pack reader must either accept an explicit versioned raw reference or reject it; it must never interpret an unsealed file as the legacy sealed console member.

A fixed preallocated raw payload is a simple option if its actual physical allocation is charged before actor launch. An append writer is also possible, but it must reserve the full bound and account unsynced/pending bytes. A post-close full-size copy requires enough budget for both copies at the same time. Retaining one original raw file avoids that duplicate lifetime.

## Qualification required before replacing the console hold

- Exact role table and source-held path; no user-provided arbitrary raw roots. Canonical ancestors, no symlinks or hardlinks; immutable sealed reference after close. An SDK raw file is counted only once physically and is never omitted from task storage.
- Whole-campaign pre-actor forecast, then actual allocation reconciliation after creation and every checkpoint. Include existing retained raw, all role ceilings, directories, index/receipt staging and crash leftovers; no assumed compression credit.
- Same actual Guardian writer and child binding: PID alone is insufficient. Include host boot/source/candidate/slot, writer PID/start and SDK PID/start, original nonce/lease grant and held fence. Reject new writer/new child or restarted process using an old open file.
- Full500KiB logical limit unchanged. Byte500KiB accepted; byte500KiB+1 makes capture incomplete and refuses normal acceptance. The verified prefix remains available. No frame, input or sensor journal behavior changes.
- Preserve OS read order and merged stderr semantics, exact SHA/size/offset and EOF/exit facts. Never claim a complete capture from exit0 alone, a source-only mock, a prefix hash or a terminal file without durable publication.
- fsync and exact readback before publishing a complete reference. Respect existing200ms writer deadline and100ms HostHealth/freshness250ms paths. Keep blocking storage out of the input/health cadence; fail honestly if storage misses its unchanged limit.
- On crash/cancel/partial write: preserve all bytes and reservations, mark incomplete/uncertain, stop only the owned SDK, retain original closure/error evidence. Restart may read/audit the original but cannot silently append, overwrite, release quota or restore authority. No modification of the45 prior uncertain leases.
- Inventory, HostHealth, cold snapshot, Guardian closure, SDK qualification, root receiver and raw export/review must all use the same versioned source-held reference. Account active raw without requiring a fabricated closed mission receipt.

## Counterexamples that must fail

1. Free child_output by subtracting516KiB while the old BoundedCapture and member funding remain active.
2. Exclude an entire guardian directory from metadata merely because one console is raw.
3. Put metadata receipts, private TAR, input journal or arbitrary files in the raw console lane.
4. Reserve only the current role and ignore five retained500KiB originals or a copy/pending file.
5. Use AP case receipts for a fresh-install SDK that starts before any case exists.
6. Complete normal closure while writer has unsynced bytes, missing EOF, observed/captured SHA mismatch, changed child identity or missed deadline.
7. After a crash, accept a same-named file from a new source/slot/boot/writer or credit an old uncertain lease.
8. Reuse the legacy member-pack receipt schema for direct raw bytes without an explicit verifiable discriminator.
9. Trust st_size alone instead of all relevant physical allocation and directory charges.
10. Mock byte streams pass while actual SDKConsoleOutput/Popen pre-reservation and failure closure still use the old516KiB lease.

Acceptance evidence must exercise the actual new source call chain with deterministic pipes/files and injected short writes, fsync failure, late IO, owner death, cancellation, duplicate close and restart. Such tests prove capture/accounting contracts, not Android/SITL or beta readiness.
