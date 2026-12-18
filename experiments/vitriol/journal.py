"""Bounded, synchronized storage for one private local run on Linux.

The caller owns the directory and its parent path. Readers and writers
cooperate via flock. No protection against a malicious concurrent writer,
path substitution by the local user or filesystems ignoring sync/locks.
"""

import os
import stat
import sys
from contextlib import contextmanager
from pathlib import Path

_PENDING = ".pending"


def _check_file(info, name, limit):
    if not stat.S_ISREG(info.st_mode) or info.st_size > limit:
        raise ValueError(f"expected a bounded regular file: {name}")


def _sync_parent(path):
    parent = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(parent)
    finally:
        os.close(parent)


class _Store:
    def __init__(self, path, fd, limits):
        self.path = path
        self.fd = fd
        self.limits = limits
        self.names = set()
        # A crash after link and before unlink leaves two names for one
        # inode. All other hard links, including links outside, are refused.
        links = []
        with os.scandir(fd) as entries:
            for entry in entries:
                name = entry.name
                if name not in limits:
                    raise ValueError(f"unexpected entry in run directory: {name}")
                info = entry.stat(follow_symlinks=False)
                _check_file(info, name, limits[name])
                if info.st_nlink > 1:
                    links.append((name, info.st_ino, info.st_nlink))
                self.names.add(name)
        if links and (
            len(links) != 2
            or _PENDING not in {link[0] for link in links}
            or links[0][1:] != links[1][1:]
            or links[0][2] != 2
        ):
            raise ValueError("unexpected hard links in run directory")

    def sync(self):
        os.fsync(self.fd)

    def read(self, name):
        limit = self.limits[name]
        if name not in self.names:
            raise ValueError(f"missing run file: {name}")
        flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
        with os.fdopen(os.open(name, flags, dir_fd=self.fd), "rb") as stream:
            _check_file(os.fstat(stream.fileno()), name, limit)
            raw = stream.read(limit + 1)
            if len(raw) > limit:
                raise ValueError(f"oversize file: {name}")
            return raw

    def adopt(self):
        """After validation, synchronize even files from an unsynced local copy."""
        _sync_parent(self.path)
        for name in sorted(self.names - {_PENDING}):
            flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
            fd = os.open(name, flags, dir_fd=self.fd)
            try:
                _check_file(os.fstat(fd), name, self.limits[name])
                os.fsync(fd)
            finally:
                os.close(fd)
        self.sync()
        self.discard_pending()

    def discard_pending(self):
        """Call only after validating the run. Never unlink an installed record."""
        if _PENDING in self.names:
            os.unlink(_PENDING, dir_fd=self.fd)
            self.names.remove(_PENDING)
            self.sync()

    def publish(self, name, raw, *, replace=False):
        """Install complete bytes. Existing immutable records must match exactly."""
        if name == _PENDING or len(raw) > self.limits[name]:
            raise ValueError(f"invalid publication: {name}")
        if name in self.names and not replace:
            if self.read(name) != raw:
                raise ValueError(f"conflicting uncommitted file: {name}")
            self.sync()
            return
        flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW
        with os.fdopen(os.open(_PENDING, flags, 0o600, dir_fd=self.fd), "wb") as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        if replace:
            os.replace(self.path / _PENDING, self.path / name)
        else:
            os.link(_PENDING, name, src_dir_fd=self.fd, dst_dir_fd=self.fd)
            os.unlink(_PENDING, dir_fd=self.fd)
        self.names.add(name)
        self.sync()


@contextmanager
def locked(path, *, limits, create=False):
    """Lock a 0700 run directory with a finite mapping of names to byte limits."""
    if sys.platform != "linux":
        raise RuntimeError("checkpoint durability requires Linux")
    import fcntl

    if not limits or any(
        name in ("", ".", "..", _PENDING) or "/" in name for name in limits
    ):
        raise ValueError("expected local journal file names")
    path = Path(path).absolute()
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    if create:
        path.mkdir(mode=0o700)
        _sync_parent(path)
    fd = os.open(path, flags)
    try:
        info = os.fstat(fd)
        if info.st_uid != os.getuid() or info.st_mode & 0o077:
            raise ValueError("expected a private, owner-only run directory")
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise ValueError("run directory is busy") from exc
        store = _Store(path, fd, {**limits, _PENDING: max(limits.values())})
        if create and store.names:
            raise ValueError("new run directory is not empty")
        yield store
    finally:
        os.close(fd)
