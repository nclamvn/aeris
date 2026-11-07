# Server accept latency: bounded diagnosis and repair

07/11/2026. Reuse one runtime staging tree, exact existing APK/profile. Do not edit any old candidate, frozen source/app, ENDURE or handoff. Keep artifact23MiB/metadata100MiB, disk10GiB, HostHealth100ms, writer200ms, freshness250ms, all frames/fsync and remaining guards.

Evidence: source-bound m2202 client connected/sent and verified peer in0.29ms, but server began service115.79ms after connect; no response was accepted. Native thread QoS probe on this host observes mainUSER_INTERACTIVE33 and newly created Python threadsDEFAULT21. This does not prove historical QoS or OS/GIL causality, but exposes a concrete priority mismatch in the current serving configuration.

Use deterministic mock/fault tests for startup QoS failure, identity, expiry and lifecycle; actual Unix sockets for acceptance. Compare identical thread readiness/scheduling probes before/after explicit thread-only QoS. Preserve actual kernel PID/challenge/source, whole-exchange100ms, timeout and raw buffers. No global process priority, realtime priority, cached peer, retry or duration subtraction. Record requested/observed QoS plus native thread ID at server start and retire it on thread exit; this is startup evidence, not a scheduler trace or hard-realtime guarantee.

One source change for the serving thread, plus bounded accept-stage diagnostic metadata, then a new source-held candidate, m2301/m2302 once each. Two cold normal exit0 before g110, G1 before g201. If actual guard fails, preserve/close and diagnose raw; no blind retry. If power/disk/artifact admission fails, code/mock only. One agent switches specification/build/verify; no independent-review claim.
