# Integrated BETA-SIM runtime: RC02 closure work

**Code/mock integration passes. Android–SITL and beta acceptance remain NOT READY.**

This continues the same milestone and mutable betaandroid01 runtime. It does not
create another flight engine or replace the existing APK. Read [TIP/ADR](TIP.md)
and [the integrated closure scope](TIP-BETA-CLOSURE.md).

The runtime now consumes one source-held integrated manifest for role, run,
duration, profile, corpus and journal runway. The Node role view is derived from
the same manifest. Six different held KML inputs reach the existing public fixture
API and mission compiler. Requests cannot switch to another role's corpus kind.

`metadata_campaign.py` is a cold-boundary escrow. The existing MetadataBudget
continues to guard live writes. A normally closed owner replays SDK/Guardian
originals, irreversibly fences its local ledger, then transfers only unspent
credit. A crash, pending lease, failed fsync, source mismatch, stale commit or
quota increase stops progression. All snapshots/intents remain recorded. The
192 MiB export high-water also carries across steps. No shared escrow IO is
added to live input writes; the regression explicitly rejects such a call.

Genesis resolves the current candidate's actual install slot and bounded raw
install/profile/TAR evidence. It cannot fall back to historical m1905 if the new
manifest disappears. Fresh continuation uses current cold data and the generic
original-input verifier, rather than old g103/g107/g108/g110 inheritance. The 280
obsolete forensic receipt dependencies are removed from the active read graph;
all their original bytes still match. No binary input classification is changed.

Journal planning now includes the existing two-generation repair reserve inside
the eight-journal ceiling. Four explicit UNUSED boundaries replace the earlier
unsafe boundary at eight nominal journals. Archive remains a separately proved
administrative action. The fresh-profile executor is now connected to Root:
cold backup, independent receiver, once-only PREVIEW/APPLY, original-byte
conservation and a checkpoint after G1/each archive. AUTO includes manual input;
its USED journals require complete original signed-source replay and separately
Root-approved capsules. They cannot be labeled UNUSED. Supply exact capsule
references with `--approved-source` to the archive driver, after cold replay by
the existing `planning/betarc01/archive/source_replay.py` tooling. The executor
does not create its own Root approval. No archive has run on Android here.

**The complete G1–G4 chain remains NOT READY.** G3 expected interruption still
enters the existing exceptional disposal, so it cannot advance healthy escrow.
The native restart can leave an OPEN generation; the nominal closed-native
export cannot prove it CLOSED. AP reboot additionally requires an original
read-only new-context observation which is not in this fresh release sequence.
Those protocol/lifecycle paths are unimplemented, not merely untested. They
must be joined without resetting failure/quotas, changing the closed-input
guard, inventing ground/completion or restoring authority. Do not freeze a beta
candidate or start the full campaign from component mock results.

## Reproduce the bounded checks

From the repository root:

```sh
python3 -B planning/betasimrc02/verify.py
python3 -B planning/betasimrc02/admission.py
```

Verification05 records 177 framework scenarios, all passing: the earlier 112,
22 fresh archive scenarios, 14 held fault/maintenance scenarios, 14 legacy
strict archive regressions, 6 Python closure checks and 9 package-hold/native
binding checks. The signed-used Node script additionally reports its
own internal cryptographic cases; it is not added as real flights. Later source
closure checks and verification receipts must be read by exact filename and hash.
Repeated verification runs and independent reruns are not added to that count.

Independent component QA is recorded at
`evidence/betasimrc02/release-qa01/report.json`. This is source/component review,
not an independent Android operator acceptance or a beta certificate.

The twenty-step metadata simulation uses small mock payloads with real scratch
filesystem operations. It does not prove that twenty real video/payload sessions
fit the quota, meet latency/FPS targets or retain all actual flight frames.

Host/source metadata is about 36.32 MiB and the whole-campaign future reserve is
61.25 MiB, totaling about 97.57 MiB below the unchanged 100 MiB cap. Full retained disk reservation is
about 32.17 GiB; the latest observed free disk is about 17 GiB, so no profile is created
and no Android/SITL actor is started. This forecast does not replace actual
per-launch inventory, signature, power, APK/profile, freshness or native gates.

`runtime/root.py` owns the profile selection and dispatches only source-held
drivers. A clean config/index can be provisioned only after all admission checks;
userdata is never copied, cleared or adopted. The future profile path is
`.local/betaintegrated01/betasimrc02`, distinct from the old g110 profile.

Evidence lives under `evidence/betasimrc02/`. The development APK was not rebuilt
or signed. One engineering candidate labeled `betasim-rc02-code-mock-hold` was
created; no historical selection changed. Root, direct execution permission and
bootstrap refuse actors for this label, while inspection stays read-only. See
`evidence/betasimrc02/HANDOFF-CODE-MOCK.json` and
`delivery/COMPLETION-BETA-SIM-INTEGRATED-CODE-MOCK.md` for exact hashes and limits.
The host helpers are SHA-bound outside the candidate, so this package needs the
exact current checkout and is not a standalone portable installer. No production
or hardware readiness is claimed. Old candidates, ENDURE and the handoff repository stay
unchanged. Builder and independent component review are separated for this
closure increment. Source budget/guard gates and mock evidence do not replace
new-install, two-cold-boot, actual Android–SITL or the 600-second interval.
