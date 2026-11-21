"""Read-only resource screen for the fresh-install beta workstream."""

import json
import os
from pathlib import Path
import shutil
import sys


def main():
    repo = Path(__file__).resolve().parents[2]
    sys.path.insert(0, str(Path(__file__).resolve().with_name("fresh-registry17")))
    from admission import assess_resources
    # Use the last accepted G1 policy as the comparison floor. A future
    # candidate must still run its own full admission with its actual profile.
    baseline = "418e0c1edd044433e8fc63f6d2bd64b22bcfc423740fdeeeefed52e353a27110"
    candidate = repo / "evidence/nativejournal17/candidates" / baseline
    os.environ.update(
        AERIS_REPOSITORY_ROOT=str(repo),
        AERIS_CANDIDATE_DIR=str(candidate),
        AERIS_CANDIDATE_SHA256=baseline,
    )
    sys.path[:0] = [str(candidate / "source"), str(repo)]

    from aeris_runtime.candidate import CAP, allocated_artifact_union, load
    from aeris_runtime.monitor import host_power
    from aeris_runtime.policy import case_budget

    load(candidate, baseline)
    free = shutil.disk_usage(repo).free
    artifacts = allocated_artifact_union(candidate.parent)
    power = host_power()
    short = case_budget(free, maximum_seconds=180)
    integrated = case_budget(free, maximum_seconds=760)
    fresh = assess_resources(short, artifacts, power)
    blockers = fresh["blockers"]
    print(json.dumps({
        "status": "RESOURCE_BLOCKED" if blockers else "FRESH_RESOURCE_SCREEN_OK",
        "scope": "REFERENCE_BUDGET_AND_FRESH_RESERVES_NOT_RUNTIME_ADMISSION",
        "referenceCandidate": baseline,
        "actualFreeBytes": free,
        "shortRequiredFreeBytes": short["requiredFreeBytes"],
        "integratedRequiredFreeBytes": integrated["requiredFreeBytes"],
        "sharedArtifactBytes": artifacts,
        "referenceArtifactCapBytes": CAP,
        "power": power,
        **fresh,
    }, indent=2))
    return 2 if blockers else 0


if __name__ == "__main__":
    raise SystemExit(main())
