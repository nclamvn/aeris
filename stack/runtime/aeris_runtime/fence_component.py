"""Finite host-writer FD fence; no registry, funding or actor authority.

Only the supervisor owns the liveness pipe's write end. Writers inherit the
same locked open-file descriptions, never unlock them, and close them last.
check_drain only proves the locks remain held; callers must separately prove
an exact operation was funded/admitted before EOF and may drain its read bytes.
"""
import errno
import fcntl
import json
import os
from pathlib import Path
import stat

ENV_KEY = 'AERIS_INHERITED_FENCE_V1'
NODE_ENV_KEY = 'AERIS_NODE_FENCE_V1'
_LOCK_KEYS = {'path', 'dev', 'ino', 'mode', 'nlink', 'size', 'blocks',
              'mtimeNs', 'ctimeNs'}


class FenceError(RuntimeError):
    pass


def _need(value, code):
    if not value:
        raise FenceError(code)


def _close(fd):
    if fd is not None:
        os.close(fd)


def _info(fd):
    s = os.fstat(fd)
    return {'dev': s.st_dev, 'ino': s.st_ino, 'mode': s.st_mode,
            'nlink': s.st_nlink, 'size': s.st_size, 'blocks': s.st_blocks,
            'mtimeNs': s.st_mtime_ns, 'ctimeNs': s.st_ctime_ns}


def _pipe_info(fd):
    s = os.fstat(fd)
    _need(stat.S_ISFIFO(s.st_mode), 'FENCE_PIPE_REQUIRED')
    return {'dev': s.st_dev, 'ino': s.st_ino, 'type': stat.S_IFMT(s.st_mode)}


def _open_lock(path):
    p = Path(path)
    _need(p.is_absolute() and '..' not in p.parts and str(p) == str(path),
          'FENCE_EXACT_ABSOLUTE_PATH')
    fds = [os.open('/', os.O_RDONLY | os.O_DIRECTORY)]
    try:
        for part in p.parts[1:-1]:
            fds.append(os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW,
                               dir_fd=fds[-1]))
        return os.open(p.name, os.O_RDWR | os.O_NOFOLLOW, dir_fd=fds[-1])
    finally:
        for fd in reversed(fds):
            os.close(fd)


def observe_lock(path):
    """Read exact fixture/authorized lock identity. Does not acquire authority."""
    fd = _open_lock(path)
    try:
        info = _info(fd)
        _need(stat.S_ISREG(info['mode']) and info['nlink'] == 1 and
              info['size'] == info['blocks'] == 0, 'FENCE_ZERO_SINGLE_REGULAR_LOCK')
        return {'path': str(path), **info}
    finally:
        os.close(fd)


def _lock(fd):
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError as e:
        if e.errno in (errno.EACCES, errno.EAGAIN):
            raise FenceError('FENCE_LOCK_BUSY_OR_NOT_INHERITED') from e
        raise


def _expected_lock(value):
    _need(type(value) is dict and set(value) == _LOCK_KEYS and
          type(value['path']) is str and
          all(type(v) is int and v >= 0 for k, v in value.items() if k != 'path') and
          stat.S_ISREG(value['mode']) and value['nlink'] == 1 and
          value['size'] == value['blocks'] == 0, 'FENCE_EXPECTED_LOCK_SCHEMA')


