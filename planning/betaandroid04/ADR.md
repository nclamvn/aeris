# Explicit latency-serving thread policy

The m2202 original trace identifies service beginning115.79ms after client connect, with a correct0.29ms peer lookup and no accepted response. Inventory audit intervals do not coincide. Neither OS scheduling nor GIL causality for the old event is proven.

A current native probe exposes a concrete configuration mismatch: the caller main thread requests USER_INTERACTIVE33 while newly created Python threads start DEFAULT21. The macOS SDK headers define those values and the thread-only setter/getter used here. Five probes independently observed21→33 and restoration to21. This is startup/configuration evidence, not retroactive proof of m2202 priority.

Decision: initialize the native API before endpoint publication and set only the health-serving thread to USER_INTERACTIVE33, relative priority0. Query the actual native thread class and refuse serving startup if the request fails or is not observed. Restore original class/relative priority when that same thread exits. No realtime policy, global process priority, process override or deadline changes. Other audit/metadata/disk threads retain their existing scheduling.

Cold trace format5 records requested/observed class, startup times and native thread ID; each retained server row must join that same thread ID. v2/v3/v4 original readers remain supported. The record is diagnostic startup evidence and is never used as authority to accept a late/stale response. Full100ms socket/exchange guard, kernel peer PID, inode/source/challenge binding and all100/200/250ms/resource guards remain in force.

Evidence distinguishes the40 deterministic/mock/native-component checks from Android cold qualification. One actual cold boot m2301 passed on the new candidate, including same-byte private replay and normal exit0. Its original serving record confirms class33 and matching retained row thread IDs. The maximum completed-exchange counter is17.58ms; its maximum raw sample was overwritten, so this is a counter claim, not complete raw replay. This is encouraging but cannot establish broad tail-latency reliability or two-boot qualification.

m2302 remains uncreated because actual battery26% with noAC fails entry30%. Do not reuse m2202, count a boot from another candidate, change power thresholds or create an acceptance receipt. Continue with fresh host admission when actual power is sufficient; two normal cold boots before G1, G1 before SITL. A guard failure preserves evidence and closes owned actors, with no automatic retry.
