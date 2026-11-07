# G3LIVE preparation handoff

This is a bounded source derivation of the frozen G3 module set, with separate profile and metadata namespaces. BASE-G3-HANDOFF.md preserves the preceding code/mock explanation; it is not new live acceptance.

Authorized work now: source preparation, mock/replay, source holding, read-only admission, and one generic helper Java/DEX build using existing tools. No AVD/emulator/Android/SITL, candidate or APK packaging/signing is authorized in this step.

Run mock checks from the repository root with `python3 -B planning/betasimrc02/g3live/verify.py`. `prepare.py` changes only the new staging contracts and appends new evidence. Source consistency and mock success do not remove the execution hold.

All21 role identities/order and actual same-candidate installation, SDK, native, mission and storage prerequisites remain. Synthetic predecessor fixtures and mocked SDK closures remain test-only. The next live stages must be separately authorized and admitted; this handoff does not start them.

Read the append-only source derivation, actual helper compiler logs/receipt and final source gate under evidence/betasim-g3-live. Existing source/candidates and ENDURE are unchanged.
