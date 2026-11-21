# HostHealth 100 ms: release scan ownership, preserve all guards

The original m6201 client connected in about 20 microseconds and sent its nonce.
The final server trace began 124.32 ms after that connect completed, after the
client had already failed. This narrows the historical failure to endpoint
service latency; the original record did not measure garbage collection.

Readonly scans through the selected runtime reproduced full generation-2 GC
pauses of 221 ms. A separate OS requester reproduced four IPC timeouts; three
overlapped a 469.56 ms collection of 143,527 objects. This is new experimental
evidence, not retrospective proof of GC ownership in the historical failure.

The recursive local `descend` in `walk_allocations` refers to its own closure.
That closure also retains the visitor, which retains the completed inventory
cut. Ordinary return closes descriptors but leaves that ownership cycle to GC.
The repair clears `descend` in an outer `finally` after the existing cleanup.
It deterministically releases the visitor on every exit. The mock demonstrates
the old retention and the repaired release with cyclic GC temporarily disabled
only inside the test. Runtime GC remains enabled with unchanged thresholds.

The historical candidate validator is already loaded and frozen. The corrected
finite walker and the unchanged artifact-union membership checks therefore live
in the already selected Inventory module. No historical module is monkeypatched
or edited. The complete real-file inventory result before and after is equal.
Symlink, missing path, visitor exception, deadline and fd cleanup checks remain.

A prototype freezing the startup heap failed to remove later long collections.
It is rejected. `guardian_gc.py`, `test_ipc_gc.py` and `ipc-gc-*.json` are retained
experimental records and are not included in the candidate.

The first fixed two-process cohort still failed under high host load, with no
overlap between those failures and the largest server GC events. Do not call
that a successful run or claim an identified external culprit. A second,
instrumented cohort passed 384 requests and six full scans; maximum request
duration was 9.70 ms and maximum measured GC duration was 9.02 ms. The load
average was lower. These cohorts have uncontrolled host-load differences.

Candidate preparation independently verifies m6201's original ledger, failure
capture, escrow, registry and dead producers under six actual locks. All 35
failed leases remain held (4,941,826 bytes), with no refund or authority restore.
The exact previous six-role escrow is readable as history, never launchable as
the new runtime scope. Only the new six source-bound roles can acquire permits.

Two additional manifests received byte-preserving transparent compression,
under the existing transaction/staging rules. Logical bytes, SHA, mode and mtime
are unchanged; inodes and filesystem compression flags changed. This saved
106,496 physical bytes. No old candidate, log or lease was deleted. The new
sealed ZIP has 43,685 logical bytes and 32 deltas. Whole artifact accounting is
42,307,584 / 42,356,736 bytes, including the unchanged 5 MiB reserve.

HostHealth 100 ms, writer 200 ms, freshness 250 ms, inventory 2 s, disk and power
guards, frame retention and sensor durability rules remain unchanged. Stop on
the first failed qualification gate. No implicit retry, cap increase, signing,
extra role or full-beta acceptance is authorized by this source repair.
