# ADR: source-bound lossless representations for bounded publication

Date: 10/11/2026. Status: implemented with code/mock and source-only admission checks. Candidate and actor qualification remain separate gates.

## Problem

INVENTORY19 correctly refuses its unchanged source-only admission: metadata exceeds 101 MiB by 81,920 bytes and diagnostics exceed 1,152 KiB by 8,192 bytes. The current allocation is real retained input/evidence. There is no demonstrated duplicate current charge to remove. Lowering reserves, omitting historical originals or assuming compression would produce a false admission.

## Decision

Change the representation of new, finite, source-produced records. Preserve canonical logical content and its SHA, while enforcing an independently decodable typed wire format and a physically checked bound at the actual writer. Existing records and formats remain immutable and are never migrated in place.

For escrow checkpoints, the finite state includes all 21 roles, 14 regular-owner balances, closure partitions, active ownership and the complete closed-role history. A compact binary representation can retain these exact values in one 4 KiB allocation. Keep all 43 checkpoint positions, separate commit markers, hash-chain semantics, pending-publication refusal, logical snapshot/control caps and no-refund rules. The selected cold reader and central future catalogue must consume the same source-owned representation. The old JSON implementation remains historical evidence, not a format fallback for a damaged new checkpoint.

For diagnostics, retain both raw streams and their original 128 KiB aggregate capture guard. Two independently allocated streams can require 132 KiB under worst-case rounding. A proposed 128 KiB shared raw file is rejected: arbitrary interleaving would need additional durable attribution/index bytes. The chosen investigation instead compacts finite administrative control records and the independent terminal. No saving is credited until exact original-byte reconstruction and a source-derived maximum are proved. The terminal must remain publishable independently of a poisoned or partially written control pack.

## Safety and evidence

Record-format validity never grants authority. Candidate/source pins, process identity, single-writer rules, fsync ordering, poison/no-retry behavior, cold-cut consistency and numerical guards remain required. Corrupt, torn, foreign, trailing or unknown record shapes fail closed. New source must not silently translate such failures into default values or a legacy-format success.

Prove maximum schema allocation, actual physical writes and reconstruction through the genuine selected writer/reader paths. Recheck all current allocations and future obligations after source closure and before packaging. No metadata/diagnostic cross-credit and no assumed compression ratio are allowed. A source-only forecast remains distinct from candidate admission, fresh install, SDK qualification, Android/SITL and beta acceptance.

## Measured source-only result

The selected checkpoint representation saves 176,128 future bytes across 43 checkpoints. New source-input costs remain charged. At the checked filesystem cut, metadata current 42,909,696 plus future 62,783,488 and the remaining diagnostic-envelope reservation 143,360 equals 105,836,544 bytes, below the unchanged 105,906,176-byte cap by 69,632 bytes. Diagnostics current 1,036,288 plus the source-proved future 143,360 equals the unchanged 1,179,648-byte cap exactly. This is capacity at that source-only cut, with no candidate, profile or actors created, and must be measured again before dispatch.

The diagnostic codec also preserves unknown literal frame names, including Unicode and surrogate codepoints. It uses deterministic codepoint representation and a finite canonical-JSON size proof rather than requiring a closed universe of traceback filenames. The two source-bound encoded maxima are 3,896 bytes for control and 4,061 bytes for the independent terminal on this selected host/path configuration. Other configurations require their own source-bound admission.

## Stop condition

If either independent envelope remains over its existing cap, finish safe code/mock only and retain the blocker. Do not create a candidate, AVD or runtime attempt merely to repeat an already known refusal. Later funded roles require their own complete lifecycle admission; a fresh-install-only scope does not fund the whole campaign.
