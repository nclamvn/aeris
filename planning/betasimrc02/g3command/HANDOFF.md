# G3COMMAND03 isolated replay

Read delivery/COMPLETION-G3COMMAND03.md first. Patched source/replay READY; Android/SITL NOT RUN because original artifact/reserve admission refuses the proposed repair. Existing m2601/m2701 must remain unchanged.

Run only the actor-free replay:

    python3 -B -m unittest planning.betasimrc02.g3command.test_command planning.betasimrc02.g3command.qa.test_command_qa -v

android.py is an exact three-token derivation from immutable candidate535ff2...; overlay.py loads all other runtime modules from that candidate, validates hashes/MRO and explicitly labels the result PROPOSED_ONE_FILE_OVERLAY_NOT_SEALED_CANDIDATE. The original live module-origin gate rejects this overlay. Do not use it for an SDK/Android/flight process.

Mock admission fixtures route Escrow into temporary mock-only namespaces; actual command bodies, Budget/OnceStore operations and reader APIs are exercised with fake pipes. Fresh nested Device is an exact source-bound class-body extraction for tests, not real run_owned/native acceptance. Raw fixture assertions are validated before fixture cleanup; they are not actual Android raw evidence.

No new candidate/profile/slot or APK was created. Do not publish, change quotas/reserve, delete history, archive/reset old failures or run oldcampaign without new explicit budget/campaign qualification.
