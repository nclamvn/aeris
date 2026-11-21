"""Source-fenced completed diagnostics and one new physical-byte envelope.
No old evidence is deleted, discounted, archived or made execution authority.
"""
from pathlib import Path
from contextlib import contextmanager
import fcntl, hashlib, json, os, re, shutil, stat, subprocess, time, sys
ROOT = Path(__file__).resolve().parents[3]
ENVELOPE_ROOT = ROOT / 'evidence/betasim-g3-life'
EVIDENCE = ENVELOPE_ROOT / 'runtime-loader16'
LIMIT = 1152 * 1024
BLOCK = 4096
SEAL = 'evidence/betasim-g3-life/closed-diagnostics01.json'
SEAL_SHA = '7808a1047caa0ea07da5028253c35d5375f840792d6ee5b82a601e7a7a3b9330'
CLOSED = {'evidence/betasim-g3-gate': 2 * 2 ** 20, 'evidence/betasim-g3-reader': 2 ** 20}
_IMPORTED_SOURCE = Path(__file__).read_bytes()
if compile(_IMPORTED_SOURCE, __file__, 'exec', dont_inherit=True, optimize=sys.flags.optimize) != sys._getframe().f_code:
    raise RuntimeError('LIFE_LIFECYCLE_LOADED_SOURCE_DRIFT')
OLD_CLI = ('planning/betasimrc02/g3gate/gate.py', 'planning/betasimrc02/g3reader/root.py', 'planning/betasimrc02/g3reader/fresh.py', 'planning/betasimrc02/g3merge/root.py', 'planning/betasimrc02/g3merge/fresh.py')

def need(v, n):
    if not v:
        raise ValueError('G3LIFE_LIFECYCLE_' + n)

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

def regular(p):
    need(not any((x.is_symlink() for x in [p, *p.parents])) and p.is_file(), 'REGULAR_NO_ALIAS')
    return p

def physical(root):
    need(not any((q.is_symlink() for q in [root, *root.parents])) and root.is_dir(), 'DIAGNOSTIC_ROOT')
    total = 0
    seen = set()
    for p in root.rglob('*'):
        st = p.lstat()
        need(not stat.S_ISLNK(st.st_mode), 'DIAGNOSTIC_ALIAS')
        need(stat.S_ISDIR(st.st_mode) or stat.S_ISREG(st.st_mode), 'DIAGNOSTIC_MEMBER_TYPE')
        if stat.S_ISREG(st.st_mode):
            need(st.st_nlink == 1, 'DIAGNOSTIC_NO_HARDLINK')
            key = (st.st_dev, st.st_ino)
            if key not in seen:
                seen.add(key)
                total += st.st_blocks * 512
    return total

def closed_writers():
    raw = regular(ROOT / SEAL).read_bytes()
    need(len(raw) <= 32768 and sha(raw) == SEAL_SHA, 'SOURCE_HELD_CLOSED_SEAL')
    v = decode(raw)
    need(v['format'] == 'aeris-g3life-closed-diagnostic-writers' and type(v['version']) is int and (v['version'] == 1) and (v['scope'] == 'SOURCE_FENCED_COMPLETED_DIAGNOSTIC_WRITERS_ONLY') and (type(v['futureBytes']) is int) and (v['futureBytes'] == 0) and (set(v['roots']) == set(CLOSED)), 'CLOSED_SEAL_SCHEMA')
    obs = v['observation']
    need(obs['activeOriginalSourceProcesses'] == [] and obs['allActualBytesRemainCurrentMetadata'] is True and (obs['oldFailedEscrowRefundAuthorized'] is False) and (obs['oldLocalLedgerClaimedClosed'] is False), 'NO_OLD_ESCROW_REFUND')
    entry = v['entryBaselineRef']
    need(sha(regular(ROOT / entry['path']).read_bytes()) == entry['sha256'], 'ENTRY_BASELINE_SHA')
    result = []
    pids = set()
    for name, maximum in CLOSED.items():
        row = v['roots'][name]
        need(row['capBytes'] == maximum and type(row['files']) is dict and row['files'], 'ORIGINAL_HARD_CAP')
        root = ROOT / name
        actual = {}
        for p in root.rglob('*'):
            st = p.lstat()
            need(not stat.S_ISLNK(st.st_mode) and (stat.S_ISREG(st.st_mode) or stat.S_ISDIR(st.st_mode)), 'CLOSED_MEMBER_TYPE')
            if stat.S_ISREG(st.st_mode):
                actual[str(p.relative_to(ROOT))] = sha(regular(p).read_bytes())
        need(actual == row['files'], 'CLOSED_MEMBERSHIP_OR_SHA_DRIFT:' + name)
        amount = physical(root)
        need(amount <= maximum, 'ORIGINAL_DIAGNOSTIC_CAP')
        for ref in row['producerClosureRefs']:
            need(sha(regular(ROOT / ref['path']).read_bytes()) == ref['sha256'], 'PRODUCER_CLOSURE_ORIGINAL')
        need(type(row['producerPIDs']) is list and row['producerPIDs'], 'PRODUCER_IDENTITY')
        for pid in row['producerPIDs']:
            need(type(pid) is int and pid > 1, 'PRODUCER_PID')
            pids.add(pid)
        result.append({'root': name, 'allocatedBytes': amount, 'capBytes': maximum, 'remainingReserveBytes': 0, 'retiredFutureWriter': True})
    for pid in pids:
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            pass
        else:
            raise ValueError('G3LIFE_LIFECYCLE_PRODUCER_STILL_PRESENT:' + str(pid))
    q = subprocess.run(['/bin/ps', '-axo', 'pid=,command='], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=2)
    need(q.returncode == 0 and (not q.stderr) and (len(q.stdout) <= 2 ** 20), 'PRODUCER_PROCESS_OBSERVATION')
    for line in q.stdout.decode('utf-8', 'strict').splitlines():
        for name in OLD_CLI:
            need(re.search('(?:^|\\s)(?:' + re.escape(str(ROOT)) + '/)?' + re.escape(name) + '(?:\\s|$)', line) is None, 'OLD_WRITING_CLI_ACTIVE')
    return {'format': 'aeris-g3drain-closed-writer-current-verification', 'roots': result, 'futureBytes': 0, 'actualBytesStillCharged': True, 'oldEscrowCredit': False}

