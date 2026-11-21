# Isolated G3 historical/runtime companion

Read `delivery/COMPLETION-G3GATE01.md` first. Status: historical split source/mock verified; fresh-install m2601 FAILED, no SDK/native/SITL/10-minute acceptance.

Readonly historical classification (does not authorize actors):

    python3 -B planning/betasimrc02/g3gate/gate.py

Focused mock suite (no emulator or SDK actors):

    python3 -B -m unittest planning.betasimrc02.g3gate.test_gate planning.betasimrc02.g3gate.qa.test_gate_qa planning.betasimrc02.g3gate.test_bootstrap planning.betasimrc02.g3gate.qa.test_bootstrap_qa -q

`policy.json` is a fixed exact-gap disposition. Do not regenerate it from current missing files, turn old checker FAIL into PASS, or use policy-draft files as runtime policy. Code/policy/frozen maps and all original protected manifests are SHA bound.

`runtime/source` is a finite isolated derivation, not the mutable old source. `derivation02.json` and QA verification02 bind its exact source and graph. Root/fresh are source-held entries and still require exact candidate, fresh history check, complete budgets, original role authorization and same-candidate prerequisites.

Do not rerun the published candidate on consumed m2601, reset its profile/ledger, archive its failure or create fake runner/replay files. The live failure requires a genuine reader-contract rehearsal before Guardian creation and a separately bound new campaign namespace. Preserve the current candidate and all m2601 evidence. No production signing or flight acceptance is provided.
