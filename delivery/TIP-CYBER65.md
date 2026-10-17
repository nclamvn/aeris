# CYBER65 · Phase One seam / dual operator / multipayload mock corpus

2026-10-15 · Authorized isolated mock/replay implementation of CY-RM02/03/04. Single-agent specification → implementation → verification; no independent human review. New files only pilot/cyber65, evidence/cyber65 and scoped documents. Reuse pinned P22/T25 modules read-only.

REQ/AC:
1. C65-01: versioned Phase One descriptor and semantic controls with explicit units, source/config identity and null model/firmware/lens/API; unknown profile cannot dispatch. Synthetic mapping is generic pinned MAVLink, never a claimed Phase One SDK implementation. Unsupported exposure/aperture/etc remain unavailable.
2. C65-02: two mock-authenticated subjects, exclusive per-scope ownership (aircraft/camera/gimbal), role checks, fresh identity/session/context and bounded explicit consent transfer. Grant/revoke/expiry/reboot/loss/clock failure invalidate tickets; no implicit ownership from feed selection or restart. Mock identity is not production authentication. No flight command encoding or in-flight loss-policy invention.
3. C65-03: route only through branded in-memory T25 MockTransport; exact explicit target and capability, component/proxy/shared-manager routing. Serialize ambiguous keys, quarantine late ACKs, no retry/failover; bind dispatch to authority ticket and observed route generation.
4. C65-04: separate intent/send/ACK/consistent-unattributed observation/synthetic exposure/file declaration; actualImages=0 and causalExecutionProven=false. Review binds corpus/context/transaction/authority/raw SHA; tampered or incomplete reviews cannot report complete acceptance; importing history never grants authority.
5. C65-05: persisted scenario corpus with raw frame bytes and explicit expected states covers positive multi-target and negative identity/role/transfer/conflict/expiry/loss/reboot/stale/wrong-target/ACK ambiguity/clock/bounds scenarios. Read replay artifacts independently from generator and assert receiver target exclusion and command fields using selected XML offsets/CRC reference checks.
6. C65-06: run scoped mock suites and inherited P22/T25 regression checks, retain failures/receipts and quantitative REQ mapping. No actual SDK/Phase One/HeraHub/two radios/video/media/field acceptance inferred.
7. C65-07: cumulative before/after SHA incl RESTORE125 and ENDURE, disk>=20GiB with 16MiB budget. No frozen/source/candidate/SOT/old corpus changes, APK/build/install/SITL/emulator/soak/signature or external contact.

Known intake dependencies U03–09/U18/U19 remain open. Mock policy is proposed engineering fixture, not approved CyberHawk flight policy. Controls are discrete transactions, not joystick-rate continuous control. Native/Fly integration remains excluded; no default grant after reconnect.
