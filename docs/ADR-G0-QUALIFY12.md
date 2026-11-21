# ADR: G0-QUALIFY12 write transaction and prospective lifecycle funding

Accepted for isolated implementation and conditional qualification,09/11/2026. No runtime qualification is implied.

STORE10 has an enforced lossless storage profile. STACK11 added bounded observations; three instrumented mock workloads completed but did not explain two earlier join30 failures. Requiring recovery of a historical stack that was never retained makes current qualification unfinishable. Preserve that history as UNKNOWN, and qualify an identified current source under predeclared correctness, resource and fault gates.

The source currently saves ledger precharge, committed member locator and acquisition-window replenishment separately. Combine only the last two after the exact payload is fsynced, preserving every authority, phase and failure invariant. A missing/uncertain durable commit grants no credit. Independent original-byte replay and fault injection decide correctness; measured reduced work decides value.

All numeric safety/resource limits remain. Future funding must reflect actual producer concurrency, not add mutually exclusive history-failure and post-history runtime-failure maxima. Such a saving is valid only after source-bound lifecycle and allocated-byte proofs; no historical failed ownership is discounted. Unknown or ambiguous phases refuse. See TIP-G0-QUALIFY12 for quantitative model, finite run budget and actual dispatch gates.

Alternatives rejected: increasing deadlines/caps for a green result, indefinite mock retries, signing a candidate to rediscover a preactor arithmetic refusal, or claiming an audit timing proves the product writer's200ms path. Existing source/candidates and ENDURE remain unchanged.
