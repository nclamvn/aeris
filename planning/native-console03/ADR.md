# ADR: one canonical live SDK console in an already-funded campaign raw lane

Status: APPROVED_FOR_IMPLEMENTATION_NOT_ACTOR. Root reviewed the written design; independent budget and QA confirmed the finite campaign raw source. Source/mock and packaging/admission gates still apply.

## Causal problem

The successor has exactly 2,080,768 child_output bytes available. AP plus backend require exactly that amount: 2 × (two 500 KiB pipes + 16 KiB lease slack). The live SDK merged console currently reserves another 528,384 bytes. This is a real concurrent writer, not a reporting error. All previous 45 uncertain leases remain held.

The current SDK writer starts before any AP/session case receipt. Its raw original cannot be registered by inventing a future case, claiming an AP ran, or using the post-close raw-retention receipt. The normal evidence pack currently stores the full console; a new design must remove that duplicated live storage and retain the original bytes once.

## Rejected smaller alternatives

1. Credit the existing post-close copy: rejected. raw_retention requires positively drained AP/backend and normal Guardian exit, and grants zero early credit.
2. Move the six worst-case consoles into Guardian: rejected. Six × 528,384 = 3,170,304 exceeds the 1,437,440 currently available even before the remaining Guardian obligation of 536,576 bytes.
3. Charge console bytes to child_output only after EOF: rejected. Any positive cumulative debit leaves less than the AP/backend simultaneous requirement. EOF also cannot erase a failed lease.
4. Count expected compression or borrow from the polygon APRaw lane: rejected. The AP event bound is (180 × 1200 × 10 + 10) × 64 = 138,240,640 bytes; its existing APRaw lane is already the full worst-case payload bound. Keep it intact.

## Proposed fixed campaign allocation

The accepted six-role stage disk formula reserves a short raw lane for every declared role, plus two repair lanes. Exactly one of these six roles may start AP/backend (polygon); the other five do not start AP. Verify these facts against the actual role plan and driver paths before adoption.

Use a finite, explicit suballocation from the existing six normal APRaw lanes, not a new cap or a reduction to the AP case guard:

| Purpose | Existing bytes / required bytes |
| --- | ---: |
| Six normal short APRaw lanes, already in stage disk requirement | 829,443,840 |
| Two polygon AP cases allowed by the existing case counter, full bounds unchanged | 276,481,280 |
| Six SDK console reservations, 528,384 each | 3,170,304 |
| Combined maximum claim | 279,651,584 |
| Unclaimed normal raw capacity | 549,792,256 |

The owner driver remains polygon, and the proof conservatively funds both cases permitted by its existing case counter rather than narrowing it to one. Both repair lanes remain untouched. All previous physical raw files remain charged in actual disk usage and inventory; this finite future allocation does not refund history or supply execution rights. The whole campaign disk requirement is unchanged. If independent review finds the six normal raw lanes are not actually prefunded, this proposal fails rather than borrowing from another metadata owner.

## Live ownership and on-disk protocol

Before Popen, under the existing metadata lock and 200 ms publication deadline:

1. Verify actual MetadataBudget, selected candidate/source/profile, current finite role/slot, Root/Guardian parent lineage and source-held raw allocation plan.
2. Create one exact source-declared raw binding for the slot, not an AP case. Canonical raw path: slot/guardian-sdk-raw/console.raw. No user-selected path, symlink, hardlink, append-to-prior-file or traversal is accepted.
3. Reserve the complete 528,384-byte raw claim in the source-held slot allocation. Create the empty exclusive raw original and fsync it and its parent. The small binding/transition records remain in the existing metadata owner. The producer PID is unknown until spawn and must be durably joined to the original reservation immediately after Popen; unknown spawn outcome remains held. The exact Popen object, args, SDK PID and Guardian parent PID bind the capture; actual OS process-start observations and host-boot qualification remain in the existing Guardian launch/SDK-stop/supervisor contracts and are explicitly joined by the normal cold reader. A standalone raw-pipe component does not attest a real SDK boot or process-start query.
4. Spawn the exact existing SDK argv once, merged stdout/stderr unchanged, and bind its PID/process start to the reservation. The capture pump owns that one inherited stdout pipe.

