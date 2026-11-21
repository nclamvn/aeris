# Native filesystem storage assessment: STOP before implementation

This is bounded storage R&D, not permission to modify the packager, create a C0, publish an artifact or start actors. No existing source/artifact was compressed or modified. The40MiB artifact cap and6MiB reserve remain unchanged.

## Independently verified lower bound

The selected immutable runtime's actual `allocated_artifact_union` reports34,807,808B. Cap41,943,040 minus reserve6,291,456 minus current34,807,808 leaves843,776B.

The26 known current R1 Python/owner-asset objects are26 distinct uncached hashes. Their799,905 plaintext bytes require851,968B with the existing4KiB uncompressed precharge. They alone exceed available space by8,192B, before the new namespace, regenerated writer pins/product closure, entry/helper changes, Node files, QA gate and candidate manifest. An uncompressed whole candidate is therefore not feasible under the present forecast.

## One completed native probe

The probe used only new fixture files in `planning/betasim25/repair01/codex-tmp-artifact-probe-20261111`, with a2MiB logical limit. Peak observed logical footprint was1,642,589B. The directory was deleted in `finally`; no fixture remains. No dependency installation or artifact-pool write occurred. Filesystem is APFS; macOS27.2, build26B123.

Builtin `/usr/bin/ditto --hfsCompression --noclone` compressed15 of the26 exact input snapshots;11 remained uncompressed. Ordinary plaintext reads preserved every SHA and byte count. All destination modes were0444 and remained unchanged after plaintext reads. All26 original input hashes/modes/sizes were stable across the probe. Native compression used decmpfs type8 with compressed bytes in the hidden resource fork; this probe observed no inline/type7 compression.

| Measured or conservative quantity | Bytes |
| --- | ---: |
| Known26 plaintext logical bytes |799,905 |
| Existing uncompressed4KiB precharge |851,968 |
| Native-compressed result: st_blocks / all-fork allocated |425,984 |
| All raw xattr values, including resource-fork payload |242,591 |
| All xattr values rounded individually to4KiB |438,272 |
| Conservative all-fork plus non-fork-xattr charge |593,920 |
| Remaining after this known26 conservative charge |249,856 |

The593,920B forecast is `max(st_blocks*512, ATTR_FILE_ALLOCSIZE, align4K(raw ResourceFork bytes)) + sum(align4K(each non-ResourceFork xattr value))`, independently for each new inode. This includes the ResourceFork payload once plus the decmpfs/provenance attributes. Native `getattrlist` all-fork allocation and st_blocks agreed for every sample. For type8 compressed files, the separately reported resource-fork allocation was zero despite the hidden ResourceFork value being present, so reading that one field alone is inadequate. Hidden attributes were enumerated with native `XATTR_SHOWCOMPRESSION` and NOFOLLOW flags.

The current425,984B counter alone does not charge observable non-fork attribute payload. The aligned extra167,936B is conservative per-new-file accounting, not an exact attribution of shared APFS B-tree metadata sectors. Adding all xattrs again without recognizing the already-counted resource fork would double-count that payload and yield864,256B. No space credit is justified by either an assumed compression ratio or st_blocks alone.

If the change is restricted to adding charges for only newly compressed inodes, the additional allowance over the present counter is122,880B for the15 compressed objects, giving548,864B under existing plaintext rules. The stricter full-new-fixture forecast used here remains593,920B. Existing objects are not retrospectively discounted or compressed.

APFS `clonefile` succeeded for new compressed and plain fixtures, preserving bytes, modes and compression, but produced separate inodes with the same reported allocation. Existing inode-union accounting therefore grants no clone credit. Changing one byte of the compressed clone expanded it from40,960 to118,784B and removed its compression flag; the original SHA remained unchanged. A hardlink shared the same inode and compressed representation, matching the existing object-to-source-alias arrangement, but supplies no cached-origin credit for a new content hash. A preserve-compression copy retained compression; an explicit non-preserving copy expanded. Random65,536B input was correctly left uncompressed by ditto.

## Remaining proof and source implications

The593,920B known subset leaves249,856B. The prior namespace estimate alone is approximately217KiB; it is not the final R1 namespace bound. Mandatory regenerated assets/helpers/Node and the final actual candidate manifest have not been generated or measured. Whole-candidate final fit is therefore unproved. Native compression of additional new files might help, but their physical size cannot be inferred from these samples.

No exact worst-case internal ditto temporary-allocation bound was established. The largest known plain object needs118,784B aligned, but future regenerated files may be larger. Observed phase footprints do not certify every transient filesystem allocation. A future implementation would require a complete actual DRAFT_R1 source/candidate preview, exact hashes and namespace, verified per-file representation/allocation, and a conservative within-pool creation-peak theorem before writes. It must reserve the unchanged6MiB throughout, count attempted/failed prefixes, and retain the10GiB free-disk floor. Trial files outside the artifact pool cannot become uncharged retained objects or supply cached size/origin credit.

At minimum a future source change would affect candidate object/manifest publication and preflight, shared allocation accounting used by candidate preview and Inventory/health guards, representation validation for new compressed objects, and the resulting source/input/writer pins. Unknown compression types, changed attributes, unstable file identity or failed durable readback must refuse; plaintext bytes/modes and the existing loader contract must remain exact. This assessment implements none of those changes.

Evidence: `artifact-storage-probe.json` contains every measured file SHA, logical/allocation/fork/xattr length, native compression header, clone/hardlink result and cleanup status. The probe's measurements are DATA only. Overall disposition: STOP, obtain the complete actual DRAFT_R1 forecast before making one whole-budget decision.
