# ARTIFACT-STORAGE06

Outcome: seal the Guardian funding fix within the existing artifact cap, preserving all historical bytes, error leases and logs. Single-agent Contractor/Builder/Verify; no independent review claimed.

The immutable CAS already deduplicates identical source by inode. New deduplication offers zero savings. The selected alternative uses the existing transparent APFS compression codec and accounting, on exactly two read-only single-link CAS objects, retaining their exact plaintext SHA, mode, size and mtime. No manifest, native APK, receipts, log, legacy compressed inode or ledger is eligible. Old candidates keep every pathname and logical byte.

Storage staging is bounded by the existing 2 MiB compression staging limit, same volume, minimum free 10 GiB + 256 MiB. Staging and rollback bytes are measured separately, never credited as freed space before commit. No actor can start during the six-lock transaction. Each target is replaced atomically with a validated compressed inode; original inode has an owned rollback link until all postchecks pass. Restart can roll back partial work. Only owned staging links are removed after commit; original evidence paths remain. Report inode/flag changes explicitly.

AC: mock successful commit, fault/restart rollback, corrupt source, writable source, extra links, symlink and incorrect charged accounting must be checked before mutation. Real source/candidate preservation audit, two-object SHA readback, existing charged_bytes calculation and allocation union must pass after commit. Seal only one successor using the five Guardian05 source changes, regenerate pins and namespace, run sealed producer mocks and real launcher admission. Android/SITL only after all current gates admit; no automated retry or cap increase. Failure stops actor progression with evidence retained.

Caps remain 42,356,736 artifact bytes, 5,242,880 reserve bytes, 101 MiB metadata, 3 MiB Guardian, all other pools and 100/200/250 ms guards unchanged. No deletion/archive/reset/refund.

## Measured extension within the same authorization

The two single-link objects saved only 32 KiB, insufficient for both the ZIP and new bootstraps. A further closed alias set (historical android.py plus its CAS aliases) saved another 32 KiB after 14 APFS fixture cases. Its temporary extra charge was 28 KiB, funded by the first 32 KiB saving; the 5 MiB reserve was untouched. One attempted verification used the current validator against an older manifest schema, which was incompatible; the storage transaction rolled back exactly. The final transaction verifies the current frozen base with its full loader, all 13,583 protected plaintext files, and the exact old aliases. No old schema was upgraded or accepted by weakening its validator. Original and rollback transaction records are retained.

Net saved: 65,536 bytes. The successor ZIP plus bootstraps costs 49,152 bytes, leaving 16,384 bytes beyond the preserved 5,242,880-byte reserve. A readonly launcher screen passed under six actual locks, with 14 quarantined leases / 2,285,824 bytes retained and no refund. This is not SDK, Android or flight qualification.
