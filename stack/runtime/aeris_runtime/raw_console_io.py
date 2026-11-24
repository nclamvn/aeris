import hashlib
import os
import stat

BLOCK = 4096

def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def allocated_size(size):
    return (size + BLOCK - 1) // BLOCK * BLOCK


def read_exact(path, size, digest):
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), 'rb') as stream:
        before = os.fstat(stream.fileno())
        require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
                and before.st_size == size, 'RAW_CONSOLE_FILE_SHAPE')
        data = stream.read(size + 1)
        after = path.lstat()
    identity = lambda s: (s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns)
    require(identity(before) == identity(after) and len(data) == size and sha(data) == digest,
            'RAW_CONSOLE_SHA_MISMATCH')
    return data, after.st_blocks * 512


def sync_directory(path):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def publish_file(path, data):
    """Install once, or adopt an exact complete file left by an interrupted commit."""
    digest = sha(data)
    try:
        path.lstat()
    except FileNotFoundError:
        pending = path.with_name('.' + path.name + '.pending')
        fd = os.open(pending, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        try:
            with os.fdopen(fd, 'wb') as stream:
                stream.write(data)
                stream.flush()
                os.fchmod(stream.fileno(), 0o400)
                os.fsync(stream.fileno())
            read_exact(pending, len(data), digest)
            os.link(pending, path, follow_symlinks=False)
        finally:
            pending.unlink()
    sync_directory(path.parent)
    return read_exact(path, len(data), digest)


