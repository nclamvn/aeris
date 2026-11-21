# Isolated async attestation, native power and terminal lifecycle

Decision: keep the original simulator, physics, frame persistence, clocks and guards immutable. Repair the AUTO adapter's hot path and lifecycle.

1. Run Docker/ps/AP SHA attestation asynchronously. Keep original PID/container/port/image/source checks and time limits. Recheck control after awaiting; consume a fresh one-use proof where the unchanged parent expects synchronous attestation. Never reuse it for later commands.
2. Replace per-second pmset process creation with one owned IOKit stdio process. Each read has a random nonce, owned PID, sequence, monotonic timestamp and measured round-trip under the unchanged1000ms deadline. Unknown/dead/late/foreign responses fail closed, retain diagnostics and stop the session. Do not cache or retry a failed read.
3. Make preflight expose the existing1500ms control heartbeat constraint, rather than displaying only the looser3000ms telemetry constraint.
4. Explicit saved-plan approval may sequence upload/readback→prepare→AUTO. Recheck each phase, latch the attempt, retain all source/readback evidence and refuse insufficient remaining model time. This removes operator round-trip delay; it does not change mission geometry or autopilot behavior.
5. An approved AUTO mission may complete its journal without a manual click after all required NAV and fresh physical ground/disarm. This is a read-only observation plus managed writer/controller closure, not an automatic flight command. Stale, partial or airborne observations cannot trigger completion. Existing quota/freshness/runtime limits still apply.
6. A ground abort before AUTO is recorded as aborted, never as observed landing. Review presentation omits base64 pixel dumps; original captures stay intact. Web Audio graph RMS is separate from microphone/speaker or measured Hera acoustic evidence.

Evidence: repair02 mock suite, native-power02, original failed runs and readback/WAL. First repaired polygon reached all4NAV at1.0004× with122 valid power responses and no power rejection, but missed120s terminal deadline. Combined corridor reached2NAV and ground/disarm; manual closure missed the final2s. Both remain failed qualification attempts, motivating item5. No history rewrite or retroactive PASS is permitted.

Rejected: widening freshness/deadlines, silently changing speedup, dropping frames, retries of ambiguous flight commands, automatic removal of retained evidence, or treating ACK/raw integrity as completed mission acceptance.

User approval 2026-11-06: raise only this adapter's retained raw quota4→5GiB. Keep1GiB reservation,24GiB entry,20GiB floor and all other guards. Original `pilot/simtrain53/storage.mjs` remains unchanged. Boundary mock must exercise both disk and retained quota independently.
