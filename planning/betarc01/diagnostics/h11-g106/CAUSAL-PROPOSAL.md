# G106: deadline miss before Android readiness

This is a diagnosis, not an H12 runtime change or authorization to retry G1.

The source-bound replay tool reads only originals from D7dedae, m901, m902 and
g106. It verifies strict IPC framing/CRC, candidate and launch health binding,
actual owner/guardian PID joins, historical cross-raw endpoint identity, exact
request/challenge bytes, server trace closure SHA, and original power-row clocks.
The endpoint inode is a historical cross-raw join, not a new live observation.

## Proven failure

For challenge `667125d5ab68336c37d1c8037e6c243a`, client sequence 285:

| Boundary | Offset from client begin |
| --- | ---: |
| Client request sent | 0.098 ms |
| Server begins accepted connection | 86.185 ms |
| Server finishes parsing request | 86.254 ms |
| Server stamps intended reply | 150.968 ms |
| Server attempts send | 153.279 ms |
| Client timeout handler finishes | 448.506 ms |

The server attempted a 2,282-byte reply after the 100 ms budget. Its send raised
BrokenPipe; the client received zero bytes. The 448.506 ms value includes delayed
timeout handling and does not measure server service time. No valid JSON response
reached schema/freshness validation. Failure is not caused by an overbound frame,
wrong nonce, wrong endpoint, wrong candidate, or byte parsing mismatch.

Owner closure records exceptional physical disposal, no normal completed closure,
no AP start, and no secondary cleanup errors. Historical G106 remains failed.

## Causal limits

The server has no direct filesystem operation in this read path. However,
health.check, audit/state locks, process liveness checks, repeated snapshots and
JSON encoding occupy an uninstrumented 67.025 ms post-parse interval. Existing
evidence cannot distinguish scheduler delay from a lock wait or CPU work there.

No inventory scan overlapped the failure: the last scan ended about 775.983 ms
before client begin. Intended snapshot had no inventory in flight, pending audit
rows zero and no collector failure. Audit writing occurs outside the audit state
lock. The product writer trace contains zero events, because Activity had not
started; this is not proof that the entire machine did no filesystem work.

Simultaneously, separate power helper process command 60 spent 456.621 ms in Popen
with only 2.119 ms helper-thread CPU; its complete query lasted 778.438 ms. The
guardian acquisition thread spent 783.014 ms with 0.758 ms thread CPU. Disk sample
maximum interval grew to 231.095 ms. These cross-process observations support
shared host scheduling/wait pressure. They do not prove which kernel resource,
process, disk operation, or scheduler policy caused it. Process-write attribution
is explicitly correlation, not allocated disk usage or causal identification.

m901 and m902 used the same candidate and completed normally. Their retained final
eight accepted client exchanges are 0.194–0.405 ms and 0.274–1.207 ms. Only the
bounded tail is retained; this does not establish a whole-run latency maximum,
nor prove the G106 event was an irreproducible transient.

## Proposed next boundary, awaiting Root approval

Do not make an unsupported performance repair or repeat full G1. A new isolated
revision should first add fixed, bounded, non-authoritative wall and thread-CPU
measurements to the existing serving path: accept entry/return, challenge parse,
health failure check, audit-lock wait/hold, state-lock wait/hold, power-helper
liveness check, snapshot, JSON encoding and send. Bind rows to actual PID/thread,
request sequence/challenge and original IPC clocks. Keep one prior plus first
failed exchange and the existing finite tail; no per-query filesystem logging,
new polling cadence, timeout retries or uncapped history. Instrumentation failure
must be visible and must not silently authorize health.

Test stage joins and fault attribution with mock clocks and injected lock,
collector, encoder, response and scheduling delays first. A response at 100 ms or
later must still fail, and the input freshness limit remains 250 ms. Once source,
budget and QA gates pass, Root can authorize one STATUS-only Android readiness
measurement with no Activity, admin, AP or archive operation. Only new actual
causal evidence should select a repair. A full G1 retry is not justified by the
current diagnostic alone.

If the measured cause is host-wide descheduling, a Python-only refactor cannot
promise a hard 100 ms deadline on the same loaded host. Preserve fail-closed
behavior and qualify/isolate host resources rather than changing guards or
claiming a repaired algorithm from a successful retry.

## Reproduction

From the repository, with no runtime actors:

    PYTHONDONTWRITEBYTECODE=1 AERIS_REPOSITORY_ROOT="$PWD" python3 -B planning/betarc01/diagnostics/h11-g106/analyze.py
    PYTHONDONTWRITEBYTECODE=1 AERIS_REPOSITORY_ROOT="$PWD" python3 -B planning/betarc01/diagnostics/h11-g106/test_analyze.py

The six bounded replay tests exercise actual originals and in-memory adverse
changes to owner PID, launch binding, closure hash, binary frame and historical
endpoint join. They validate this diagnostic's rejection behavior, not product
G1 acceptance. No installs, scratch copies, APKs, runtime actors or signatures.
