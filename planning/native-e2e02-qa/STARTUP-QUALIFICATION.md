# Independent startup qualification boundaries

The original R4 failure is reproduced by a real WorkbenchRuntime: candidate is the frozen BASE directory, while candidate_archive is the executable ZIP. The helper resolves archive.parent/digest/native.apk. A SimpleNamespace with candidate equal to a ZIP is an invalid substitute for this ABI.

Pre-package code checks completed:

- test_real_owner.py: real R4 owner, actual signed APK bytes, real FreshInstall Contract/_verify_apk and production install-command admission gate. Only proof-read boundary mocked; no owner context entered.
- test_integrated_helper.py: entire draft fresh_transport source compiled in an isolated module, real owner and protocol/GuardedTransport gate. Correct install accepted once, stale BASE and wrong ZIP-parent paths and duplicate rejected. run_owned's Contract expression is checked structurally; the live function is not executed.
- test_draft_chain.py: both failed original slots verified through real source functions against originals, escrow, registry, stdout/stderr capture, Guardian failure closure and producer absence. All 45 leases/6,563,842 bytes remain quarantined with zero refund. Both failed slots remain charged current metadata. Faults refuse credit, Activity, acceptance, source/ledger/primary-error drift, dropped lease, unknown namespace or symlink.

After one artifact-only seal, before any actor:

1. In a fresh Python process, load the actual ZIP by its SHA and run actual load/unpack/source closure, not a draft dictionary in an already-loaded namespace. Check ZIP at most 52 KiB, bootstrap at most 16 KiB, delta catalogue at most 32, actual all-fork artifact union with all predecessors and at least 5 MiB reserve. Independently verify APK alias same already-charged immutable inode and single listed asset member.
2. Enter actual sealed use_selected, construct real WorkbenchRuntime from that ZIP, same source SHA, true new slot/spec. Do not enter owner context. Confirm owner.candidate remains BASE and candidate_archive the new ZIP. Run real APK helper, Contract and _verify_apk with synthetic constructor-shape fields explicitly labelled. Run real transport install matcher, stale path and repeated mutation negatives without dispatch/capture.
3. Run avd_gate.rehearse and verify_selected_spec using actual disk spec and packaged avd-index. Spec must have nlink=1. New profile userdata/AVD paths must be absent, canonical and symlink-free before fresh install. Old consumed R3 profile must remain untouched. Same source/pin/config/index must reach all six drivers.
4. Through actual supervisor driver_args and actual runtime_zip.inspect_driver, run each real transformed CLI with --inspect: fresh-install, sdk-first, sdk-second, native-gate, unused-maintenance and polygon. Confirm candidate ZIP SHA, compatibility BASE directory, exact new slot, spec SHA/path, exact driver source origin and program SHA, no actors/slot creation. Do not replace dispatch with a fake success receipt. --inspect does not prove a funded execution permit.
5. Under exactly the current six real locks, verify finite predecessor chain/45 leases, namespace and current source receipt; preserve all original state/counters and reject stale/changed identities. Runtime registry publication or writer transfer remains a separate real transaction and cannot be claimed by a source-only test.
6. Run real admission with current source, physical disk, power, artifact/metadata/diagnostic counters, whole six-role budgets and exact supervisor. Preserve refusal evidence. No C0 publication, registry, slot, profile provisioning, emulator/Android/SITL or retry when any gate refuses.

Known independent funding blocker (not a performance failure):

polygon simultaneous child_output need is 2,609,152 bytes: AP/backend holds 2,080,768 plus Guardian SDK console hold 528,384. Available child_output is 2,080,768. Deficit 528,384. No holds are refundable from prior uncertain failures. Artifact compression does not fund metadata child_output. No lower log limits, reassignment to raw, scope reduction or cap increase is implied by this QA.

Selection isolation matters: generating a draft and constructing an R4 owner in the same interpreter can leave role modules cached, causing PRODUCT_RUNTIME_EXPLICIT_SCOPE; nesting selected contexts can refuse A0_MODULE_PRELOADED. Use a fresh Python process for each exact selected-source qualification. These errors must not be dismissed or patched around as actor authority.

Android, native UI, G1, AUTO, video/payload, SAF, restart and 10-minute product acceptance have not been proven by these QA scripts.