The capture pump enforces exactly 500 KiB logical bytes, bounded in-memory chunk size, partial-write handling and fsync under the same 200 ms IO deadline. It writes only the raw original and updates its in-memory SHA/bytes after durable completion. It never performs unbounded hashing or inventory on the input-critical path. No second full console copy is written to normal-evidence.pack; the pack contains only a bounded source-bound reference. The raw original remains authoritative, with exact SHA/byte length, inode/path identity and producer binding.

Inventory registers only the exact validated raw console file from the current ledger binding. Adjacent files, metadata, pending bindings, receipts and ledger versions remain metadata and count there. No broad exclusion of guardian/ or the slot is permitted. The aggregate raw check counts all previous role console originals and any pending reservation before every writer/launch boundary. Raw plus metadata bytes remain included in actual host disk/task accounting.

## Normal and failure lifecycle

Normal close requires pipe EOF, joined pump, exact SDK exit 0, exact durable raw readback SHA/length, no pending write, producer identity, unchanged binding, source/candidate/role match, and bounded metadata reference publication. Only then can a role terminal claim complete capture. A completed raw reservation remains spent storage; it is not added back to child_output or any failed lease.

Failure close keeps the reservation and original bounded prefix. It publishes failure-only metadata with observed bytes/hash, durable bytes/hash, pending/uncertain IO and actual EOF/exit. Capture completeness is false on overflow, partial/unknown fsync, deadline, missing pipe, PID mismatch or absent final seal. Original authority and leases are never restored. Emergency closure must work from already-prefunded metadata and raw capacity without requesting a fresh normal lease.

Cold restart is read-only: verify ledger binding, original file identity/SHA, source/candidate/PID lineage, closure and reservation. An OPEN binding does not authorize append or a replacement producer. Repeated close/read is idempotent only for the same original receipt and bytes. No auto-resume, archive, reset, producer replacement or refund is introduced.

## Consumer and source changes, deliberately finite

Expected selected-source changes: one new sdk_raw_console module; SDKConsoleOutput/prespawn reservation and finalizer in emulator.py; raw-console binding/reservation methods or narrow hooks in metadata_budget.py; exact raw domain registration in inventory.py; source allocation and simultaneous/lifetime proof in storage_profile.py/startup_budget.py; SDK shutdown verifier and failure-reader reference handling; existing post-close raw_retention skips a second copy only when it verifies the canonical live raw receipt. All writers and their metadata references must enter the existing writer-contract pins. If a consumer cannot read the new raw reference, it must fail loudly before the next actor.

Do not change general OwnedOutput, AP/backend pipes, frame physics, observer/input scheduling, unrelated journal formats or metadata pool caps. The old LOGICAL_MEMBER_PACK_V2 reader remains for historical evidence; the new format is finite and selected-source-bound.

## Required falsification tests

Use real selected functions and MetadataBudget with explicitly mock budgets, plus real pipe processes where relevant. Test zero bytes; exactly 500 KiB; 500 KiB + 1 overflow; incompressible bytes; partial writes; short/zero write; fsync failure; 200 ms timeout; kill producer before/after binding; missing/truncated EOF; duplicate reservation; wrong slot/source/candidate/PID/path; symlink/hardlink; adjacent metadata falsely labelled raw; process restart with OPEN binding; repeated close; raw quota exhausted by an earlier role; pending raw write; normal and failure metadata quota exhaustion; no copy and no refund. Cold readers must independently verify SHA of every preserved original.

