"""Read-only, exact historical-gap classification. Never launches runtime actors.

The original checker still reports FAIL. This companion accepts no caller-supplied
report, skip option, execution token or replacement historical baseline.
"""
from pathlib import Path
import argparse
import datetime
import hashlib
import json
import os
import re
import selectors
import shutil
import stat
import subprocess
import sys
import time

# Bind the executing module to the source observed at import, including imports
# from a cached code object. Compilation here performs no execution or pyc write.
_IMPORTED_SOURCE = Path(__file__).read_bytes()
_IMPORTED_SOURCE_SHA256 = hashlib.sha256(_IMPORTED_SOURCE).hexdigest()
if compile(_IMPORTED_SOURCE, __file__, 'exec', dont_inherit=True,
           optimize=sys.flags.optimize) != sys._getframe().f_code:
    raise RuntimeError('G3_SPLIT_LOADED_MODULE_DIFFERS_FROM_SOURCE')

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
POLICY = HERE / 'policy.json'
EVIDENCE = ROOT / 'evidence/betasim-g3-gate'
LIMIT = 2 * 2**20
TARGET = 'research/gcs34/__pycache__/capture.cpython-314.pyc'
ORIGINAL = 'b237c2d8bb63f12e8e87f5845e735ddf1df350d2ee581cae2fe470f1ef8c90ed'
REPORT_KEYS = {'format','protectedPaths','contentMatched','contentMatchedThroughExistingSymlink',
 'missing','different','unexpectedDifferent','explicitLinkTargets','wrongLinkTargets',
 'manifestErrors','candidateManifests','candidateReferences','candidateIssues','candidateScope',
 'status','protectedTargetWrites','candidateWrites','ENDUREHistoryRewritten',
 'continuousPathPresenceClaim','AndroidStarted'}
POLICY_KEYS = {'format','version','executionAuthority','disposition','target','originalSHA256',
 'checker','registry','anchors','protectedManifestSHA256','frozenMaps',
 'allowedPreexistingDifferences','protectedPaths','explicitLinkTargets','matchedSymlinkCount',
 'baselineCandidateManifests','baselineCandidateReferences','heldCandidateManifest',
 'heldCandidateSHA256','interpreterSHA256','gateSourceSHA256'}


def need(value, name):
    if not value:
        raise ValueError('G3_SPLIT_' + name)


def unique(pairs):
    out = {}
    for key, value in pairs:
        need(key not in out, 'DUPLICATE_JSON_KEY')
        out[key] = value
    return out


def decode(raw):
    return json.loads(raw, object_pairs_hook=unique)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def regular(path):
    path = Path(path)
    need(not any(p.is_symlink() for p in [path, *path.parents]), 'ANCHOR_ALIAS')
    need(stat.S_ISREG(path.lstat().st_mode), 'ANCHOR_NOT_REGULAR')
    return path


