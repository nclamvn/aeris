"""Fresh historical check in an isolated child, with no old diagnostic writer.
The original source/checker/classifier remain immutable; only inspection's disk
writer is replaced by the new cumulative source-bounded diagnostic publisher.
"""
from pathlib import Path
import base64, gzip, hashlib, json, os, re, runpy, selectors, subprocess, sys, time, zlib
ROOT = Path(__file__).resolve().parents[3]
GATE = 'planning/betasimrc02/g3gate/gate.py'
POLICY = 'planning/betasimrc02/g3gate/policy.json'
MAX_CAPTURE = 3 * 2 ** 20
_IMPORTED_SOURCE = Path(__file__).read_bytes()
if compile(_IMPORTED_SOURCE, __file__, 'exec', dont_inherit=True, optimize=sys.flags.optimize) != sys._getframe().f_code:
    raise RuntimeError('LIFE_HISTORY_LOADED_SOURCE_DRIFT')

def need(v, n):
    if not v:
        raise ValueError('LIFE_HISTORY_' + n)

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def decode(raw):

    def pairs(items):
        out = {}
        for k, v in items:
            need(k not in out, 'DUPLICATE_KEY')
            out[k] = v
        return out
    return json.loads(raw, object_pairs_hook=pairs)

def child():
    need(not any((n == 'aeris_runtime' or n.startswith('aeris_runtime.') for n in sys.modules)), 'CLEAN_CHILD_RUNTIME')
    g = runpy.run_path(str(ROOT / GATE), run_name='aeris_g3drain_original_readonly_gate')
    identity = g['source_identity']()
    value = g['policy']()
    g['require_same_source'](identity)
    g['anchors'](value)
    argv, buffers, capture = g['capture_checker'](value)
    report = g['decode'](buffers['stdout'])
    runtime = g['runtime_proof'](value)
    g['anchors'](value)
    g['require_same_source'](identity)
    runtime['anchorsVerifiedBeforeAndAfter'] = True
    capture['classifiedHostNs'] = time.monotonic_ns()
    runtime['capture'] = capture
    result = g['classify'](report, value, runtime)
    g['require_same_source'](identity)
    oldroot = (ROOT / 'planning/betasimrc02/g3live/runtime/source/aeris_runtime').resolve()
    origins = {}
    for name, module in tuple(sys.modules.items()):
        if name == 'aeris_runtime' or name.startswith('aeris_runtime.'):
            path = Path(module.__file__).resolve()
            need(path.is_relative_to(oldroot) and path.is_file(), 'OLD_RUNTIME_ORIGIN')
            origins[name] = {'path': str(path.relative_to(ROOT)), 'sha256': sha(path.read_bytes())}
    need(bool(origins), 'OLD_RUNTIME_ORIGINS_REQUIRED')
    result['readonlyAdapter'] = {'cleanRuntimeBeforeProof': True, 'oldRuntimeOrigins': origins, 'adapterSHA256': sha(Path(__file__).read_bytes())}
    result.update(format='aeris-g3-separated-history-runtime-check', version=1, policySHA256=identity['policySHA256'], gateSourceSHA256=identity['gateSHA256'], originalCheckerArgv=argv, runtime=runtime, rawOriginalReportSHA256=sha(buffers['stdout']))
    return {'format': 'aeris-g3drain-fresh-history-child', 'version': 1, 'pid': os.getpid(), 'result': result, 'originalStdoutBase64': base64.b64encode(buffers['stdout']).decode('ascii'), 'originalStderrBase64': base64.b64encode(buffers['stderr']).decode('ascii')}

