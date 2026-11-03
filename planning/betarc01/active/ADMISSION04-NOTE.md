# Exact startup admission capture

Source/mock preparation only. This is an observability repair, not a Guardian100ms performance fix, SDK qualification or Beta acceptance. HOLD03, both old frozen candidates, m1101/m1201 failures and all original guards remain unchanged.

The Guardian retains the exact `actualFreeBytes`, `requiredFreeBytes`, `admitted` and selected duration from its original single startup `case_budget(shutil.disk_usage(repo).free, seconds)` evaluation. Diagnostic clocks bracket the read and calculation; they are not an invented exact syscall timestamp. No free-space reread or new threshold determines the capture. Source context names the verified candidate and selected Guardian/policy modules; the existing phase report supplies the Guardian source hash.

The same thin, bounded record appears as `startupCaseBudget` in existing failure.json, closure.json and phase-timing.json. STARTUP_REFUSED identifies the original refusal. STARTUP_ADMITTED accompanying a later unrelated failure describes the earlier startup evaluation, not current free space or its cause. NOT_REACHED/NOT_CAPTURED and null values honestly describe missing observation. Diagnostic clocks cannot change admission. Original operational primary errors survive optional diagnostic serialization/storage failure; closure storage failure with no earlier primary remains fatal. No missing proof earns normal acceptance.

Only SDK role identities changed. The18-role plan now uses m1301 / beta-rc01-sdk-admission04-first and m1302 / beta-rc01-sdk-admission04-second, each180s and zero native generations. m1201 is the25th closed historical storage root, bound to its exact20-file baseline. It is failed, has no new boot/private-TAR qualification, and is not executable. The first SDK prerequisite still replays genuine m1001 as measurement only; the second still needs genuine normal same-new-candidate first acceptance and a distinct actual boot.

After HOLD04 and independent QA, Root alone may freeze one new candidate and prepare exact existing authorization, intent and prerequisite capsules. The one CLI is unchanged:

    python3 -B planning/betarc01/active/root.py --candidate C --candidate-sha D --role sdk-first --execute-authorization AUTH --execute-authorization-sha AUTH_SHA --spec evidence/nativejournal17/emulator-spec.json --intent INTENT --intent-sha INTENT_SHA --install-stage-proof PRIOR --install-stage-proof-sha PRIOR_SHA

For the read-only exact driver preview, use `--inspect` and omit execution authorization. Intent slot/run must match the new identities. Never reuse m1201 or retry automatically. Each actual case needs fresh original disk/power/admission gates. Preserve original battery entry30% / stop20% policy; no new AC-only rule. SDK success never skips independent cold/native/G1 gates before Android–SITL short. No10-minute run is authorized by this note.

Bounded reproducible mocks:

    PYTHONDONTWRITEBYTECODE=1 python3 -B planning/betarc01/active/test-admission04.py -q
    PYTHONDONTWRITEBYTECODE=1 python3 -B planning/betarc01/active/test-health-inherited.py -q
    PYTHONDONTWRITEBYTECODE=1 python3 -B planning/betarc01/active/test-release-plan-h13.py -q
    PYTHONDONTWRITEBYTECODE=1 python3 -B planning/betarc01/active/prepare-source-gate.py --node /usr/local/bin/node

The new admission suite invokes actual `emulator.run` until its pre-actor boundary with Popen/ADB forbidden. It covers below/equal/above threshold, a free provider that changes after the read, missing observations and original-primary preservation. The exact compiled closure block separately proves success-case storage errors remain fatal without inventing a normal emulator flight. It also reruns21 unchanged C-observer cases; the historical epoch03 role-name assertion is replaced by current finite25-root checks. All mocks retain their original meaning and cannot certify SDK/Beta. No new dependencies, APK build/signature or actor/helper was added. Stop source writes/tests during actual actors.
