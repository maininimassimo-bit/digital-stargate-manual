"""Hold the exact differential FITS, Gaia and MARS files across one attempt."""

from copy import deepcopy
from hashlib import sha256
import msvcrt
import os
from pathlib import Path
from stat import FILE_ATTRIBUTE_REPARSE_POINT

from render import ARMS, canon, need


class DifferentialMaterialCustody:
    def __init__(self, expected, *, safe_path, api, assert_scope):
        self._expected = deepcopy(expected)
        need(set(expected) == {"fits", "gaia", "mars"} and set(expected["fits"]) == set(ARMS)
             and len(expected["gaia"]) == 4, "DECAM_PROFILE_MATERIAL_ROSTER")
        self._records = [self._expected["fits"][arm] for arm in ARMS]
        self._records.extend([*self._expected["gaia"], self._expected["mars"]])
        need(len({Path(row["path"]) for row in self._records}) == 8,
             "DECAM_PROFILE_MATERIAL_REPEATED")
        self._safe, self._api, self._scope = safe_path, api, assert_scope
        self._attempted = False
        self._held = []

    def _live(self):
        need(self._scope() is True, "DECAM_PROFILE_MATERIAL_SCOPE")

    def _open(self, path):
        need(self._safe(path) == path, "DECAM_PROFILE_MATERIAL_PATH")
        return self._api.open(path)

    def _read(self, path, length, pin):
        handle = self._open(path)
        try:
            fd = msvcrt.open_osfhandle(handle, os.O_RDONLY | os.O_BINARY)
        except BaseException:
            self._api.close(handle)
            raise
        try:
            stream = os.fdopen(fd, "rb", buffering=0)
        except BaseException:
            os.close(fd)
            raise
        self._held.append((path, stream, None))
        info = self._api.info(handle)
        self._held[-1] = (path, stream, info)
        need(not info[0] & FILE_ATTRIBUTE_REPARSE_POINT and (info[3] << 32 | info[4]) == length,
             "DECAM_PROFILE_MATERIAL_LENGTH")
        digest, read = sha256(), 0
        while chunk := stream.read(1024**2):
            read += len(chunk)
            need(read <= length, "DECAM_PROFILE_MATERIAL_LENGTH")
            digest.update(chunk)
            if read // (64*1024**2) != (read-len(chunk)) // (64*1024**2):
                self._live()
        need(read == length and digest.hexdigest() == pin, "DECAM_PROFILE_MATERIAL_HASH")
        need(self._api.info(handle) == info, "DECAM_PROFILE_MATERIAL_IDENTITY")

    def acquire(self):
        need(not self._attempted, "DECAM_PROFILE_MATERIAL_ALREADY_ATTEMPTED")
        self._attempted = True
        try:
            for row in self._records:
                self._live()
                self._read(Path(row["path"]), row["byteLength"], row["sha256"])
            self.check(self._expected)
        except BaseException:
            self._close()
            raise

    def check(self, expected):
        need(len(self._held) == len(self._records) and canon(expected) == canon(self._expected),
             "DECAM_PROFILE_MATERIAL_NOT_HELD")
        self._live()
        for path, stream, identity in self._held:
            need(self._api.info(msvcrt.get_osfhandle(stream.fileno())) == identity,
                 "DECAM_PROFILE_MATERIAL_IDENTITY")
            witness = self._open(path)
            try:
                need(self._api.info(witness) == identity, "DECAM_PROFILE_MATERIAL_PATH_DRIFT")
            finally:
                self._api.close(witness)
        self._live()
        return True

    def _close(self):
        for path, stream, identity in list(reversed(self._held)):
            stream.close()
            self._held.remove((path, stream, identity))

    def release(self, confirm_exit):
        need(len(self._held) == len(self._records) and confirm_exit() is True,
             "DECAM_PROFILE_MATERIAL_EXIT_UNPROVEN")
        self._close()
