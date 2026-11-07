# G3LIVE: helper build and isolated preparation only

Current authorization: prepare this derived source and build the generic Java/DEX helper using existing tools. No AVD creation, emulator, Android or SITL launch, candidate packaging, APK build/signing or execution authorization is included, even if admission later improves.

The detailed current task is recorded in `evidence/betasim-g3-live/TIP-ADR-LIVE01.md`; any earlier broader live wording there is superseded by this narrower current scope. The immutable G3 task/reference is retained as BASE-G3-TIP.md.

Only the SHA-checked210-file subset is derived. The old G3 source/readback, candidates, evidence and ENDURE remain read-only. No hardlink or whole-project copy is used. Namespaces are planning.betasimrc02.g3live, .local/betaintegrated01/betasim-g3-live and evidence/betarc01/release-g3-live.

Keep all21 role identities, run names, slots, order and real prerequisites. Stop if any role slot is occupied; never import the16 synthetic mock predecessors as live evidence. Keep the code/mock execution hold and every100/200/250ms, frame, fsync, clock, power, storage and32/100/192MiB budget guard.

The helper-only compiler guard is separate from whole-campaign runtime admission. A helper build receipt proves compilation and byte binding only. It does not prove Android lock behavior, OPEN recovery, AP reboot, SITL, or beta acceptance.
