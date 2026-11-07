# Separate metadata census from journal commit

G108 measured 369.657 ms for an append with 353.885 ms waiting for its in-process RLock. The contemporaneous 1.344-second census is a hypothesis for the historical owner. An injected census delay can prove the mechanism in a controlled run.

Give the long, observational scan its own phase outside the writer lock. Accept only an observation that can be tied to a stable ledger and unchanged accounting scope. Treat contention and ambiguous observations explicitly, and fail closed on integrity or real quota failures. Preserve the deadline, payload-before-ledger ordering and durable receipts. Verify controlled stalls, concurrent mutations, failure paths and conservative admission.

Capture the actual cold state after G108 before selecting any new baseline. Retain all original history and qualify new slots in order. A pre-existing OPEN journal remains OPEN and still blocks archive under the existing policy.
