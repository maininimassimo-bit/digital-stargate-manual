"""Verify the reviewed O: result directory and physical K: scratch."""

from pathlib import Path
from shutil import disk_usage
from stat import FILE_ATTRIBUTE_REPARSE_POINT, S_ISDIR

from render import K_ARCHIVE, need


WORK_MINIMUM = 506_757_120 + 32*1024**2
SCRATCH_MINIMUM = 256*1024**3
PHYSICAL_K_DEVICE = 6083963413071157782


def directory_identity(path):
    row=path.lstat()
    need(S_ISDIR(row.st_mode) and not row.st_file_attributes&FILE_ATTRIBUTE_REPARSE_POINT
         and row.st_ino>0, "DECAM_NATIVE_STORAGE_DIRECTORY")
    return row.st_dev,row.st_ino,row.st_birthtime_ns


class AttemptStorage:
    def __init__(self, directory, scratch, *, reservation, safe_path):
        self.directory,self.scratch=Path(directory),Path(scratch)
        need(self.directory.is_absolute() and self.directory.drive.upper()=="O:"
             and self.directory.name==reservation
             and self.scratch==K_ARCHIVE/"decam-scratch"/reservation, "DECAM_NATIVE_STORAGE_SCOPE")
        self._safe=safe_path
        self._identities=(directory_identity(self.directory),directory_identity(self.scratch))
        need(self._identities[1][0]==PHYSICAL_K_DEVICE, "DECAM_NATIVE_STORAGE_PHYSICAL_K")

    def check(self, directory, scratch):
        need((directory,scratch)==(self.directory,self.scratch)
             and all(self._safe(path)==path for path in (directory,scratch))
             and (directory_identity(directory),directory_identity(scratch))==self._identities,
             "DECAM_NATIVE_STORAGE_DRIFT")
        return True

    def before_launch(self, directory, scratch):
        self.check(directory,scratch)
        need(disk_usage(directory).free>=WORK_MINIMUM and disk_usage(scratch).free>=SCRATCH_MINIMUM,
             "DECAM_NATIVE_STORAGE_CAPACITY")
        return True
