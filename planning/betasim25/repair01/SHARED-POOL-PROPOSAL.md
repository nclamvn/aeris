# Shared-pool repair handoff: proposal DATA only

Not implemented, approved, or applied. This document grants no actor authority.
The two-file startup/closure patch does not solve this lifecycle decision.

## Original state remains immutable

Candidate: 19493346618306db86024d017840d586c92f48fa50a251181bcbf1b4f687a8f3.
The original global escrow remains active at m4701, completed=0. Its local ledger
is FAILURE_DRAIN and closed=false. Root PID57661 and Guardian PID57917 were absent
at the read-only observation. Original process close receipt explicitly says
leaseReleased=false and noAuthorityDischarge=true. No normal close is inferred.

The pending external_task lease c58b80177da3481e holds36,864B. It must remain
quarantined, never be returned to available funds, or reused as a new actor grant.
All source, ledgers, checkpoints, originals and counters remain at their paths.

## Why a second full owner is refused

Actual local vectors: remaining58,339,328B; held normal/cleanup/inFlight1,126,400B;
emergency995,328B. Together they retain60,461,056B of old funding.
An independent new owner plus emergency requires60,555,264B. Their combined
reservation121,016,320B exceeds the101MiB cap105,906,176B before actual files.
An even weaker lower bound, old remaining58,339,328 + new full observer envelope
60,686,336 =119,025,664B, already refuses. No path rename fixes this arithmetic.

Actual startup_budget.assess with only the old remaining vector also refuses:
Guardian needs3,133,440B, remaining2,932,736B (deficit200,704B). Existing held normal
and cleanup funds204,800B cannot simply be refunded. Campaign remaining1,036,288B
covers its978,944B declared producer bound. These are source calculations, not
repair admission or proof that the existing held funds can be transferred.

## Possible state machine requiring a separate decision

FAILED_FROZEN -> HANDOFF_PROPOSED_DATA -> VERIFIED_WRITER_FENCE ->
APPROVED_SHARED_POOL_EPOCH -> NEW_SOURCE_QUALIFICATION -> FIRST_NEW_ATTEMPT.
Any uncertainty ends at STOP. A proposed record alone remains DATA and never
grants permission. No old state is rewritten; any future transition is appended
under a separately reviewed finite metadata/control budget.

Required record inputs: hashes of the old local ledger, both original global
escrow checkpoints/commit markers, original process starts and close receipt,
old capsule/control/raw/terminal refs, original-source identity, repair-source
identity, and a bounded explicit decision. Bind the exact new PID/start epoch,
new candidate and unused slots. Record one initial attempt and at most two
explicit repair epochs; no automatic retry, restart, or restored flight rights.

Proof obligations before implementation or actors:

1. Fence all old writers using original PID/start/lease/source bindings and
   actual lock ownership. PID absence alone is insufficient permanent fencing.
   Preserve the old failure flag, active escrow and pending lease as history.
2. Define one shared funding vector, not two owner initializations. Prove for
   every owner that new usable funds plus immutable quarantined funds and spent
   funds equal the old funded total, with no counter or emergency refund.
3. Decide whether any unspent normal holds can retain their original purpose in
   a new epoch. Prove their source producer is closed and unspent, without making
   the pending36,864B available. If not provable, residual startup remains refused.
4. Account actual old/new bytes, all ledgers, markers, pending copies, reserved
   failure publication and terminal under101MiB; diagnostic union under1608KiB;
   artifact under40MiB with6MiB held. No uncharged replacement pool or discarded
   old obligations. Recompute the complete21-role lifetime from one cold cut.
5. Prove crash atomicity before/after every append/fsync/decision boundary,
   duplicate decision rejection, wrong source/PID/receiver rejection, and that
   uncertain handoff cannot leave two writers. Keep old and new evidence intact.
6. Only then consider new qualification, real cold boots, short Android-SITL,
   and finally600 continuous seconds. The current patch does none of these.

Unknowns: exact eligible held-fund partition, actual lock-fence implementation,
metadata/control publication allowance, artifact forecast for a future candidate,
and complete21-role capacity after all old obligations are preserved. No READY
or viability claim is made for this proposal.

Static review note: the original active emulator helper has an unbound body.
The two-file repair removes it. Root also found legacy product_native.export_closed
referencing encoded without an import; current product_native09 imports encoded.
That inactive legacy issue is deferred. The symbol-table check is limited static
QA, not a complete linter or runtime qualification.
