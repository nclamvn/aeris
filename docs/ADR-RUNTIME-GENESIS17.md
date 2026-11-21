# ADR: explicit cohort genesis and one independent terminal

Loader16 failed before its Root child: the first intent and failure terminal both required an already existing diagnostic child directory. Publisher fixtures had created that directory, so component success did not establish cold supervisor readiness.

GENESIS17 separates the existing shared-envelope lock, explicit durable child creation, normal writer binding and sole terminal publication. Qualify the funded attempt before genesis; create and fsync exclusively before host/auth and intent. A terminal has one fixed source-held sibling filename inside the same envelope and needs no successful child genesis. Unsafe or unwritable envelopes still refuse persistence honestly. Cold observation never recreates writer permission, and uncertain paths/tails are preserved without adoption, overwrite or retry.

All numeric guards and retained evidence remain unchanged. With 152 KiB left, cold-three remains unfunded. Fresh-only uses a proved phase peak: max(normal 8 KiB, total failed-child 140 KiB) + terminal 8 KiB = 148 KiB. The failure total includes context, intent, result framing and full 128 KiB raw. This is not a smaller raw/failure guard or credit from old files. Source enforcement and physical fault tests must establish the bound before candidate packaging.

The acceptance target is the actual supervisor publication continuation starting with an absent cohort, with qualification checks tested separately and first process creation replaced only by an explicit OS seam. Full new-candidate/Android qualification follows source/mock and actual admission, and is not inferred from fixtures. Scope and stopping rules are in `delivery/TIP-RUNTIME-GENESIS17.md`.
