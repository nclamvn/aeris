# Independent QA: G3 code/mock

Result: PASS for the reviewed code/mock scope. This is not Android, SITL, hardware or beta acceptance. No remaining P1 was found in the final reviewed source.

The review is bound to source-gate04.json and 22 reviewed source files. Their SHA-256 values match that gate. Exact report references and fingerprints are in final-review.json.

Eight independently authored groups pass: pre-fault CRC/context (9), AP context/freshness (3), retirement ACK/original joins (6), native original bytes (12), final native closure (6), pre-Activity boundary (6), four lifecycle ordering paths (4), and AP supervisor/clock-probe footer failures (10). The original validators execute; phase-order instrumentation delegates to them rather than substituting PASS results. The authored native 37, clock 7 and Root 6 tests were also rerun independently.

The actual hot capture path now holds bounded source, command, DTO, lock and committed-empty-recovery facts. Full FDM/model, clock, product WAL and native TAR/index replay runs after managed actor closure and SDK exit 0. A cold failure cannot publish a successful terminal or advance escrow. Expected interruption remains a failed mission with retained evidence, rather than mission acceptance.

OPEN data is never made nominally CLOSED by host labels. The live continuation supports only exact EMPTY recovery committed by the held native helper. USED or pending OPEN data remains UNKNOWN, retained, unarchivable and blocking before the next Activity. Pure cold fixtures separately exercise conservation of UNKNOWN bytes; they do not establish that a live USED restart proceeds.

The separate new-AP observation uses a distinct source-held owner and release step. Original CRC heartbeat/position, source AP launch, old/new context, observation time and original event are joined. No flight grant, native ingress, mission retention or physical preflight is inferred.

The Java helper received source review only. The helper binary and build receipt do not exist yet. No Android compilation, APK/JAR build, AVD, SITL, signing or external publication was performed by QA. Actual timing, filesystem durability, lock collision and real process cleanup remain live qualification gates.

All fixtures are explicitly synthetic original-format data, including strict clock/priming schema fields. They do not claim an actual live priming interval or measured timing performance. The separate all-21-step accounting suite exercises real MetadataBudget/Escrow code with a synthetic predecessor history and mock SDK/AVD inventory. It does not prove installed Android capacity or qualify a live campaign.

Earlier failing QA receipts and the fixture-error erratum remain preserved. QA scratch directories were removed; no project copy or new build output was created.
