# G3READER02 isolated repair handoff

Read delivery/COMPLETION-G3READER02.md. Status: genuine source-reader preflight repaired and verified; m2701 first-install FAILED in inherited AndroidDevice command core. No native/SITL acceptance.

Do not rerun consumed m2701 or m2601, clear profiles/ledgers, archive failures or modify frozen candidates. Correct-reader proof is not authority to bypass a failed installation.

Source/mock entrypoints:

    python3 -B -m unittest planning.betasimrc02.g3reader.test_readers planning.betasimrc02.g3reader.test_campaign -q

Independent QA modules/commands are recorded in evidence/betasim-g3-reader/qa/verification01.json. New source remains bound to derivation01.json and the compact QA packaging seal. Candidate535ff2... is preserved unchanged.

reader_contract.py uses real source_pin/read_index against exact module origins before any historical child, profile or WorkbenchRuntime bootstrap. bootstrap/guarded_transport.py reuses that same registry, with no fake local runner/replay siblings. root.py checks all38m2601file hashes beforeactor.

Next repair must replay real selected-candidate AndroidDevice.command/_command with only OS fake pipes and actual mock budget/recorders, fix the three __name__in identifier errors and check role-admission progression before another actor/candidate. Keep100/200/250ms and all budgets/one-attempt rules. No production signing.
