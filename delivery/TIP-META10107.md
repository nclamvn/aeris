# META10107: authorized metadata budget and gated execution

User authorization, 09/11/2026: raise only the isolated successor's metadata cap from 100 to 101 MiB. All owner caps, emergency closure/subcaps, artifact 40 MiB with 6 MiB version reserve, disk floor/reserves, power, HostHealth 100 ms, writer 200 ms, freshness 250 ms, speedup 1, catchup 500 ms, complete frames and fsync remain unchanged. Account the extra 1 MiB in the existing resource-policy totals rather than relaxing disk admission.

Outcome: exact-source mock and independent review, fresh admission, then existing install/SDK/native gates and short Android–SITL. Integrated ten-minute acceptance is eligible only after all preceding source-owned roles pass. Source namespace is `g3meta101`, slot namespace m32/r8, separate profile and release ledger. Retain DRAIN06, prior candidates, every failed slot, and ENDURE. No archive/reset/refund to force admission, no production signing or publication.

Reuse the existing cumulative 1 MiB diagnostic envelope, not a new diagnostic allowance. One actual attempt per new role. On physical failure, preserve primary failure, original traces, owned closure and actor/PID state; stop progression without retries or a replacement slot. Distinguish code/mock, host admission, cold install, SDK/native qualification and actual flight evidence. A PASS at an earlier boundary does not authorize skipping later gates.

Contractor specifies and observes; Builder derives the finite source and runner; independent QA seals the exact source. The prior source/mock completion remains unchanged. Completion must report actual gate reached, unexecuted stages and exact refusal/failure if any.
