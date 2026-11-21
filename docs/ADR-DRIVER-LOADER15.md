# ADR: explicit driver execution context and a funded qualification prefix

The Boundary14 actual fresh qualification stopped at `fresh.py:23`: it was executed by `runpy.run_path` with an empty `__package__`. Current source, reader, AS_OF binding and budget checks had passed. Existing mocks did not cover the real driver dispatch boundary. This is a loading-contract defect, not a resource refusal.

Use one declared registry and execution API for all six driver kinds. Package-aware execution must preserve actual Root provenance and restore process-global invocation state even when a driver raises. Reuse current source/origin verification rather than trusting filenames or adding arbitrary plugin paths. Actual driver code with realistic argv and source/prerequisite gates is the regression target; a dummy callback or --help is not.

The user forbids cap increases. Remaining diagnostics cannot fund the full 21-role campaign. The Contractor therefore selects only fresh-install and two SDK cold boots as the actual qualification tranche, conditional on proof: 8 KiB normal +140 KiB failure +8 KiB final =156 KiB. This changes the declared workload, not numeric guards. A source-bound execution scope must block the other roles even if requested directly. All six driver paths are still verified by mock. Native/SITL and beta mission acceptance remain unfunded and unaccepted.

Old candidate/source/evidence remain immutable. The existing AS_OF receipt can be reused as a historical input; it grants no current execution authority and does not erase previous diagnostic spend. A new candidate is assembled once only after mocks and complete tranche admission pass, using the existing compatible CAS format and unchanged development APK. No new sparse source or import-resolver framework is justified by this repair.

Acceptance, stop rules and responsibilities are in `delivery/TIP-DRIVER-LOADER15.md`.
