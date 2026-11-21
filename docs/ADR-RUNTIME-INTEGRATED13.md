# ADR: one runtime, one lifecycle resource model

Accepted for isolated implementation and code/mock proof on09/11/2026; no actor qualification implied.

G0-QUALIFY12 proved component behavior and three finite workloads but actual profile entry failed: four durable control files added16KiB while their full future obligations and a20KiB overlap remained reserved. The101MiB check exceeded by4KiB before any Android process. An initial snapshot is therefore insufficient evidence for lifecycle feasibility.

Replace duplicated accounting/dispatch paths with one source-bound catalogue and snapshot model shared across publication, admission, claim, close and restart. Publication transfers its own bounded obligation from future to actual after durable original evidence. Invalid/uncertain states keep holds and stop. Actual bytes and failed ownership never disappear from accounting. Keep live writer guards; the model runs at cold boundaries.

Consolidate the successor entry instead of creating an application generation for every fix. Preserve all old versions and evidence. Only genuinely unused executable wrappers can leave the functional graph; a historical audit that executes old code still has those executable dependencies.

Capacity is a whole-milestone design constraint, with existing40/101MiB and1152KiB caps. Current shared diagnostic head184KiB is smaller than the old204KiB promise. No actor is authorized by repairing metadata alone. Any smaller physical profile must be proven at source for worst-case data and publication peaks without dropping observations or changing original hard guards.

Rejected: a blanket-overlap subtraction without original-file proof, a higher cap after each refusal, source relabeling to manufacture headroom, retry-until-green, and declaring beta from component tests.

Scope, ordered gates, correction limits and outcome reporting are in `delivery/TIP-RUNTIME-INTEGRATED13.md`.
