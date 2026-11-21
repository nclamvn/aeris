# AUTO Survey repair02

Outcome: complete one polygon and one corridor through the visible cockpit with exact upload/readback, observed AUTO/NAV and ground/disarm, virtual camera/gimbal, rotor audio and retained review.

Root hypotheses: synchronous Docker/ps/hash attestation blocks MAVLink reception; UI preflight and control admission expose different heartbeat ages; repeated pmset process startup adds deadline failure without structured diagnostics. Prior Node/backend clock brackets were narrow, so widening clock/freshness guards is not justified.

Changes only in pilot/autosurvey01: asynchronous attestation with the original identity/hash invariants and one-use proof, control-age preflight aligned to the existing 1500 ms check, persistent native IOKit request/response power reader under the unchanged 1000 ms deadline, complete power failure evidence, readable review without pixel payload dumps. No caching stale power, automatic command retry or restored authority. Frozen source, simulator, candidate and ENDURE remain unchanged.

Mock first: delayed/foreign/native power responses, process death and deadline, async attestation drift and late proof, pre-command state changes, guard boundary regressions. Then admission and one bounded flight of each kind. Preserve each attempt. Stop after a failure until new evidence supports a scoped repair; do not loop under the same conditions.

Retain original runtime 120 model / 150 host seconds, 1200 Hz, speedup 1, cap 500 ms, fsync before sensor, physics freshness 500 ms, control heartbeat 1500 ms, original 200 ms input challenge, all disk/power/storage quotas. No acceptance credit from ACK, raw integrity alone, UI audio-enabled alone, or generated images as real media.

Scoped follow-up from raw evidence: first repaired flight reached all4 NAV at1.0004× with122 valid power replies, but operator delay LOITER→AUTO consumed12s and the original120s session ended before landing. Add one explicit, saved-SHA-bound approval for upload/readback→prepare→AUTO. No retry; each phase retains all original checks. Require enough remaining model time before takeoff. Keep the original failed attempt and mark the separate disarmed time-budget rejection as an abort, not a landing. Corridor is qualified first to keep retained-quota admission available for the second full scenario; no old data is removed.

Roles: single agent switches specification/build/verification phases. Deterministic decoder/WAL oracle is separate evidence, not an independent human/agent QA review. No LLM benchmark applies to this deterministic simulator repair.
