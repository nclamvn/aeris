# Cold census chronology correction

This supersedes unaccepted HOLD05 source proof only. Independent QA demonstrated that genuine post-stop audit/census bytes could be labeled managedBefore with a backdated host timestamp. Original byte/hash joins alone did not establish chronology.

The existing normal-close consumer now requires strictly typed nonnegative original inventory start ≤ completion ≤ audit barrier ≤ managed host for each census. Existing producer order also binds sync finish ≤ pre-stop barrier and SDK exit observation ≤ final inventory start. There are no new runtime observations, queries, timers, policy thresholds, owners or lifecycle actions. The original SDK0, Guardian0, raw capture, audit and private-data prerequisites remain mandatory.

HOLD05 and its original helper/test/assets are preserved through exact preimages. The added adversarial test reproduces the genuine post-stop-as-before graft and bool/float timing mutations. The unchanged finite SDK slots remain m1401/m1402; no actor or candidate freeze has occurred for this source. Original battery admission currently refuses runtime, so this is code/mock only until Root repeats genuine gates.

    PYTHONDONTWRITEBYTECODE=1 python3 -B planning/betarc01/active/test-shutdown05.py -q
    PYTHONDONTWRITEBYTECODE=1 python3 -B planning/betarc01/active/prepare-source-gate.py --node /usr/local/bin/node

The affected suite now has41 methods, including the prior40 and the new grouped chronology/type test. Prior unrelated socket/Node regressions are retained as prior runs, not counted again. QA and fresh original admission remain required before Root alone may freeze or launch. No SDK repair, qualification, flight or Beta acceptance is claimed.
