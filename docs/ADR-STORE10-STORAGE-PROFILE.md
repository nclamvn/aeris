# ADR-STORE10: detailed simulation storage profiles and lossless member packs

Status: accepted for isolated implementation and conditional qualification,09/11/2026. No production/hardware acceptance.

PIPELINE09 correctly refused an unprofiled workflow, but multiplying campaign hardcaps by role count is not an executable storage plan. Meanwhile every successful role duplicated small files at4KiB allocation granularity and reserved a full audit lifetime instead of bounded outstanding observations. The intended product outcome is a complete simulation mission with reliable review/evidence, not more guard attempts.

Decision: retain every existing outer limit and use one source-bound simulation profile. Enforce allocated normal-role budgets and exact pending windows; pack same-owner logical records losslessly with explicit versioned references; keep logical and physical bytes distinct.64 normal acquisition permits are an explicit tighter resource workload constraint, never reduced observation cadence. Admission funds all remaining normal obligations plus actual concurrent/pending peaks and the original failure path.

Ledger128KiB denotes two64KiB versions during one active write. Sequential roles require N final versions and one pending overlap, proven from CLOSED/no-writer/global-commit originals. This changes reservation accounting of impossible concurrency, not old-byte credit or the ledger guard. Control/admin/history have their own finite source writer multiplicity and immutable append evidence.

Readers are part of this change: independent decoding and unchanged semantic/raw verification are mandatory. A missing original path cannot silently select a new format. Raw/encoded logical members bind selected profile/source and actual physical prefixes. Failure overflow stays a failed, funded and complete-or-explicitly-incomplete record, never a successful truncated mission.

Alternative rejected: merely raising quotas, using two observed runs as a compression guarantee, shrinking buffers without before-production funding, returning failed leases, dropping records or promising normal mission completion from capacity arithmetic. If required normal source-shaped workloads do not fit, stop or rebalance declared workload budgets within caps with tests; do not hide a shorter interval or weaker timing floor.

Consequences: added bounded codec/reader complexity must be justified by measured storage improvement and preserved semantic bytes. Full normal600s and unseen high-entropy failure cases are required before claiming a runnable beta. Prior sources/candidates and ENDURE remain immutable. See delivery/TIP-STORE10.md for quantitative bounds, work ownership and qualification sequence.
