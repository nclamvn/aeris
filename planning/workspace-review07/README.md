# Exact-SHA restoration790: incident record and tools

The completed restoration is documented in [COMPLETION-RESTORE790-PLAN02](../../delivery/COMPLETION-RESTORE790-PLAN02.md). The earlier [workspace review](../../delivery/REVIEW-WORKSPACE07-RESTORE-PREP.md) remains a historical preparation snapshot.

790 missing paths were restored from exact originals without overwriting an existing file. Readback verified SHA, size, mode and independent target identity. All49 retained candidate manifests and9,647 reference/object checks passed. Of68,626 historical protected path contents,68,624 match and none are missing; README.md and docs/ROADMAP.md retain their pre-existing document changes. Existing symlinks have a separate, explicitly bounded verification report. This is restoration acceptance, not Beta, G1 or ENDURE soak acceptance.

## Contents

- `review.py`: read-only inventory and donor search; creates new preparation receipts exclusively.
- `restore.py`: the historical authorized Plan02 executor. It binds Plan SHA, HEAD and790 targets, verifies sources, maintains a disk floor, creates independent copies and publishes without replacing a destination. Existing exact targets are preserved; conflicts fail. It does not start Android or alter runtime guards.
- `test_restore.py`: eight host-fixture safety tests, including bad sources, target races, symlinks and failure after publication.
- `verify_restored.py`: readback of restored paths, protected manifests, candidate sources/objects, ENDURE snapshots and unchanged workspace/Git state.
- `verification/`: byte-identical copies of the original incident receipts, Plan02, CSV, per-file results, follow-up verification and fingerprints, with a SHA256 manifest.

The raw805MB of restored assets, signed packages, SDK/AVD and host evidence remain on the host under the existing repository policy. This Git packet records the operation and does not duplicate those assets or change old candidates, source snapshots, receipts, trust or signing keys.

## Safe validation

From the repository root, the isolated helper tests can be run without Android:

```sh
python3 -B planning/workspace-review07/test_restore.py
```

For packet integrity, compare each file's byte count and SHA256 with `verification/manifest.json`. Preserve the exact original receipt bytes. The copied records describe the host and HEAD at their original observation times, not the Git commit that later stores them.

The original Plan02 CSV retains its CRLF record endings. Preserve those bytes and its hash; a default Git whitespace check reports the carriage returns as trailing whitespace. Validate that CSV with `cr-at-eol` allowed, and keep the default check for the other files. No source/evidence normalization or permanent Git configuration change is needed.

Do not rerun the historical executor or verifiers merely to reproduce a report. They use fixed original evidence locations and exclusive receipt names. `restore.py` deliberately requires historical HEAD `b02220b79c346f27e6726ff166083108f60720af`; it should refuse later commits. A new incident requires a new reviewed target plan and explicit authorization, with current source/target, disk and HEAD checks. Do not relax these checks, overwrite current files, delete receipts or regenerate evidence to make a replay pass.

No Android, SITL, journal recovery, build, signing, guard change or new flight authority was performed. g110 remains OPEN in its latest actual evidence. The remaining source changes and unrelated untracked files are outside this Git milestone.
