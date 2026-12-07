"""Bind the allocated FilterManager slot to the live original process and profile."""
from hashlib import sha256
from pathlib import Path
import stat

from conferma import require
from fonte_r4 import identity
from profilo_nativo import slot_leaves


class ProfileCustody:
    def __init__(self, directory, scope, slot):
        self._directory = Path(directory)
        require(self._directory.is_absolute() and len(self._directory.drive) == 2 and
                ".." not in self._directory.parts, "ZTF_PROFILE_DIRECTORY")
        self._slot = slot
        self._reservation = scope["reservation"]
        self._session = scope["session"]
        self._leaves = slot_leaves(slot)
        self._chain = {path: identity(path, directory=True)
                       for path in (self._directory, *self._directory.parents)}
        self._default = {name: self._snapshot(name) for name in
                         ("core-001-pxi.settings", "filters-001-pxi.xspd",
                          "white-references-001-pxi.xspd")}
        self.assert_before_launch()

    def _snapshot(self, name):
        path = self._directory / name
        try:
            before = path.lstat()
        except FileNotFoundError:
            return None
        self._regular(before)
        require(before.st_size <= 16 * 1024 * 1024, "ZTF_PROFILE_FILE_SIZE")
        with path.open("rb") as stream:
            raw = stream.read(before.st_size + 1)
        after = path.lstat()
        def key(row):
            return row.st_dev, row.st_ino, row.st_size, row.st_mtime_ns, row.st_birthtime_ns
        require(len(raw) == before.st_size and key(before) == key(after), "ZTF_PROFILE_FILE_DRIFT")
        return key(before), sha256(raw).hexdigest()

    @staticmethod
    def _regular(row):
        require(stat.S_ISREG(row.st_mode) and not row.st_file_attributes &
                stat.FILE_ATTRIBUTE_REPARSE_POINT and row.st_ino and row.st_nlink == 1,
                "ZTF_PROFILE_FILE_IDENTITY")

    def _check(self):
        require(all(identity(path, directory=True) == pinned for path, pinned in self._chain.items()),
                "ZTF_PROFILE_DIRECTORY_DRIFT")
        require(all(self._snapshot(name) == pinned for name, pinned in self._default.items()),
                "ZTF_PROFILE_DEFAULT_DRIFT")

    def startup_pin(self):
        return dict(configDirectory=self._directory.as_posix(), reservation=self._reservation, slot=self._slot)

    def assert_before_launch(self):
        self._check()
        for name in self._leaves:
            try:
                (self._directory / name).lstat()
            except FileNotFoundError:
                continue
            raise ValueError("ZTF_PROFILE_SLOT_OCCUPIED")

    def verify(self, original):
        original.check()
        require(original.session == self._session, "ZTF_PROFILE_SESSION")
        self._check()
        for name in self._leaves:
            try:
                row = (self._directory / name).lstat()
            except FileNotFoundError:
                continue
            self._regular(row)
        original.check()
        directory = self._directory.as_posix()
        return dict(configDirectory=directory, filters=f"{directory}/{self._leaves[1]}",
                    pid=original.pid, reservation=self._reservation, slot=self._slot,
                    whiteReferences=f"{directory}/{self._leaves[2]}")
