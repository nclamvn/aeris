# Owned dual-stack listener correction

The exact m1401 lsof original reports one owned process with IPv4 loopback127.0.0.1:5582 and IPv6 loopback[::1]:5582. The former four-line-only parser refused this valid default layout. m1401 remains failed; its exit0 after forced disposal does not qualify a graceful shutdown.

The shared live/cold parser now accepts one positive integer PID header, one nonempty printable command header, and one or two complete unique FD/address pairs in either order. IPv4 is mandatory; one IPv6 loopback pair is optional. Numeric FD identity, canonical digits, exact port/address, bounded2048-byte input, terminatedLF records and ASCII/control rules are strict. IPv6-only, foreign PID, wildcard/remote addresses, duplicate FD/address, malformed/extra/partial records refuse before kill. No query, channel or runtime guard changed. ACK still cannot replace actual SDK0, Guardian0 and complete sync/capture/census/audit proof.

The unchanged18-role plan uses fresh m1501 / beta-rc01-sdk-dualstack07-first and m1502 / beta-rc01-sdk-dualstack07-second,180s/zero journal generations. m1401 is preserved as the27th closed historical root, bound to its exact49-file baseline. The first prerequisite remains genuine normally closed m1001 measurement-only; no failed SDK becomes a prior. Root alone may freeze/launch after independent QA and fresh original admission. Use the existing Root CLI and current plan identities; no10-minute run or automatic retry is authorized.

    PYTHONDONTWRITEBYTECODE=1 python3 -B planning/betarc01/active/test-dualstack07.py -q
    PYTHONDONTWRITEBYTECODE=1 python3 -B planning/betarc01/active/test-health-inherited.py -q
    PYTHONDONTWRITEBYTECODE=1 python3 -B planning/betarc01/active/test-release-plan-h13.py -q
    /usr/local/bin/node planning/betarc01/active/test-full-unused-h13.mjs
    PYTHONDONTWRITEBYTECODE=1 python3 -B planning/betarc01/active/prepare-source-gate.py --node /usr/local/bin/node

The45-method affected suite retains the prior shutdown/admission/C tests and adds actual m1401 byte replay, both pair orders, single IPv4,34 hostile variants through direct/live/cold boundaries, typed PID/input bounds and valid-listener ACK+SDK−6 refusal. Process control is mocked, so this does not certify a new SDK shutdown.17 socket/12 prior methods and19 Node scenarios are separate regressions. Preimages, diff and HOLD07 preserve prior source/evidence. No SDK/AP/native actors, candidate freeze, build/signature, dependency or environment changes by Builder.
