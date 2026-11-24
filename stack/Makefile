# AERIS trunk checks (ADR-115, ADR-116). Run from stack/: make check
PY ?= python3
.PHONY: check provenance syntax imports test golden kernel
check: provenance syntax imports test
	@echo "make check: PASS"
provenance:
	@$(PY) -B tools/build_stack.py --check
syntax:
	@$(PY) -B -c "import os,sys;b=[p for r,d,f in os.walk('runtime') for p in [os.path.join(r,x) for x in f if x.endswith('.py')] if compile(open(p,'rb').read(),p,'exec') is None];print('python syntax ok')"
	@for f in $$(find runtime tests -name '*.mjs'); do node --check "$$f" || exit 1; done; echo "node syntax ok"
imports: kernel
	@$(PY) -B tools/import_gate.py
test: kernel
	@cd tests && $(PY) -B -m unittest test_fast_lane test_golden_mavlink
golden:
	@node tests/golden/make_frames.mjs tests/golden/mavlink-frames.json
# Local build of the physics kernel for the current interpreter; never committed (see .gitignore).
kernel:
	@K=runtime/pilot/betaintegrated01/runtime/_sim32_kernel$$($(PY)-config --extension-suffix 2>/dev/null); \
	if [ -n "$$K" ] && [ ! -f "$$K" ]; then \
	  cc -O2 -fno-fast-math -ffp-contract=off -shared -fPIC $$($(PY)-config --includes) sim/kernel/kernel.c -o "$$K" -lm $$($(PY) -c 'import sys;print("-undefined dynamic_lookup" if sys.platform=="darwin" else "")') && echo "built $$K"; fi
