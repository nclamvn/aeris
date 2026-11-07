# G3 helper and preparation: independent QA

PASS for actual helper build and isolated preparation. Android, emulator, SITL, real OPEN recovery and AP reboot remain NOT CHECKED. The latest user instruction permits preparation only, even if disk admission later improves.

The actual JAR contains one classes.dex, DEX version039. Internal Adler32/SHA1, table bounds, helper class and Android type references pass inspection; deliberately corrupted DEX bytes are rejected. Actual javac and D8 logs both return0. The compiler warning is retained. Source, wrappers, binary and the observed tool files match their recorded SHA-256 values.

The inner build receipt hashes android.jar, D8 script and javac. The outer build trace separately records java and d8.jar. Final-review01.json binds both sets and every original compiler output. This is not a complete OS/JDK dependency attestation or Android execution qualification.

Both outputs are immutable hardlinks to actual CAS objects in the original artifact pool. They add28,672allocated bytes:25,923,584→25,952,256bytes, below32MiB. The new source graph holds all five native inputs and classifies the JAR and receipt as charged new artifacts, with outsideArtifactReadOnly=false. Seven in-memory forged classification, charge, path and missing-JAR-input cases are rejected without touching the actual pool.

All182runtime files and319product pins match source-gate02. New profile config, emulator arguments and .ini index SHA agree with the literal profile generator. No profile, AVD, release ledger or role directory has been created. All21role objects/order and guard values remain unchanged. The old code/mock hold still refuses runtime use. All210old G3 files remain byte-identical.

Independent checks: helper6/6 and namespace/classification13/13. Builder's260test suite is a separate source/mock result, including synthetic predecessor and SDK inventory fixtures. Those fixtures grant no live G0–G2 acceptance.

No new candidate, APK, signature, runtime authorization, emulator, Android or SITL execution was created or performed by QA. No remaining P1 was found in the reviewed preparation. Compiler scratch was removed; QA changed files only in this QA evidence directory.