@contextmanager
def locked():
    need(not any((p.is_symlink() for p in [EVIDENCE, *EVIDENCE.parents])) and EVIDENCE.is_dir(), 'NEW_ROOT_EXISTS')
    need(physical(ENVELOPE_ROOT) <= LIMIT, 'NEW_CUMULATIVE_DIAGNOSTIC_CAP')
    fd = os.open(ENVELOPE_ROOT / 'writer.lock', os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 384)
    try:
        st = os.fstat(fd)
        need(stat.S_ISREG(st.st_mode) and st.st_nlink == 1, 'WRITER_LOCK_IDENTITY')
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield
    finally:
        os.close(fd)

def publish(name, files):
    need(type(name) is str and re.fullmatch('[a-z0-9-]{1,100}', name) and (type(files) is dict) and (0 < len(files) <= 8), 'FINITE_DIAGNOSTIC_PUBLICATION')
    for n, raw in files.items():
        need(re.fullmatch('[a-z0-9.-]{1,64}', n) and n not in ('.', '..') and (type(raw) is bytes) and (len(raw) <= LIMIT), 'DIAGNOSTIC_BOUNDED_BYTES')
    with locked():
        charge = sum(((len(raw) + BLOCK - 1) // BLOCK * BLOCK for raw in files.values()))
        need(physical(ENVELOPE_ROOT) + charge <= LIMIT, 'NEW_CUMULATIVE_DIAGNOSTIC_CAP')
        need(shutil.disk_usage(ROOT).free - charge >= 10 * 2 ** 30 + 256 * 2 ** 20, 'ORIGINAL_DISK_FLOOR')
        out = EVIDENCE / name
        need(not out.exists() and (not out.is_symlink()), 'EXCLUSIVE_DIAGNOSTIC_NO_RETRY')
        out.mkdir()
        fd = os.open(EVIDENCE, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
        refs = {}
        for n, raw in files.items():
            need(physical(ENVELOPE_ROOT) + (len(raw) + BLOCK - 1) // BLOCK * BLOCK <= LIMIT, 'NEW_CUMULATIVE_DIAGNOSTIC_CAP')
            path = out / n
            fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 384)
            with os.fdopen(fd, 'wb') as f:
                f.write(raw)
                f.flush()
                os.fsync(f.fileno())
            fd = os.open(out, os.O_RDONLY | os.O_DIRECTORY)
            try:
                os.fsync(fd)
            finally:
                os.close(fd)
            refs[n] = {'path': str(path.relative_to(ROOT)), 'bytes': len(raw), 'sha256': sha(raw)}
        need(physical(ENVELOPE_ROOT) <= LIMIT, 'NEW_CUMULATIVE_DIAGNOSTIC_CAP')
        return refs

_POISONED: set[str] = set()
def administrative_writer_profile():
    """Conditional physical profile, not permission to run on an unknown FS."""
    need(type(_POISONED)is set and all(type(x)is str for x in _POISONED),'WRITER_MUTABLE_STATE')
    return {'fixedOffset':True,'physicalBlockBytes':BLOCK,'filesystemBlockBytes':os.statvfs(ENVELOPE_ROOT).f_frsize,'poisoned':bool(_POISONED),'singleWriterLock':True}

def write_new(path,raw,*,append=False,expected_offset=None):
    path=Path(path).absolute();need(type(raw)is bytes and len(raw)<=LIMIT and type(append)is bool,'FINITE_ADMIN_BYTES')
    need(path.is_relative_to(EVIDENCE)and path!=EVIDENCE and len(path.relative_to(EVIDENCE).parts)<=3 and not any(x.is_symlink()for x in[path,*path.parents]),'ADMIN_FIXED_DIAGNOSTIC_SCOPE')
    need(str(path)not in _POISONED,'POISONED_PUBLICATION_NO_RETRY')
    need(expected_offset is None or(type(expected_offset)is int and expected_offset>=0),'TYPED_EXPECTED_PREFIX')
    with locked():
        if append:
            need(path.is_file()and path.stat().st_nlink==1,'APPEND_EXISTING_ORIGINAL');before=path.stat();old_size=before.st_size;old_physical=before.st_blocks*512
            need(old_size<=LIMIT and old_physical<=((old_size+BLOCK-1)//BLOCK)*BLOCK,'SOURCE_ORIGINAL_ALLOCATION_PROFILE')
        else:
            need(not path.exists(),'EXCLUSIVE_DIAGNOSTIC_NO_RETRY');before=None;old_size=0;old_physical=0
        need(expected_offset is None or expected_offset==old_size,'ORIGINAL_EXPECTED_PREFIX_NO_UNKNOWN_TAIL')
        final_size=old_size+len(raw);need(final_size<=LIMIT,'ADMIN_LOGICAL_CAP')
        allocated_bound=((final_size+BLOCK-1)//BLOCK)*BLOCK;charge=max(0,allocated_bound-old_physical)
        need(physical(ENVELOPE_ROOT)+charge<=LIMIT,'NEW_CUMULATIVE_DIAGNOSTIC_CAP');need(shutil.disk_usage(ROOT).free-charge>=10*2**30+256*2**20,'ORIGINAL_DISK_FLOOR')
        path.parent.mkdir(parents=True,exist_ok=True);fd=None
        try:
            flags=os.O_RDWR|os.O_NOFOLLOW|(0 if append else os.O_CREAT|os.O_EXCL)
            fd=os.open(path,flags,0o600);st=os.fstat(fd)
            identity=lambda q:(q.st_dev,q.st_ino,q.st_mode,q.st_nlink,q.st_size,q.st_blocks,q.st_mtime_ns,q.st_ctime_ns)
            need(stat.S_ISREG(st.st_mode)and st.st_nlink==1 and st.st_size==old_size,'FIXED_OFFSET_ORIGINAL')
            if before is not None:need(identity(st)==identity(before),'ORIGINAL_CHANGED_BEFORE_OPEN')
            prefix=os.pread(fd,old_size,0);need(len(prefix)==old_size,'ORIGINAL_PREFIX_COMPLETE')
            # Extend only our NEW unobserved sparse suffix before writing inside
            # EOF. This prevents APFS sequential-append preallocation. No shrink
            # or error cleanup ever removes original or unexpected tail bytes.
            os.ftruncate(fd,final_size)
            view=memoryview(raw);offset=old_size
            while view:
                written=os.pwrite(fd,view,offset);need(type(written)is int and 0<written<=len(view),'ADMIN_PARTIAL_WRITE');offset+=written;view=view[written:]
            need(os.fstat(fd).st_size==final_size and os.pread(fd,old_size,0)==prefix,'ORIGINAL_SUFFIX_OR_PREFIX_CHANGED')
            # No truncation is used, including on errors. Every observed byte,
            # partial append and unexpected suffix stays available for replay.
            os.fsync(fd);after=os.fstat(fd);need(after.st_size==final_size and after.st_blocks*512<=allocated_bound,'SOURCE_ALLOCATED_HIGHWATER_BOUND')
            need(identity(after)==identity(path.stat()),'ORIGINAL_REPLACED_DURING_PUBLICATION')
            parent=path.parent
            while True:
                directory=os.open(parent,os.O_RDONLY|os.O_DIRECTORY)
                try:os.fsync(directory)
                finally:os.close(directory)
                if parent==EVIDENCE:break
                parent=parent.parent
            need(physical(ENVELOPE_ROOT)<=LIMIT,'NEW_CUMULATIVE_DIAGNOSTIC_CAP')
            return {'path':str(path.relative_to(ROOT)),'bytes':final_size,'sha256':sha(os.pread(fd,final_size,0))}
        except BaseException:
            _POISONED.add(str(path));raise
        finally:
            if fd is not None:os.close(fd)
