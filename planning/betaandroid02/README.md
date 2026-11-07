# Fresh native G1 qualification

Selected candidate and actual results: `../../delivery/COMPLETION-BETA-ANDROID02-G1.md`.

This is an isolated runtime adapter, not another APK. It reuses the exact development APK and owned Android 13 profile from BETA-ANDROID01. The fresh genesis is joined to original m1905 command captures and UID 10126. Legacy registry verification remains separate.

Small, non-actor checks from repository root:

```sh
python3 -B planning/betaandroid02/test_index.py
python3 -B planning/betaandroid02/test_sdk.py
python3 -B planning/betaandroid02/test_shutdown.py
```

`runtime/sdk.py --inspect` performs read-only admission. Execution requires a source-bound, role-specific authorization capsule and a previously unused slot. `runtime/native.py` additionally verifies two complete cold-boot originals before G1. Do not reuse m2001/m2101/m2102, overwrite receipts, regenerate anchors, wipe the AVD or treat genesis/empty journals as flight evidence. The second cold boot failed the unchanged 100 ms IPC guard; g110 and g201 remain unstarted.

`prepare.py` and `hold.py` are build-time derivation tools, not resume commands. Do not rerun them over a retained candidate. Changes require a separate held source and a new finite plan; preserve all historical evidence and every quota/guard. No automatic retry/archive.
