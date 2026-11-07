# Beta Android integrated runtime

The goal is one development APK and one host runtime completing survey → preflight → AUTO → landed review → SAF, with video/payload and fault/restart checks. The current increment is source integration and host mock verification. It is not an Android beta acceptance.

`runtime/companion.mjs` selects `product/server-codec09c.mjs`, which selects the staged product session. Native sources retain the existing ProductActivity, input, SAF and journal implementation, with fresh-registry17 genesis and its protected development receiver. No original application, runtime candidate, ENDURE or handoff source is edited.

The product session arms its managed terminal observer only after an explicitly requested AUTO command succeeds on the selected run/session/boot/mission. It uses original RX and completion observations, rechecks after the durable barrier, revokes authority, then invokes the existing review/store/close path. It sends no flight command. Loss of permission, changed boot, manual obligations, uncertain IO and stale data prevent success. A failed close is latched with its original error; no automatic retry or authority restoration occurs.

The isolated revocation path also clears its published task even when an already-failed journal throws before the first asynchronous wait. The previous assignment/cleanup order could leave a rejected task installed and recurse indefinitely on later cleanup. Fault injection covers the actual session path.

Run the bounded host check from the repository:

```sh
python3 -B planning/betaandroid01/verify.py
```

It checks original/staged pins, exercises the actual product entry with mock providers, compiles the exact14 staged Android Java files, replays fresh registry/JVM faults, and invokes the unchanged read-only preflight. It creates a numbered verification receipt, launches no Android/AP, and removes its compiler/test scratch directories. Memory writer receipts in Node tests are explicitly mock; they do not prove actual fsync, media FPS, APK signatures, Android UI or flight.

Staging receipts01–04 preserve the development sequence. `stage.py` uses byte-pinned original modules and exact patch anchors. The staged modules are editable only within this new increment; rerunning without the correct prior receipt fails on drift. Original files must remain unchanged.

## Remaining acceptance gates

| Gate | Required original evidence |
| --- | --- |
| G0 | Full source/resource closure; development APK signature and runtime/profile binding |
| G1 | Fresh owned install, private TAR and registry head before Activity, two cold starts |
| G2 | Two short flights before3polygon+3corridor; one model through upload/readback, AUTO, video/payload and review |
| G3 | Link loss, AP reboot, Android restart, revoked permissions and independently checked SAF export/import |
| G4 | One600s integrated interval on the same APK/runtime/profile, without intervention; no stitched short-run credit |

The existing100/200/250ms guards, speedup1, cap500ms, lossless recording, fsync-before-sensor and cumulative old pools remain authoritative. The source observer's250ms closure check is additive; it does not change AP telemetry or existing input/clock policy. ACK is not execution and synthetic captures remain actualImages=0.

Resource numbers in the report are conservative cap sums, not permission to launch or measured allocations. The new AVD needs its configured data/cache reserve in addition to the existing512MiB growth allowance. Each actual launch must pass the existing admission. No historical missing file becomes free quota or a completed gate.
