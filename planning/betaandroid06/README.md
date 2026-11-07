# G110 recovery: code/mock handoff

Start with [the handoff](../../delivery/HANDOFF-BETA-ANDROID06.md). This milestone implements and tests an append-only, proof-bound recovery path for exactly the unused g110 generation. It has not run on Android, and g110 remains OPEN in the last actual cold evidence.

`verification/` contains byte-identical copies of selected host verification receipts, their hashes and the user's decision to defer Android. The original receipts remain on the evidence host. These copies are not new acceptance results.

The Git snapshot includes the isolated staging runtime and the betaandroid01–05 source dependencies that betaandroid06 imports. It does not replace or modify retained candidates. Artifact24MiB, metadata100MiB, HostHealth100ms, writer/UI200ms, freshness250ms and the remaining guards are unchanged.

Mock/JVM checks require Python3 and the OpenJDK17 path specified in the test adapter. The original-data replay and binding tests additionally require the private host evidence referenced by the held anchors, including g110, m2405 and the fresh-registry genesis. A source-only clone does not contain that raw evidence, SDK, AVD, retained candidate pools or runtime binaries. Obtain the matching private evidence separately and verify its hashes. Do not fabricate missing originals or treat their absence as a test pass.

See the handoff for the five test commands and the completed 65-test scope. Do not execute `driver.py`, install the helper or start Android/SITL as part of receiving this code/mock milestone. Device recovery and any subsequent qualification require a separately authorized, genuinely admitted candidate.
