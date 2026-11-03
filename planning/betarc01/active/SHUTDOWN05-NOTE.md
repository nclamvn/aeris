# Owned SDK shutdown and normal-close propagation

Code/mock preparation only. The observed emulator37.2.12 SIGABRT/gRPC callback stack establishes a shutdown-phase failure, not the exact signal/callback defect. The console route is a measured-next hypothesis; no actual SDK repair or Beta success is claimed by this source change.

Normal shutdown preserves guest sync → endpoint drain → inventory quiesce → one owned console request → SDK wait with health.closing_check → complete output EOF → final census → audit drain. An earlier close-stage failure prevents the console mutation. Pinned adb, current owned Popen PID/argv/start, exact loopback5582 listener and serial are checked before the request; an available original SDK boot sample must match. TCP ownership is a bounded original lsof observation, not Unix peer credentials. Existing source/health/quota guards remain.

There is one fixed `adb -s emulator-5582 emu kill` request. Its command capture is at most2s and shares the original single25s graceful deadline with ownership queries and waiting. The finite complete CRLF/LF response may omit trailing OK, as the official AOSP adb test demonstrates. ACK proves initiation only. A timeout, partial/KO/foreign response, health/ownership error or SDK nonzero is FAILED. TERM/KILL can only dispose an already-failed attempt; even a later exit0 cannot make it normal. No retries, SDK upgrade, graphics/AVD change, token read or new daemon was added.

The bounded original queries/response and actual SDK exit are recorded in existing guardian/closure.json as SDKStop. The owner waits for actual guardian exit and complete EOF, preserves all diagnostics, then requires guardian0, SDK0, genuine sync/capture and source-joined managed census/audit prefixes. It cannot emit the SDK positive-awaiting terminal on a failed close. Physical closed state is cached separately: a later failure path does not signal or wait on an already-closed owner again. Cold SDK acceptance replays the same new receipt only for the new source; historical m1001 retains its exact old measurement-only validator.

The finite18-role plan now uses m1401 / beta-rc01-sdk-shutdown05-first and m1402 / beta-rc01-sdk-shutdown05-second, each180s and zero new journal generations. Failed m1301 is the26th closed historical root, bound to its exact46-file baseline; it is not a qualified prior. m1001 remains the first measurement-only prerequisite. Root alone may freeze after independent QA and fresh original admission. The existing one CLI remains:

    python3 -B planning/betarc01/active/root.py --candidate C --candidate-sha D --role sdk-first --execute-authorization AUTH --execute-authorization-sha AUTH_SHA --spec evidence/nativejournal17/emulator-spec.json --intent INTENT --intent-sha INTENT_SHA --install-stage-proof PRIOR --install-stage-proof-sha PRIOR_SHA

Use `--inspect` without execution authorization for the exact read-only driver preview. No SDK second before genuine first cold acceptance; no G1/SITL short before the full current-candidate pair/native prerequisites. No10-minute run is authorized. If entry power/disk guards fail, keep this source and fresh slots unused.

Bounded reproducible mocks:

    PYTHONDONTWRITEBYTECODE=1 python3 -B planning/betarc01/active/test-shutdown05.py -q
    PYTHONDONTWRITEBYTECODE=1 python3 -B planning/betarc01/active/test-health-inherited.py -q
    PYTHONDONTWRITEBYTECODE=1 python3 -B planning/betarc01/active/test-release-plan-h13.py -q
    /usr/local/bin/node planning/betarc01/active/test-full-unused-h13.mjs
    PYTHONDONTWRITEBYTECODE=1 python3 -B planning/betarc01/active/prepare-source-gate.py --node /usr/local/bin/node

The40-method shutdown suite contains21 unchanged C-observer cases,7 admission cases and12 shutdown/current-role cases. Shutdown tests execute the exact selected Guardian finally block and actual owner normal-close method over bounded external-process models, including SDK−6 after ACK, early-stage failure, preserved physical truth and unreachable SDK terminal statements. Cold models reuse genuine immutable audit bytes but simulated process exits; they are not SDK/native/flight acceptance.17 original socket and12 role/prior methods plus19 Node model scenarios are separate regressions. All scratch stays inside the checkout and is removed. No actors, APK build/signature, source freeze or dependency install by Builder. Stop source writes/tests before actual actors.
