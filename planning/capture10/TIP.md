# CAPTURE10: lifecycle capture

Outcome: retire only a successful original capture after its operation lease is durably released, so a later native preparation command cannot collide with a stale object ID. Failed/uncertain producer entries and held leases remain untouched.

Hypotheses: stale weak-reference object ID (high); same operation lease incorrectly re-enrolled (possible); write uncertainty (must remain fail-closed). Reproduce on AndroidDevice.command and prepare_content_reader using real mock ledger/OnceStore and explicit synthetic ADB helper pipes, no Android/SITL actor. Compare old and new code, sequential/nested commands, duplicate enrollment, failure/uncertainty, release failure. Then immutable successor/whole admission only within all existing caps. No new actor without predecessor proof and adequate diagnostic quota.

Single agent switches specification/build/verify roles; review is not independent. Guard 100/200/250 ms, inventory 2s, artifact cap/reserve, metadata/raw/diagnostic caps, old files and ENDURE unchanged. Never rerun old slot. No automatic retries.
