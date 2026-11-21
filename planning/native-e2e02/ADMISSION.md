# Admission disposition: blocked before packaging and actors

The tested fix is integrated into draft `aeris_runtime/fresh_transport.py`. Both the exact install-command allowlist and the real APK Contract resolve the APK from `WorkbenchRuntime.candidate_archive`, while the compatibility source remains `WorkbenchRuntime.candidate`.

The cold proof reads the real retained ledgers, escrow and registry under all six locks. It preserves 45 uncertain leases totaling 6,563,842 bytes, zero refunds, both m6801/m7001 as current metadata, and all original captures. The failure-chain reader validates every recorded byte, source, producer, closure and membership. Exceptional SDK exit 0 is cleanup only; neither failed installation earns native or flight credit.

The sealed artifact occupies 28 KiB: ZIP 20 KiB, one physical dispatcher inode 4 KiB exposed through two entry names, and a separate exclusive spec inode 4 KiB. The signed development APK remains the already-charged immutable inode. One source-only ZIP, shared dispatcher, exclusive spec and immutable APK alias were published after the original artifact and source-contract gates passed. No C0, registry, slot, emulator profile or actor permission was created.

After authorized lossless storage accounting, the 36 KiB artifact saving covers this artifact with 8 KiB physical margin while retaining the entire 5 MiB reserve. The inherited sealing formula conservatively adds another 4 KiB, leaving a 4 KiB guarded margin. This resolves the artifact obstacle, but does not authorize a knowingly unfunded six-role campaign.

The remaining independent blocker is precise:

| Concurrent owner | Required bytes |
| --- | ---: |
| AP and backend: two children × (two 500 KiB output pipes + 16 KiB lease slack) | 2,080,768 |
| SDK merged stdout/stderr console: 500 KiB + 16 KiB lease slack | 528,384 |
| Total simultaneous child_output | 2,609,152 |
| Actual available after retaining all failed leases | 2,080,768 |
| Deficit | 528,384 |

The existing `raw_retention.retain` copies the console after positively proven normal drain and grants zero credit. It cannot legitimately fund SDK output before actors start. The current draft does not change output guards, allocate from another pool, refund failed leases, increase a cap or masquerade a copied log as pre-funded capture.

Disposition: one candidate is sealed as NOT ADMITTED; whole-scope feasibility is denied by the source model. No slot, APK install, Android emulator or SITL has been launched. This is not a completed live admission qualification. A future change to live console ownership requires a separate explicit design and proof; it is not hidden inside this APK-path repair.
