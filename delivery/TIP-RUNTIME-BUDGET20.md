# RUNTIME-BUDGET20: lossless publication layout within existing caps

Authorized 10/11/2026. Implement the user's within-cap repair, preserving all previous source/candidates, failed slots, historical receipts and ENDURE. No deletion, exclusion of retained bytes, old-owner refund, cap increase, guard relaxation or compression-ratio assumption.

## Outcome and ownership

Use `runtime-inventory19` as an immutable source baseline. Runtime Builder owns one finite compatible successor under `planning/betasimrc02/runtime-budget20`, its metadata codec, escrow writer/readers, cold catalogue, generated source closure and unused cohort identity. Entry Builder owns the successor administrative/diagnostic/terminal writer and readers. Independent QA reviews actual executing paths and hostile boundaries. Contractor owns specification, reconciliation, admission and final verification.

First prove each new wire layout and worst-case allocation with code/mock before assembling or packaging it. An unproved saving remains zero. Metadata and diagnostics must each fit independently; there is no cross-domain credit. Preserve full 21-role/43-checkpoint/14-owner catalogue, all logical content, original raw streams and source/authority identity.

## Selected design and rejection criteria

Metadata: encode only the finite, source-produced escrow-state schema in a deterministic typed representation. Decode must reconstruct the exact canonical JSON bytes and digest, validate schema, bounds, chain and committed marker, and reject foreign or uncertain state. Retain every checkpoint and marker. Keep existing logical 8 KiB profile, outer snapshot/control limits and owner caps. A new physical 4 KiB representation may be credited only after the real writer enforces it and the real read/cold/restart path verifies it. No probabilistic compression ratio or edits to old JSON originals.

Diagnostics: keep two independent raw files and their aggregate 128 KiB logical capture bound, including worst-case filesystem rounding (132 KiB). Do not assume raw interleaving can fit an unindexed 128 KiB container. A saving requires a deterministic, lossless, source-enforced compact control representation and independent sibling terminal, each at most 4 KiB physical, while retaining original result/final logical hard limits. Prove exact reconstruction, all error branches, original capture references, poison and pre-genesis closure. A terminal that depends on a poisoned control append is unacceptable. Unknown/unproved shapes fail closed without discarding observed bytes or claiming complete capture.

If that diagnostic design cannot be proved, finish the safe code/mock and report the remaining blocker. Do not lower a constant to fit admission. Do not replace independent final closure with a second append to the failed stream.

Keep the existing successful fresh-role return/normal case closure behavior. No Contractor-created success-terminal schema or additional report is authorized by this layout repair. The independent terminal reserve remains held and unused on that path; an existing failure producer is its only writer. A completed fresh-only tranche does not authorize the next role.

## Acceptance and gates

Exercise actual selected codec -> writer -> fsync -> cold read/chain/marker -> decode paths in owned temporary fixtures, cleaned after tests. Cover maximum schema sizes, all 43 checkpoints, arbitrary split raw streams, incompressible/Unicode inputs, corruption/torn/trailing/foreign bytes, wrong context, interrupted publication, fsync failure and no retry/refund. Preserve numerical caps and existing time/authority/power/disk checks. Cross-check central arithmetic against the selected source writer bounds at identical cold filesystem cuts. Independent review must challenge maximum and failure profiles, not just test nominal outputs.

Rehearse real source readers and the canonical public preview before candidate creation. Seal source only after proof and focused regressions. Re-measure real admission including retained old manifests/profile inputs, metadata reserves, artifacts plus 6 MiB reserve, new-source closures, independent final and diagnostic allocations. All prior guard values remain unchanged: HostHealth 100 ms, writer 200 ms, freshness 250 ms, full frames/fsync before sensors, speedup 1/catchup 500 ms, artifact 40 MiB, metadata 101 MiB, diagnostics 1152 KiB, disk and power thresholds.

Only if every real gate passes may Contractor package one new isolated candidate and dispatch the next funded qualification role using its genuine source/authority path. A fresh-install-only funded role is not permission to bypass SDK/native or mission funding. Android/SITL stages require their complete budgets, selected APK/AVD and preceding qualification; no old retries. Record NOT RUN where unavailable. No build/signing, production release, Git push or publication is required by this repair.

Completion must separate code/mock proof, source-only admission, packaged-candidate admission and actual Android/SITL qualification. Do not claim beta readiness from a source preview. Keep reports within the existing declared writer domains; in-chat completion is sufficient if no attempt starts.
