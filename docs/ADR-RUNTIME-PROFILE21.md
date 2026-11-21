# ADR: derive and validate the whole Android profile before publication

Date: 10/11/2026. Status: implementation and source/mock verification in progress; no actor qualification.

## Cause and decision

The BUDGET20 preparation changed its AVD namespace and generated the correct INI bytes, but retained the previous spec's nested `prerequisites.avdIndex.sha256`. The original pre-Guardian verifier correctly refused `FRESH_AVD_EXACT_FRESH_AVD_INDEX` before emulator, Guardian, case or AP creation. The failed candidate, source, two INI files, full raw stderr, control and independent terminal remain immutable.

Use one pure profile contract for both assembly and runtime screening. Derive the home, AVD, SDK-related paths, argv, config digest and index path/digest together from the actual selected `avd_gate` contract. Preserve all native binary/image/ADB digest values and unrelated policies. Validate all coupled fields before sealing source, and again before any profile directory or file is created. Keep the original actual filesystem/SDK gate after preparation; a pure data check does not replace it or grant execution authority.

Reject mismatched and foreign fields, ADB parent traversal, stale index/config pins and altered argv early. Do not repair the failed20 spec or its existing profile in place. A new compatible source tree gets unused identities under the original role grammar. Existing ES20/TD20 wire formats, all 21 roles, owner and counter limits, numerical guards and source/authority checks are unchanged.

## Unchanged budget boundary

The retained diagnostic allocation is 1,048,576 bytes under a 1,179,648-byte cap. The remaining 131,072 bytes cannot contain a new unchanged worst-case fresh trial. A legal full raw split of 1 and 131,071 bytes requires 4,096 plus 131,072 physical bytes, or 135,168 bytes, before control or closure. With a nonempty 4 KiB control and independent 4 KiB terminal, the existing proved requirement is 143,360 bytes. The shortfall is 12,288 bytes and is not an arithmetic overlap.

Do not turn this refusal into a PASS by subtracting old originals, assuming compression, shrinking raw/error coverage, moving evidence to another domain or changing a guard. Complete the integrated source, targeted mock/replay and source-only admission. Keep the new profile/candidate/actors absent when any current gate fails. Native and Android/SITL acceptance remain separate, unproved stages.

## Verification scope

Use the real new assembler and provisioner call paths, not only a standalone generator test. Prove stale data is rejected before writes and all derived fields agree on unseen ASCII and Unicode roots. Distinguish actual old-profile read-only replay, owned filesystem/mock fixtures, SOURCE_ONLY resource observation and real selected-target Android qualification. Independently remeasure allocation, check the unchanged lower bound, and verify old fingerprints/membership/modes after work.
