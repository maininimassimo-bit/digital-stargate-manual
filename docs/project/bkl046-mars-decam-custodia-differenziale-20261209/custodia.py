"""Windows readback custody using the existing native read-lock implementation."""
from pathlib import Path
import stat

from tools.scientific_transients.local_registry import safe_path
from tools.scientific_transients.native_read_locks import NativeReadLocks


def file_identity(path):
    current = safe_path(path).lstat()
    if not stat.S_ISREG(current.st_mode) or current.st_nlink != 1 or not current.st_ino:
        raise ValueError("MARS_MODEL_FILE_TYPE")
    return (current.st_dev, current.st_ino, current.st_birthtime_ns,
            current.st_mtime_ns, current.st_size)


def read_with_custody(path, *, expected, expected_identity, assert_admission, consumer):
    """Use a producer-attested pin and identity under the caller's live admission."""
    path = Path(path)
    if not path.is_absolute() or path.suffix.lower() != ".xisf":
        raise ValueError("MARS_MODEL_PATH")
    if type(expected_identity) is not tuple or len(expected_identity) != 5:
        raise ValueError("MARS_MODEL_EXPECTED_IDENTITY")
    row = {"path": path.as_posix(), "sha256": expected, "byteLength": expected_identity[-1]}
    if not 0 < row["byteLength"] <= 512 * 1024**2:
        raise ValueError("MARS_MODEL_SIZE")

    def verify_path():
        assert_admission()
        if file_identity(path) != expected_identity:
            raise ValueError("MARS_MODEL_PATH_DRIFT")

    held = NativeReadLocks([row], guard=verify_path, progress_guard=assert_admission)
    try:
        verify_path()
        result = consumer(path)
        held.verify()
        return result
    finally:
        held.release()