def _verify_lock(fd, expected):
    _expected_lock(expected)
    _need(type(fd) is int and fd >= 3, 'FENCE_LOCK_FD')
    _need(_info(fd) == {k: v for k, v in expected.items() if k != 'path'},
          'FENCE_LOCK_FD_IDENTITY')
    _need(observe_lock(expected['path']) == expected, 'FENCE_LOCK_PATH_IDENTITY')
    # First prove exclusion already exists. Do not silently reacquire a lock
    # after an accidental unlock and call that uninterrupted fencing.
    contender = _open_lock(expected['path'])
    try:
        try:
            fcntl.flock(contender, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as e:
            if e.errno in (errno.EACCES, errno.EAGAIN):
                # Reassert on the inherited OFD. A separate open cannot take
                # it while the actual inherited description remains locked.
                _lock(fd)
                return
            raise
        raise FenceError('FENCE_OLD_LOCK_NOT_HELD')
    finally:
        # Never LOCK_UN: close only this independent contender description.
        os.close(contender)


def _open_fds():
    directory = '/dev/fd' if Path('/dev/fd').is_dir() else '/proc/self/fd'
    names = os.listdir(directory)
    _need(len(names) <= 4096, 'FENCE_OPEN_FD_SCAN_BOUND')
    return [int(x) for x in names if x.isdecimal()]


def _no_write_end(read_identity, write_identity):
    for fd in _open_fds():
        try:
            s = os.fstat(fd)
            identity = {'dev': s.st_dev, 'ino': s.st_ino,
                        'type': stat.S_IFMT(s.st_mode)}
            access = fcntl.fcntl(fd, fcntl.F_GETFL) & os.O_ACCMODE
        except OSError as e:
            if e.errno == errno.EBADF:
                continue
            raise
        _need(identity not in (read_identity, write_identity) or
              access == os.O_RDONLY, 'FENCE_SUPERVISOR_WRITE_END_LEAK')


def _spawn_environment(environment, descriptor):
    source = dict(os.environ if environment is None else environment)
    _need(all(type(k) is str and type(v) is str for k, v in source.items()),
          'FENCE_SOURCE_ENVIRONMENT_SCHEMA')
    source[ENV_KEY] = json.dumps(descriptor, sort_keys=True, separators=(',', ':'))
    # JS Numbers cannot represent inode/nanosecond stat values exactly. Only
    # actual FD numbers, PID and version remain safe integer JSON numbers.
    node = {k: descriptor[k] for k in ('version', 'supervisorPID', 'lockFDs', 'readFD')}
    node['locks'] = [{k: str(v) if type(v) is int else v for k, v in row.items()}
                     for row in descriptor['locks']]
    for name in ('readIdentity', 'writeIdentity'):
        node[name] = {k: str(v) for k, v in descriptor[name].items()}
    source[NODE_ENV_KEY] = json.dumps(node, sort_keys=True, separators=(',', ':'), ensure_ascii=False)
    return source


class InheritedFence:
    """Process-local holder of inherited OFDs; not an operation/drain permit."""
    def __init__(self, descriptor):
        _need(type(descriptor) is dict and set(descriptor) ==
              {'version', 'supervisorPID', 'lockFDs', 'locks', 'readFD',
               'readIdentity', 'writeIdentity'}, 'FENCE_DESCRIPTOR_SCHEMA')
        _need(type(descriptor['version']) is int and descriptor['version'] == 1 and
              type(descriptor['supervisorPID']) is int and descriptor['supervisorPID'] > 1,
              'FENCE_DESCRIPTOR_VERSION')
        # Caller-owned nested dicts cannot alter an activated local capability.
        self._descriptor = descriptor = json.loads(json.dumps(descriptor))
        self.pid = os.getpid()
        self.closed = False
        self.ingress_failure = None
        fds = [*descriptor['lockFDs'], descriptor['readFD']]
        lock_count = len(descriptor['locks'])
        _need(lock_count in (2, 4, 6) and len(descriptor['lockFDs']) == lock_count and
              all(type(x) is int and x >= 3 for x in fds) and len(set(fds)) == lock_count + 1,
              'FENCE_DISTINCT_FDS')
        _need(len({(row['dev'], row['ino']) for row in descriptor['locks']}) == lock_count,
              'FENCE_DISTINCT_LOCK_INODES')
        self.check_drain()
        _no_write_end(descriptor['readIdentity'], descriptor['writeIdentity'])

    @property
    def descriptor(self):
        """Inspection/spawn data copy, never the holder's mutable proof state."""
        return json.loads(json.dumps(self._descriptor))

    @classmethod
    def from_environment(cls, environment=None):
        raw = (os.environ if environment is None else environment).get(ENV_KEY)
        _need(type(raw) is str and 0 < len(raw.encode()) <= 4096,
              'FENCE_ENVIRONMENT_BOUND')
        def unique(items):
            result = {}
            for k, v in items:
                _need(k not in result, 'FENCE_DUPLICATE_JSON')
                result[k] = v
            return result
        return cls(json.loads(raw, object_pairs_hook=unique))

    def check_drain(self):
        _need(not self.closed and self.pid == os.getpid(), 'FENCE_PROCESS_OR_CLOSED')
        d = self._descriptor
        _need(_pipe_info(d['readFD']) == d['readIdentity'], 'FENCE_READ_PIPE_IDENTITY')
        flags = fcntl.fcntl(d['readFD'], fcntl.F_GETFL)
        _need(flags & os.O_ACCMODE == os.O_RDONLY and flags & os.O_NONBLOCK,
              'FENCE_READ_ONLY_NONBLOCKING_PIPE')
        for fd, original in zip(d['lockFDs'], d['locks']):
            _verify_lock(fd, original)
        return {'locksHeld': True, 'drainAuthorityGranted': False}

    def check_ingress(self):
        _need(self.ingress_failure is None, 'FENCE_INGRESS_PERMANENTLY_REVOKED')
        try:
            self.check_drain()
            try:
                raw = os.read(self._descriptor['readFD'], 1)
            except BlockingIOError:
                return {'supervisorPipeAlive': True, 'actorAuthorityGranted': False}
            raise FenceError('FENCE_SUPERVISOR_EOF' if not raw else 'FENCE_UNEXPECTED_PIPE_BYTES')
        except BaseException as primary:
            self.ingress_failure = type(primary).__name__ + ':' + str(primary)
            raise

    def spawn_kwargs(self, environment=None):
        """Forward existing descriptions to another source-owned host writer."""
        self.check_ingress()
        d = self.descriptor
        return {'pass_fds': (*d['lockFDs'], d['readFD']),
                'env': _spawn_environment(environment, d)}

    def close(self):
        if self.closed:
            return
        _need(self.pid == os.getpid(), 'FENCE_CLOSE_FOREIGN_PROCESS')
        # Other writers still retain these same locked OFDs. No LOCK_UN ever.
        primary = None
        for fd in [self._descriptor['readFD'], *reversed(self._descriptor['lockFDs'])]:
            try:
                os.close(fd)
            except BaseException as error:
                if primary is None:
                    primary = error
                else:
                    primary.add_note('FENCE_CLOSE_SECONDARY:' + str(error))
        self.closed = True
        if primary is not None:
            raise primary


class SupervisorFence:
    def __init__(self):
        raise FenceError('FENCE_USE_ACQUIRE')

    @classmethod
    def acquire(cls, *paths, expected):
        paths = tuple(str(path) for path in paths)
        _need(type(expected) is list and len(expected) == len(paths) and len(paths) in (2, 4, 6) and
              tuple(row.get('path') for row in expected) == paths and len(set(paths)) == len(paths),
              'FENCE_EXACT_LOCK_SET')
        for row in expected:
            _expected_lock(row)
        _need(len({(row['dev'], row['ino']) for row in expected}) == len(paths),
              'FENCE_DISTINCT_LOCK_INODES')
        locks = []
        read = write = None
        try:
            for path, original in zip(paths, expected):
                fd = _open_lock(path)
                locks.append(fd)
                _need(observe_lock(path) == original, 'FENCE_EXPECTED_LOCK_IDENTITY')
                _lock(fd)
                _verify_lock(fd, original)
            read, write = os.pipe()
            os.set_blocking(read, False)
            os.set_inheritable(read, False)
            os.set_inheritable(write, False)
            value = object.__new__(cls)
            value.pid = os.getpid()
            value.locks = locks
            value.read = read
            value.write = write
            value.originals = json.loads(json.dumps(expected))
            value.read_identity = _pipe_info(read)
            value.write_identity = _pipe_info(write)
            value.ingress_failure = None
            return value
        except BaseException:
            _close(write)
            _close(read)
            for fd in reversed(locks):
                os.close(fd)
            raise

    def descriptor(self):
        _need(self.pid == os.getpid() and len(self.locks) in (2, 4, 6) and
              self.read is not None and self.write is not None, 'FENCE_SUPERVISOR_ACTIVE')
        return {'version': 1, 'supervisorPID': self.pid, 'lockFDs': list(self.locks),
                'locks': json.loads(json.dumps(self.originals)), 'readFD': self.read,
                'readIdentity': self.read_identity, 'writeIdentity': self.write_identity}

    def check_ingress(self):
        _need(self.ingress_failure is None, 'FENCE_INGRESS_PERMANENTLY_REVOKED')
        try:
            d = self.descriptor()
            _need(_pipe_info(self.read) == self.read_identity and
                  _pipe_info(self.write) == self.write_identity,
                  'FENCE_SUPERVISOR_PIPE_IDENTITY')
            flags = fcntl.fcntl(self.read, fcntl.F_GETFL)
            _need(flags & os.O_ACCMODE == os.O_RDONLY and flags & os.O_NONBLOCK,
                  'FENCE_READ_ONLY_NONBLOCKING_PIPE')
            for fd, original in zip(self.locks, self.originals):
                _verify_lock(fd, original)
            try:
                raw = os.read(self.read, 1)
            except BlockingIOError:
                return {'supervisorPipeAlive': True, 'actorAuthorityGranted': False}
            raise FenceError('FENCE_SUPERVISOR_EOF' if not raw else 'FENCE_UNEXPECTED_PIPE_BYTES')
        except BaseException as primary:
            self.ingress_failure = type(primary).__name__ + ':' + str(primary)
            raise

    def check_drain(self):
        d = self.descriptor()
        _need(_pipe_info(self.read) == self.read_identity and
              _pipe_info(self.write) == self.write_identity, 'FENCE_SUPERVISOR_PIPE_IDENTITY')
        for fd, original in zip(self.locks, d['locks']):
            _verify_lock(fd, original)
        return {'locksHeld': True, 'drainAuthorityGranted': False}

    def spawn_kwargs(self, environment=None):
        self.check_ingress()
        d = self.descriptor()
        return {'pass_fds': (*self.locks, self.read),
                'env': _spawn_environment(environment, d)}

    def writer_after_fork(self):
        _need(self.pid != os.getpid(), 'FENCE_FORK_CHILD_REQUIRED')
        d = {'version': 1, 'supervisorPID': self.pid, 'lockFDs': list(self.locks),
             'locks': self.originals, 'readFD': self.read,
             'readIdentity': self.read_identity, 'writeIdentity': self.write_identity}
        _close(self.write)
        self.write = self.read = None
        self.locks = []
        return InheritedFence(d)

    def close_signal(self):
        _need(self.pid == os.getpid(), 'FENCE_SUPERVISOR_PROCESS')
        _close(self.write)
        self.write = None

    def close(self):
        _need(self.pid == os.getpid(), 'FENCE_SUPERVISOR_PROCESS')
        self.close_signal()
        _close(self.read)
        self.read = None
        for fd in reversed(self.locks):
            os.close(fd)
        self.locks = []