A whole-six-role proof must compute original/pending/receipt/metadata/artifact allocations before a candidate or actor. Changing only CONSOLE_WINDOW or startup_budget is expressly insufficient.

## Concrete proof and metadata costs

The authoritative disk source is the selected ZIP's policy.py `disk_requirements`: LANES includes APRaw; `stageRequiredBytes = fixed + (len(FIRST) + 2) * lane_short`. FIRST has exactly six roles. Independent inspection confirmed this equation. The selected `integrated_release.roles` / `release_plan_h13` map five non-AP drivers and exactly one owner driver (polygon). Any role-plan or driver change invalidates the raw allocation proof before a writer or actor.

Use one bounded `sdkRawConsole` binding in the existing per-slot metadata ledger, not an extra independent registry actor. The entire campaign allocation is a deterministic source-held table over six exact slots; each row can be claimed once by that slot's actual ledger/producer. The current six-lock source owner and existing sequential registry prevent two live owners. Validate all existing rows and pending reservations when computing the total. No extra lock namespace or restored producer rights is created.

The binding is at most 2 KiB canonical logical bytes; one sealed/failure reference is at most 2 KiB, encoded inside the existing console member and closure records. Proposed metadata reservation: 8 KiB Guardian normal space for binding/reference physical overhead, and the existing prefunded Guardian/lifecycle failure closure space for failure-only transitions. The per-slot ledger remains at its current 128 KiB guard and existing bounded pending-version allocation; this proposal adds no ledger cap and cannot assume an unmeasured ledger-size margin. Pre-implementation mock must prove actual original + pending ledger versions and all member references fit their current envelopes for all six roles, including a 45-lease inherited state. If 8 KiB cannot be funded by the current normal Guardian envelope, the design fails before sealing.

The raw claim 528,384 = 500 KiB logical payload + 16 KiB physical/directory/pending slack. Charge the raw directory, original allocation, any staged raw file and pending claim together; the sum must never exceed the claim. The simplest implementation has one exclusive original with no full staging copy. Capture metadata and the raw file's raw bytes are separate types; no metadata directory or payload gets relabelled raw.

Open the canonical original with O_NOFOLLOW|O_EXCL and retain its descriptor for the pump. Bind path/device/inode/mode/nlink and source-held parent directories to the raw reservation; validate them before write, seal and cold read. The pump may not start before the PID binding commits. Hold the inherited stdout pipe while Popen/PID binding is resolved; if binding fails, stop/dispose the producer through the existing failure path and preserve the unknown outcome, with no rights retry. A partial write or unknown fsync leaves the exact observed/original bytes and pending range disclosed, not marked committed. A normal seal requires independent descriptor/path readback and EOF; OPEN after restart cannot be silently sealed as normal.

## Complete downstream compatibility boundary

The implementation must either update these exact consumers to the selected raw reference or provide one narrowly validated indirection that preserves their original proof obligations:

- `sdk_shutdown05.normal_close`: verify raw bytes, SDK process lineage and normal exit 0.
- `reconcile_h13`: replace direct `logical_original(guardian/console.txt)` assumptions with exact source-bound original-console resolution; keep historical pack support.
- `member_stage`: admission/closure sequencing currently expects sealed console.txt and health-audit members. The new console.txt member must be a small sealed reference with separate byte-domain labelling, never confuse reference JSON bytes with the original console's logical bytes.
- `MetadataBudget` / `BoundedCapture.finish`: no implicit full console pack write/seal remains in the new path. The reference seal is distinct from the raw original seal.
- `OwnedOutput._normal_prefix`, failure_reserved_request and close_failed: the SDK path must not accidentally fall back to the old full pack or child_output funding; other OwnedOutput producers remain unchanged.
- `raw_retention.original_console` / retain: resolve the canonical live raw original and verify its receipt; skip a second full copy. The legacy branch retains its original post-close semantics and grants no new refund.

This list is part of the change's source closure and mock matrix, not a deferred live-test discovery list.