def digest(path):
    path = regular(path)
    before = path.stat()
    h = hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda: f.read(2**20), b''):
            h.update(b)
    after = path.stat()
    fields = lambda s: (s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
    need(fields(before) == fields(after), 'ANCHOR_CHANGED_DURING_READ')
    return h.hexdigest()


def source_identity():
    value = {'gateSHA256':digest(Path(__file__)), 'policySHA256':digest(POLICY)}
    need(value['gateSHA256'] == _IMPORTED_SOURCE_SHA256, 'LOADED_GATE_SOURCE_DRIFT')
    return value


def require_same_source(value):
    need(source_identity() == value, 'GATE_OR_POLICY_CHANGED_DURING_CHECK')


def policy():
    value = decode(regular(POLICY).read_bytes())
    need(type(value) is dict and set(value) == POLICY_KEYS and
         value['format'] == 'aeris-g3-exact-historical-gap-disposition' and
         type(value['version']) is int and value['version'] == 1,
         'POLICY_SCHEMA')
    need(value['target'] == TARGET and value['originalSHA256'] == ORIGINAL, 'EXACT_DISPOSITION')
    need(value['executionAuthority'] is False and
         value['disposition'] == 'HISTORICAL_DERIVED_CACHE_MISSING_UNRESOLVED', 'POLICY_NOT_AUTHORITY')
    need(value['gateSourceSHA256'] == digest(Path(__file__)), 'GATE_SOURCE_DRIFT')
    return value


def anchors(value):
    for name, expected in value['anchors'].items():
        need(not Path(name).is_absolute() and '..' not in Path(name).parts, 'ANCHOR_PATH')
        need(digest(ROOT/name) == expected, 'ANCHOR_DRIFT:' + name)
    for map_name, key in value['frozenMaps']:
        for name, expected in decode((ROOT/map_name).read_bytes())[key].items():
            need(digest(ROOT/name) == expected, 'FROZEN_SOURCE_DRIFT:' + name)
    bases = decode((ROOT/value['registry']).read_bytes())
    need(bases == value['protectedManifestSHA256'], 'MANIFEST_MEMBERSHIP_DRIFT')
    expected = {}
    for name, h in bases.items():
        need(digest(ROOT/name) == h, 'MANIFEST_DRIFT:' + name)
        for n, row in decode((ROOT/name).read_bytes()).get('files', {}).items():
            h = row if type(row) is str else row['sha256']
            need(n not in expected or expected[n] == h, 'PROTECTED_CONFLICT')
            expected[n] = h
    need(len(expected) == value['protectedPaths'] and expected.get(TARGET) == ORIGINAL,
         'EXACT_PROTECTED_UNION')
    prior = decode((ROOT/'evidence/betasim-g3-live/recheck-20261108/restore679-post/protected01.stdout').read_bytes())
    need(value['allowedPreexistingDifferences'] == prior['different'] and
         value['protectedPaths'] == prior['protectedPaths'] and
         value['explicitLinkTargets'] == prior['explicitLinkTargets'] and
         value['matchedSymlinkCount'] == prior['contentMatchedThroughExistingSymlink'] and
         value['baselineCandidateManifests'] == prior['candidateManifests'] and
         value['baselineCandidateReferences'] == prior['candidateReferences'], 'DISPOSITION_BASELINE_CHANGED')
    # A directory or broken symlink is not an approved absent original.
    need(not os.path.lexists(ROOT/TARGET), 'TARGET_NOT_LEXICALLY_ABSENT')


def classify(report, value, runtime):
    """Pure negative-test seam. CLI only calls it with fresh original capture."""
    need(type(report) is dict and set(report) == REPORT_KEYS, 'REPORT_SCHEMA')
    need(report['format'] == 'aeris-betasimrc01-historical-readonly-recheck', 'REPORT_FORMAT')
    need(value['target'] == TARGET and value['originalSHA256'] == ORIGINAL,
         'EXACT_DISPOSITION')
    need(report['status'] == 'FAIL' and report['missing'] == [TARGET], 'EXACT_MISSING_ONLY')
    for k in ('unexpectedDifferent','wrongLinkTargets','manifestErrors','candidateIssues'):
        need(report[k] == [], 'OTHER_INTEGRITY_FAILURE:' + k)
    need(report['different'] == value['allowedPreexistingDifferences'], 'PREEXISTING_DELTA')
    for k in ('protectedPaths','contentMatched','contentMatchedThroughExistingSymlink',
              'explicitLinkTargets','candidateManifests','candidateReferences'):
        need(type(report[k]) is int and report[k] >= 0, 'REPORT_TYPED_COUNT:' + k)
    need(report['protectedPaths'] == value['protectedPaths'] and
         report['contentMatched'] + len(report['missing']) + len(report['different']) == report['protectedPaths'],
         'COUNT_CONSERVATION')
    need(report['explicitLinkTargets'] == value['explicitLinkTargets'] and
         report['contentMatchedThroughExistingSymlink'] == value['matchedSymlinkCount'], 'LINK_COUNTS')
    need(report['candidateManifests'] == runtime['candidateManifests'] >= value['baselineCandidateManifests'] and
         report['candidateReferences'] == runtime['candidateReferences'] >= value['baselineCandidateReferences'],
         'CANDIDATE_SCOPE_COUNTS')
    need(report['candidateScope'] == 'EXACT_ELEVEN_CUMULATIVE_GUARDED_POOLS_PLUS_CONTENT_OBJECTS',
         'CANDIDATE_SCOPE')
    for k in ('protectedTargetWrites','candidateWrites','ENDUREHistoryRewritten','continuousPathPresenceClaim','AndroidStarted'):
        need(report[k] is False, 'REPORT_READONLY:' + k)
    need(runtime['anchorsVerifiedBeforeAndAfter'] is True and runtime['targetLexicallyAbsent'] is True,
         'CURRENT_ANCHORS_AND_ABSENCE')
    cap = runtime['capture']
    need(type(cap) is dict and set(cap) == {'freshOriginalSubprocess','exit','stderrBytes','complete',
         'startedHostNs','finishedHostNs','classifiedHostNs','originalCheckerSHA256','stdoutSHA256'}, 'CAPTURE_SCHEMA')
    need(cap['freshOriginalSubprocess'] is True and cap['complete'] is True and
         type(cap['exit']) is int and cap['exit'] == 0 and
         type(cap['stderrBytes']) is int and cap['stderrBytes'] == 0 and
         cap['originalCheckerSHA256'] == value['anchors'][value['checker']] and
         type(cap['stdoutSHA256']) is str and re.fullmatch('[0-9a-f]{64}',cap['stdoutSHA256']) is not None,
         'FRESH_COMPLETE_ORIGINAL_CAPTURE')
    need(all(type(cap[k]) is int for k in ('startedHostNs','finishedHostNs','classifiedHostNs')) and
         0 < cap['startedHostNs'] <= cap['finishedHostNs'] <= cap['classifiedHostNs'] and
         cap['finishedHostNs'] - cap['startedHostNs'] <= 300_000_000_000 and
         cap['classifiedHostNs'] - cap['finishedHostNs'] <= 30_000_000_000, 'STALE_OR_CLOCK_CAPTURE')
    need(runtime['sourceClosureVerified'] is True and runtime['runtimeResearchDependencies'] == [],
         'ACTUAL_RUNTIME_CLOSURE')
    need(runtime['heldCandidateIdentityVerified'] is True, 'BASE_CANDIDATE_IDENTITY')
    return {'historicalCompleteness':'INCOMPLETE_KNOWN_GAP',
            'historicalPreservationDelta':'STABLE_KNOWN_GAP_ONLY',
            'currentRuntimeSourceIntegrity':'PASS',
            'sourceIntegrityScope':'FROZEN_G3LIVE_BASE_ONLY_NOT_SELECTED_NEW_CANDIDATE',
            'selectedNewCandidateQualification':'NOT_CHECKED',
            'nativeProfileQualification':'NOT_CHECKED',
            'executionAdmission':'NOT_GRANTED_ALL_EXISTING_GATES_STILL_REQUIRED',
            'historicalEligibilityOnly':True, 'actorsAuthorized':False,
            'historicalOriginalCheckerStatus':report['status'],
            'targetRestored':False, 'guardsChanged':False, 'ENDUREHistoryRewritten':False}


def capture_checker(value):
    """Bounded simultaneous drains; no report-file input or error retry."""
    need(digest(Path(sys.executable).resolve()) == value['interpreterSHA256'], 'INTERPRETER_DRIFT')
    argv = [sys.executable, '-I', '-B', str(ROOT/value['checker'])]
    env = {k:v for k,v in os.environ.items() if k not in ('PYTHONPATH','PYTHONHOME')}
    start = time.monotonic_ns()
    process = subprocess.Popen(argv, cwd=ROOT, env=env, stdin=subprocess.DEVNULL,
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    selector = selectors.DefaultSelector()
    buffers = {'stdout':bytearray(), 'stderr':bytearray()}
    try:
        for label, stream in [('stdout',process.stdout),('stderr',process.stderr)]:
            os.set_blocking(stream.fileno(), False)
            selector.register(stream, selectors.EVENT_READ, label)
        while selector.get_map():
            need(time.monotonic_ns()-start < 300_000_000_000, 'CHECKER_TIMEOUT')
            for key, _ in selector.select(0.2):
                raw = os.read(key.fd, 65536)
                if not raw:
                    selector.unregister(key.fileobj)
                else:
                    buffers[key.data].extend(raw)
                    need(sum(map(len,buffers.values())) <= LIMIT//2, 'CHECKER_CAPTURE_BOUND')
        code = process.wait(timeout=2)
        return argv, buffers, {'freshOriginalSubprocess':True,'exit':code,
          'stderrBytes':len(buffers['stderr']),'complete':True,'startedHostNs':start,
          'finishedHostNs':time.monotonic_ns(),'classifiedHostNs':0,
          'originalCheckerSHA256':value['anchors'][value['checker']],
          'stdoutSHA256':sha(buffers['stdout'])}
    finally:
        selector.close()
        if process.poll() is None:
            process.kill()
            process.wait(timeout=5)
        process.stdout.close()
        process.stderr.close()


def runtime_proof(value):
    os.environ['AERIS_REPOSITORY_ROOT'] = str(ROOT)
    sys.path[:0] = [str(ROOT/'planning/betasimrc02/g3live/runtime/source'),str(ROOT)]
    from aeris_runtime.pipeline_contract import require_closed_contract
    from aeris_runtime.product_inputs import validate
    from aeris_runtime.candidate import artifact_roots
    proof = require_closed_contract()
    graph = validate()
    references = manifests = 0
    forbidden = {TARGET,'research/gcs34/capture.py'}
    deps = sorted(forbidden & (set(graph['pins']) | set(graph['readInputs'])))
    for root in artifact_roots(ROOT/'evidence/nativejournal17/candidates'):
        for p in sorted(root.glob('*/candidate.json')):
            m = decode(regular(p).read_bytes())
            need(sha(json.dumps(m,sort_keys=True,separators=(',',':')).encode()) == p.parent.name,
                 'CANDIDATE_IDENTITY')
            manifests += 1
            references += len(m['sourceSHA256'])+len(m['retainedObjects'])+len(m.get('externalFrozenSHA256',{}))
            deps += sorted(forbidden & (set(m['sourceSHA256']) | set(m['retainedObjects']) |
                      set(m.get('externalFrozenSHA256',{})) | set(m.get('productInputClosure',{}).get('pins',{})) |
                      set(m.get('native',{}).get('sourcePins',{}))))
        references += sum(p.is_file() for p in (root/'objects').glob('*'))
    held = ROOT/value['heldCandidateManifest']
    m = decode(regular(held).read_bytes())
    need(sha(json.dumps(m,sort_keys=True,separators=(',',':')).encode()) == value['heldCandidateSHA256'],
         'HELD_CANDIDATE_IDENTITY')
    need(m['label'] == 'betasim-rc02-code-mock-hold', 'HELD_CANDIDATE_LABEL')
    return {'sourceClosureVerified':True, 'sourceContract':proof,
       'runtimeResearchDependencies':sorted(set(deps)), 'heldCandidateIdentityVerified':True,
       'heldCandidateSHA256':value['heldCandidateSHA256'],'heldCandidateExecutionHold':True,
       'candidateManifests':manifests,'candidateReferences':references,
       'targetLexicallyAbsent':not os.path.lexists(ROOT/TARGET)}


def write_new(path, raw):
    need(shutil.disk_usage(ROOT).free-len(raw) >= 10*2**30, 'DISK_FLOOR')
    total = sum(p.lstat().st_blocks*512 for p in EVIDENCE.rglob('*') if p.is_file())
    need(total + ((len(raw)+4095)//4096)*4096 <= LIMIT, 'CUMULATIVE_GATE_DIAGNOSTIC_BOUND')
    with path.open('xb') as f:
        f.write(raw); f.flush(); os.fsync(f.fileno())
    fd = os.open(path.parent, os.O_RDONLY|os.O_DIRECTORY)
    try: os.fsync(fd)
    finally: os.close(fd)


def inspect():
    identity = source_identity()
    value = policy()
    require_same_source(identity)
    anchors(value)
    EVIDENCE.mkdir(exist_ok=True)
    need(not any(p.is_symlink() for p in [EVIDENCE,*EVIDENCE.parents]), 'EVIDENCE_ALIAS')
    root = EVIDENCE/('check-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'))
    root.mkdir()
    try:
        argv, buffers, cap = capture_checker(value)
        write_new(root/'original-checker.stdout', buffers['stdout'])
        write_new(root/'original-checker.stderr', buffers['stderr'])
        report = decode(buffers['stdout'])
        runtime = runtime_proof(value)
        anchors(value)
        require_same_source(identity)
        runtime['anchorsVerifiedBeforeAndAfter'] = True
        cap['classifiedHostNs'] = time.monotonic_ns()
        runtime['capture'] = cap
        result = classify(report,value,runtime)
        require_same_source(identity)
        result.update(format='aeris-g3-separated-history-runtime-check',version=1,
          policySHA256=identity['policySHA256'],gateSourceSHA256=identity['gateSHA256'],
          originalCheckerArgv=argv,runtime=runtime,rawOriginalReportSHA256=sha(buffers['stdout']))
        write_new(root/'result.json', (json.dumps(result,indent=2)+'\n').encode())
        require_same_source(identity)
        return root, result
    except Exception as error:
        result = {'format':'aeris-g3-separated-history-runtime-check','status':'REFUSED',
          'failure':type(error).__name__+':'+str(error),'actorsAuthorized':False,
          'executionAdmission':'NOT_GRANTED','guardsChanged':False}
        write_new(root/'failure.json',(json.dumps(result,indent=2)+'\n').encode())
        raise


if __name__ == '__main__':
    argparse.ArgumentParser(description=__doc__,allow_abbrev=False).parse_args()
    root,result = inspect()
    print(json.dumps({'format':'aeris-g3-separated-history-runtime-check-summary','version':1,
      'report':str((root/'result.json').relative_to(ROOT)),
      'reportSHA256':digest(root/'result.json'),
      **{k:result[k] for k in ('historicalCompleteness','historicalPreservationDelta',
            'currentRuntimeSourceIntegrity','executionAdmission','actorsAuthorized',
            'historicalEligibilityOnly','historicalOriginalCheckerStatus')}}))