def _run(graph, trace, role_name, *, publish=True):
    from . import lifecycle
    helper_names = ('planning/betasimrc02/runtime-unified/history.py', 'planning/betasimrc02/runtime-unified/lifecycle.py')
    for name in helper_names:
        path = ROOT / name
        need(not any((q.is_symlink() for q in [path, *path.parents])) and path.is_file() and (graph['pins'].get(name) == sha(path.read_bytes())), 'HELD_NEW_HELPER_SOURCE')
    lifecycle.closed_writers()
    for name in (GATE, POLICY):
        p = ROOT / name
        need(not any((q.is_symlink() for q in [p, *p.parents])) and p.is_file() and (graph['pins'].get(name) == sha(p.read_bytes())), 'HELD_ORIGINAL_SOURCE')
    env = {k: v for k, v in os.environ.items() if k not in ('PYTHONPATH', 'PYTHONHOME', 'AERIS_CANDIDATE_DIR', 'AERIS_CANDIDATE_SHA256')}
    env['PYTHONDONTWRITEBYTECODE'] = '1'
    start = time.monotonic_ns()
    from .history_phase import session
    if publish:
        need(session().phase == 'IN_HISTORY' and session().role == role_name, 'ONE_PRIVATE_HISTORY_PHASE')
    p = subprocess.Popen([sys.executable, '-I', '-B', str(Path(__file__).with_name('entry.py')), '--mode', 'history-readonly', '--history-source-sha', sha(Path(__file__).read_bytes())], cwd=ROOT, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if publish:
        session().child_started(p.pid)
    buffers = {'stdout': bytearray(), 'stderr': bytearray()}
    trace.update(buffers=buffers, pid=p.pid, observed={'stdout': 0, 'stderr': 0}, digests={'stdout': hashlib.sha256(), 'stderr': hashlib.sha256()})
    selector = selectors.DefaultSelector()
    try:
        for label, stream in [('stdout', p.stdout), ('stderr', p.stderr)]:
            os.set_blocking(stream.fileno(), False)
            selector.register(stream, selectors.EVENT_READ, label)
        while selector.get_map():
            need(time.monotonic_ns() - start < 360000000000, 'CHILD_TIMEOUT')
            for key, _ in selector.select(0.2):
                raw = os.read(key.fd, 8192)
                if not raw:
                    selector.unregister(key.fileobj)
                else:
                    trace['observed'][key.data] += len(raw)
                    trace['digests'][key.data].update(raw)
                    buffers[key.data].extend(raw)
                    need(len(buffers[key.data]) <= (MAX_CAPTURE if key.data == 'stdout' else 8192), 'CHILD_CAPTURE_BOUND')
        code = p.wait(timeout=2)
        trace['exit'] = code
    finally:
        primary = sys.exc_info()[1]
        operations = [('selector-close', selector.close)]
        if p.poll() is None:
            operations += [('child-kill', p.kill), ('child-wait', lambda: p.wait(timeout=5))]
        operations += [('stdout-close', p.stdout.close), ('stderr-close', p.stderr.close)]
        for name, operation in operations:
            try:
                operation()
            except BaseException as secondary:
                if primary is None:
                    primary = secondary
                else:
                    primary.add_note(name + ':' + type(secondary).__name__ + ':' + str(secondary)[:128])
        if sys.exc_info()[1] is None and primary is not None:
            raise primary
    end = time.monotonic_ns()
    if code != 0 or buffers['stderr']:
        raise ValueError('LIFE_HISTORY_FRESH_CHILD_FAILED:' + str(code))
    body = decode(buffers['stdout'])
    need(set(body) == {'format', 'version', 'pid', 'result', 'originalStdoutBase64', 'originalStderrBase64'} and body['format'] == 'aeris-g3drain-fresh-history-child' and (type(body['version']) is int) and (body['version'] == 1) and (type(body['pid']) is int) and (body['pid'] == p.pid), 'FRESH_CHILD_IDENTITY')
    raw = base64.b64decode(body['originalStdoutBase64'], validate=True)
    stderr = base64.b64decode(body['originalStderrBase64'], validate=True)
    result = body['result']
    original = decode(raw)
    need(len(raw) + len(stderr) <= 2 ** 20 and (not stderr), 'ORIGINAL_CAPTURE_BOUND')
    need(original.get('status') == 'FAIL' and original.get('missing') == ['research/gcs34/__pycache__/capture.cpython-314.pyc'], 'ORIGINAL_KNOWN_GAP')
    expected = {'format': 'aeris-g3-separated-history-runtime-check', 'version': 1, 'historicalCompleteness': 'INCOMPLETE_KNOWN_GAP', 'historicalPreservationDelta': 'STABLE_KNOWN_GAP_ONLY', 'currentRuntimeSourceIntegrity': 'PASS', 'historicalEligibilityOnly': True, 'actorsAuthorized': False, 'historicalOriginalCheckerStatus': 'FAIL', 'executionAdmission': 'NOT_GRANTED_ALL_EXISTING_GATES_STILL_REQUIRED', 'targetRestored': False, 'guardsChanged': False, 'ENDUREHistoryRewritten': False}
    for k, v in expected.items():
        need(type(result.get(k)) is type(v) and result[k] == v, 'RESULT_' + k)
    cap = result.get('runtime', {}).get('capture', {})
    need(cap.get('freshOriginalSubprocess') is True and cap.get('complete') is True and (cap.get('exit') == 0) and (type(cap.get('exit')) is int) and (cap.get('stderrBytes') == 0) and (cap.get('stdoutSHA256') == sha(raw)) and (result.get('rawOriginalReportSHA256') == sha(raw)), 'FRESH_RAW_CAPTURE_JOIN')
    need(all((type(cap.get(k)) is int for k in ('startedHostNs', 'finishedHostNs', 'classifiedHostNs'))) and start <= cap['startedHostNs'] <= cap['finishedHostNs'] <= cap['classifiedHostNs'] <= end, 'FRESH_CAPTURE_CLOCKS')
    for name, key in ((GATE, 'gateSourceSHA256'), (POLICY, 'policySHA256')):
        need(result.get(key) == graph['pins'][name] == sha((ROOT / name).read_bytes()), 'ORIGINAL_SOURCE_POSTCHECK')
    adapter = result.get('readonlyAdapter', {})
    need(adapter.get('adapterSHA256') == graph['pins'][helper_names[0]] and adapter.get('cleanRuntimeBeforeProof') is True and (type(adapter.get('oldRuntimeOrigins')) is dict) and adapter['oldRuntimeOrigins'], 'ACTUAL_OLD_RUNTIME_ORIGINS')
    for name, row in adapter['oldRuntimeOrigins'].items():
        need((name == 'aeris_runtime' or name.startswith('aeris_runtime.')) and row['path'].startswith('planning/betasimrc02/g3live/runtime/source/aeris_runtime/') and (sha((ROOT / row['path']).read_bytes()) == row['sha256']), 'OLD_RUNTIME_SOURCE_JOIN')
    for name in helper_names:
        need(graph['pins'][name] == sha((ROOT / name).read_bytes()), 'NEW_HELPER_SOURCE_POSTCHECK')
    lifecycle.closed_writers()
    packed = encode_success_bundle(result, raw, stderr)
    trace['validatedSuccessBundle'] = packed
    if publish is False:
        return {'format': 'aeris-unified13-fresh-history-nonpublishing-rehearsal', 'version': 1, 'result': result, 'originalStdout': raw, 'originalStderr': stderr, 'logicalBundle': gzip.decompress(packed), 'standaloneCompressedBytes': len(packed), 'actorsAuthorized': False, 'diagnosticPublished': False}
    from .administrative import history_append
    ref = history_append(role_name, gzip.decompress(packed))
    reference = {'format': 'aeris-unified13-fresh-history-reference', 'version': 1, 'logicalMember': ref, 'historicalEligibilityOnly': True, 'actorsAuthorized': False}
    checked, out_original, err_original = read_success_reference(reference)
    need(checked == result and out_original == raw and (err_original == stderr), 'PUBLISHED_SUCCESS_LOSSLESS_ROUNDTRIP')
    if publish:
        session().history_success(reference, {'pid': p.pid, 'exit': code, 'streamsEOF': not selector.get_map(), 'pipesClosed': p.stdout.closed and p.stderr.closed, 'selectorClosed': True, 'originalReplayVerified': True})
    return reference
SUCCESS_BUNDLE_MAX = 4096
BUNDLE_JSON_MAX = 131072

def decode_success_bundle(raw):
    need(type(raw) is bytes and 0 < len(raw) <= SUCCESS_BUNDLE_MAX, 'SUCCESS_BUNDLE_COMPRESSED_BOUND')
    decoder = zlib.decompressobj(16 + zlib.MAX_WBITS)
    plain = decoder.decompress(raw, BUNDLE_JSON_MAX + 1)
    need(len(plain) <= BUNDLE_JSON_MAX and decoder.eof and (not decoder.unconsumed_tail) and (not decoder.unused_data), 'SUCCESS_BUNDLE_DECOMPRESS_BOUND_OR_TRAILING')
    value = decode(plain)
    need(type(value) is dict and set(value) == {'format', 'version', 'result', 'stdout', 'stderr'} and (value['format'] == 'aeris-history-original-lossless-bundle') and (type(value['version']) is int) and (value['version'] == 1) and (type(value['result']) is dict), 'SUCCESS_BUNDLE_SCHEMA')
    outputs = {}
    for key in ('stdout', 'stderr'):
        row = value[key]
        need(type(row) is dict and set(row) == {'base64', 'bytes', 'sha256'} and (type(row['bytes']) is int) and (0 <= row['bytes'] <= 2 ** 20), 'SUCCESS_ORIGINAL_SCHEMA')
        body = base64.b64decode(row['base64'], validate=True)
        need(base64.b64encode(body).decode('ascii') == row['base64'] and len(body) == row['bytes'] and (sha(body) == row['sha256']), 'SUCCESS_ORIGINAL_SHA_OR_LENGTH')
        outputs[key] = body
    need(not outputs['stderr'] and value['result'].get('rawOriginalReportSHA256') == sha(outputs['stdout']), 'SUCCESS_VALIDATED_RESULT_RAW_JOIN')
    return (value['result'], outputs['stdout'], outputs['stderr'])

def encode_success_bundle(result, stdout, stderr):
    value = {'format': 'aeris-history-original-lossless-bundle', 'version': 1, 'result': result}
    for key, raw in (('stdout', stdout), ('stderr', stderr)):
        need(type(raw) is bytes, 'SUCCESS_ORIGINAL_BYTES')
        value[key] = {'base64': base64.b64encode(raw).decode('ascii'), 'bytes': len(raw), 'sha256': sha(raw)}
    plain = (json.dumps(value, sort_keys=True, separators=(',', ':')) + '\n').encode()
    need(len(plain) <= BUNDLE_JSON_MAX, 'SUCCESS_BUNDLE_UNCOMPRESSED_BOUND')
    packed = gzip.compress(plain, mtime=0)
    result_again, out_again, err_again = decode_success_bundle(packed)
    need(result_again == result and out_again == stdout and (err_again == stderr), 'SUCCESS_BUNDLE_LOSSLESS_ROUNDTRIP')
    return packed

def read_success_reference(reference):
    from .administrative import read
    need(type(reference) is dict and set(reference) == {'format', 'version', 'logicalMember', 'historicalEligibilityOnly', 'actorsAuthorized'} and (reference['format'] == 'aeris-unified13-fresh-history-reference') and (type(reference['version']) is int) and (reference['version'] == 1) and (reference['historicalEligibilityOnly'] is True) and (reference['actorsAuthorized'] is False), 'SUCCESS_REFERENCE_SCHEMA')
    ref = reference['logicalMember']
    need(ref.get('kind') == 'history', 'EXPLICIT_HISTORY_MEMBER')
    plain = read(ref)
    return decode_success_bundle(gzip.compress(plain, mtime=0))

def rehearse(graph, role_name='fresh-install'):
    trace = {}
    return _run(graph, trace, role_name, publish=False)

def run(graph, role_name):
    from .history_phase import session
    session().begin_history(role_name)
    trace = {}
    try:
        return _run(graph, trace, role_name)
    except BaseException as primary:
        from .history_phase import session
        scope = session()
        if scope.phase not in ('PRE_HISTORY', 'IN_HISTORY', 'HISTORY_CLOSED') or getattr(scope, 'failure_capture_claimed', False):
            raise
        scope.failure_capture_claimed = True
        scope.history_failed()
        from . import lifecycle
        buffers = trace.get('buffers', {})
        observed = trace.get('observed', {})
        digests = trace.get('digests', {})
        prefixes = {name: bytes(buffers.get(name, b''))[:maximum] for name, maximum in [('stdout', 16384), ('stderr', 4096)]}
        summary = {'format': 'aeris-g3drain-history-failure-capture', 'version': 1, 'primaryFailure': type(primary).__name__ + ':' + str(primary)[:768], 'cleanupNotes': [str(x)[:192] for x in getattr(primary, '__notes__', [])][:8], 'childPID': trace.get('pid'), 'childExit': trace.get('exit'), 'captureComplete': False, 'acceptance': False, 'streams': {name: {'observedBytes': observed.get(name, 0), 'observedPrefixSHA256': digests[name].hexdigest() if name in digests else sha(b''), 'retainedPrefixBytes': len(raw), 'retainedPrefixSHA256': sha(raw), 'captureComplete': False} for name, raw in prefixes.items()}}
        raw = (json.dumps(summary, sort_keys=True, separators=(',', ':')) + '\n').encode()
        try:
            files = {'stdout.prefix': prefixes['stdout'], 'stderr.prefix': prefixes['stderr'], 'failure.json': raw}
            if 'validatedSuccessBundle' in trace:
                need(len(trace['validatedSuccessBundle']) <= 4096, 'ORIGINAL_FAILED_SUCCESS_BUNDLE_BOUND')
                files['validated-original.bundle.gz'] = trace['validatedSuccessBundle']
            lifecycle.publish('history-failed-' + str(time.monotonic_ns()), files)
        except BaseException as secondary:
            primary.add_note('FAILURE_CAPTURE_SECONDARY:' + type(secondary).__name__ + ':' + str(secondary)[:192])
        raise
if __name__ == '__main__':
    need(sys.argv[1:] == ['--child'], 'FIXED_CHILD_ONLY')
    print(json.dumps(child(), sort_keys=True, separators=(',', ':')))
