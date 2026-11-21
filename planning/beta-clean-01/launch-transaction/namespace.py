"""Check exact sibling changes at a closed-world launch checkpoint."""

from contextlib import contextmanager
import os
from pathlib import Path
import stat


def directory_identity(value):
    return value.st_dev, value.st_ino, value.st_mode


def scan_identity(value):
    return directory_identity(value), value.st_mtime_ns, value.st_ctime_ns


def entry_identity(value):
    if stat.S_ISDIR(value.st_mode):
        return directory_identity(value)
    return (*scan_identity(value), value.st_nlink, value.st_size)


@contextmanager
def directory_fd(path):
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    opened = [os.open('/', flags)]
    try:
        for name in path.parts[1:]:
            opened.append(os.open(name, flags, dir_fd=opened[-1]))
        yield opened[-1]
    finally:
        for fd in reversed(opened):
            os.close(fd)


def read_children(path):
    with directory_fd(path) as fd:
        before = os.fstat(fd)
        entries = {}
        for name in os.listdir(fd):
            value = os.stat(name, dir_fd=fd, follow_symlinks=False)
            entries[name] = entry_identity(value)
        after = os.fstat(fd)
        with directory_fd(path) as reopened:
            if scan_identity(before) != scan_identity(after) or scan_identity(after) != scan_identity(os.fstat(reopened)):
                raise ValueError('NAMESPACE_PARENT_CHANGED_DURING_SCAN')
        return directory_identity(after), entries


class Namespace:
    def __init__(self, home, names, read_absence):
        self.home = home
        self.read_absence = read_absence
        self.originals = {name: read_absence(home / name) for name in names}
        parents = {Path(row[0]) for row in self.originals.values()}
        self.parents = {parent: read_children(parent) for parent in parents}
        self.owned = {}

    def adopt(self, name, *, regular=False):
        parent, _, tail = self.originals[name]
        path = self.home / name
        if len(tail) != 1 or path.parent != Path(parent) or name in self.owned:
            raise ValueError('NAMESPACE_CREATE_NOT_EXACT')
        value = path.lstat()
        type_matches = stat.S_ISREG(value.st_mode) and value.st_nlink == 1 if regular else stat.S_ISDIR(value.st_mode)
        if not type_matches:
            raise ValueError('NAMESPACE_OWNED_ENTRY_TYPE')
        self.owned[name] = entry_identity(value)

    def check(self, allowed=()):
        if set(allowed) != set(self.owned):
            raise ValueError('NAMESPACE_CREATION_STAGE')
        for parent, (identity, original) in self.parents.items():
            expected = dict(original)
            expected.update({Path(name).name: row for name, row in self.owned.items()
                             if (self.home / name).parent == parent})
            try:
                found_identity, actual = read_children(parent)
            except OSError as error:
                raise ValueError('NAMESPACE_PARENT_ALIAS_OR_MISSING') from error
            if identity != found_identity:
                raise ValueError('NAMESPACE_PARENT_REPLACED')
            if actual != expected:
                raise ValueError('NAMESPACE_UNDECLARED_OR_REPLACED_ENTRY')
        for name, original in self.originals.items():
            if name in allowed:
                continue
            try:
                current = self.read_absence(self.home / name)
            except (OSError, ValueError) as error:
                raise ValueError('NAMESPACE_ABSENCE_CHANGED') from error
            if (current[0], current[1][:3], current[2]) != (original[0], original[1][:3], original[2]):
                raise ValueError('NAMESPACE_ABSENCE_CHANGED')
        return True
