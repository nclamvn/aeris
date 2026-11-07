"""Apply the user's 32MiB amendment to mutable staging only, preserving preimages.

This is not a candidate selection or authorization to execute a campaign.
"""
from pathlib import Path
import hashlib
import json
import os
import tarfile

ROOT = Path(__file__).resolve().parents[2]
STAGE = ROOT / 'planning/betaandroid01/runtime/source/aeris_runtime'
EVIDENCE = ROOT / 'evidence/betasimrc01'


def canonical(v):
    return (json.dumps(v, sort_keys=True, separators=(',', ':')) + '\n').encode()


def write_new(path, raw):
    with path.open('xb') as f:
        f.write(raw)
        f.flush()
        os.fsync(f.fileno())


def main():
    EVIDENCE.mkdir(exist_ok=True)
    target = EVIDENCE / 'budget32-stage01.json'
    if target.exists():
        raise SystemExit('STAGING_RECEIPT_EXISTS_NO_REAPPLY')
    source = STAGE / 'candidate.py'
    policy_path = STAGE / 'assets/resource-policy.json'
    raw = source.read_bytes()
    old = b'MIB=2**20;CAP=24*MIB;'
    if raw.count(old) != 1:
        raise SystemExit('EXACT_MUTABLE_24_MIB_PREIMAGE_REQUIRED')
    policy = json.loads(policy_path.read_bytes())
    if policy['campaign']['newIsolatedAPKAndArchiveReserve'] != 24*2**20:
        raise SystemExit('EXACT_PREVIOUS_CAP_REQUIRED')
    preimages = {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
                 for p in (source, policy_path)}
    with tarfile.open(EVIDENCE / 'budget32-preimages.tar', 'x:') as out:
        for p in (source, policy_path):
            out.add(p, arcname=str(p.relative_to(ROOT)), recursive=False)
    authority = dict(format='aeris-user-budget-authorization', version=1,
                     source='EXPLICIT_USER_REPLY_CURRENT_CHAT_2026-11-07',
                     quote='Cho phép artifact 32 MiB, giữ các guard khác',
                     scope='NEW_BETA_SIM_RC01_MUTABLE_STAGE_AND_FUTURE_CANDIDATES_ONLY',
                     oldArtifactCapBytes=24*2**20, artifactCapBytes=32*2**20,
                     metadataCapBytes=100*2**20, oldCandidateBytesUnchanged=True,
                     otherGuardsUnchanged=True)
    auth_path = EVIDENCE / 'artifact32-authorization01.json'
    auth = canonical(authority)
    write_new(auth_path, auth)
    delta = 8*2**20
    policy['campaign']['newIsolatedAPKAndArchiveReserve'] += delta
    policy['campaign']['taskHardPeakBytes'] += delta
    for case in policy['cases'].values():
        b = case['budget']
        if b['categories']['newIsolatedAPKAndArchiveReserve'] != 24*2**20:
            raise SystemExit('CASE_POLICY_CAP_MISMATCH')
        b['categories']['newIsolatedAPKAndArchiveReserve'] += delta
        b['taskHardPeakBytes'] += delta
        b['requiredFreeBytes'] += delta
    policy['betaSimRC01Artifact32Amendment'] = dict(
        authorizationPath=str(auth_path.relative_to(ROOT)),
        authorizationSHA256=hashlib.sha256(auth).hexdigest(),
        oldArtifactCapBytes=24*2**20, artifactCapBytes=32*2**20,
        allRetainedPoolsCounted=True, allOtherGuardsUnchanged=True)
    changes = {source: raw.replace(old, b'MIB=2**20;CAP=32*MIB;', 1),
               policy_path: canonical(policy)}
    for p, data in changes.items():
        pending = p.with_name('.' + p.name + '.rc01-budget-pending')
        write_new(pending, data)
        os.replace(pending, p)
    receipt = dict(format='aeris-betasimrc01-budget-staging',
                   beforeSHA256=preimages,
                   afterSHA256={str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
                                for p in changes},
                   previousCandidatesEdited=False, ENDUREEdited=False,
                   runtimeActorsStarted=False, authorizationPath=str(auth_path.relative_to(ROOT)))
    write_new(target, canonical(receipt))
    print(json.dumps(receipt))


if __name__ == '__main__':
    main()
