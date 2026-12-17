"""Load only the reviewed service source bytes in isolated Python."""
from contextlib import ExitStack, contextmanager
import ctypes as ct
from ctypes import wintypes as w
from hashlib import file_digest, sha256
from importlib.abc import Loader, MetaPathFinder
from importlib.util import spec_from_loader
import json
import msvcrt
import os
from pathlib import Path, PurePosixPath
import re
import stat
import sys

ROOT = Path("C:/Program Files/DSG-MARS-v13-OperatorSigner/orientation")
RUNTIME = Path("C:/Program Files/DSG-MARS-v12-Signer/python/python.exe")
RUNTIME_SHA = "c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d"
PIN = re.compile(r"[a-f0-9]{64}")
MEMBER = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]*")
SCHEMA = "ZTF_ORIENTATION_SCM_PACKAGE_V1"
ENTRY = "dispatcher_sonda"
REQUIRED_NODE = {"ponte-sonda.cjs", "autorita-sonda.cjs", "consumo-sonda.cjs",
                 "verifica-osservazione-sonda.cjs"}

kernel = ct.WinDLL("kernel32", use_last_error=True)
kernel.CreateFileW.argtypes = [w.LPCWSTR,w.DWORD,w.DWORD,ct.c_void_p,w.DWORD,w.DWORD,w.HANDLE]
kernel.CreateFileW.restype = w.HANDLE
kernel.CloseHandle.argtypes = [w.HANDLE]
kernel.CloseHandle.restype = w.BOOL


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def file_id(row):
    return row.st_dev, row.st_ino, row.st_birthtime_ns, row.st_size, row.st_mtime_ns


def inspect(path, directory=False):
    row = path.lstat()
    need(not row.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT, "ZTF_LOADER_REPARSE")
    if directory:
        need(stat.S_ISDIR(row.st_mode), "ZTF_LOADER_DIRECTORY")
        return row.st_dev, row.st_ino, row.st_birthtime_ns
    need(stat.S_ISREG(row.st_mode) and row.st_nlink == 1, "ZTF_LOADER_FILE")
    return file_id(row)


@contextmanager
def retained(path):
    before = inspect(path)
    handle = kernel.CreateFileW(str(path), 0x80000000, 1, None, 3, 0x00200000, None)
    if handle == ct.c_void_p(-1).value:
        raise ct.WinError(ct.get_last_error())
    try:
        fd = msvcrt.open_osfhandle(handle, os.O_RDONLY | os.O_BINARY)
    except BaseException:
        kernel.CloseHandle(handle)
        raise
    try:
        stream = os.fdopen(fd, "rb")
    except BaseException:
        os.close(fd)
        raise
    with stream:
        need(before == file_id(os.fstat(stream.fileno())) == inspect(path), "ZTF_LOADER_FILE_DRIFT")
        yield before, stream


def from_pairs(pairs):
    result = {}
    for key, value in pairs:
        need(key not in result, "ZTF_LOADER_DUPLICATE_FIELD")
        result[key] = value
    return result


class ReviewedModules(MetaPathFinder, Loader):
    def __init__(self, sources):
        self._sources = sources

    def find_spec(self, fullname, path=None, target=None):
        if fullname in self._sources:
            return spec_from_loader(fullname, self, origin=str(self._sources[fullname][0]))
        return None

    def create_module(self, spec):
        return None

    def exec_module(self, module):
        source, code = self._sources[module.__name__]
        module.__file__ = str(source)
        exec(code, module.__dict__)


@contextmanager
def open_package(root, manifest_pin, expose_guard=False):
    need(sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode,
         "ZTF_LOADER_PYTHON_FLAGS")
    need(root.is_absolute() and PIN.fullmatch(manifest_pin), "ZTF_LOADER_SCOPE")
    need(Path(sys.executable) == RUNTIME, "ZTF_LOADER_PYTHON_RUNTIME")
    dirs = {path: inspect(path, directory=True) for path in (root, *root.parents)}
    need(root.resolve(strict=True) == root, "ZTF_LOADER_ROOT")
    with ExitStack() as stack:
        _, runtime = stack.enter_context(retained(RUNTIME))
        need(file_digest(runtime, "sha256").hexdigest() == RUNTIME_SHA, "ZTF_LOADER_RUNTIME_HASH")
        manifest = root/"manifest-scm.json"
        identity, stream = stack.enter_context(retained(manifest))
        raw = stream.read(1024 * 1024 + 1)
        need(0 < len(raw) <= 1024 * 1024 and sha256(raw).hexdigest() == manifest_pin,
             "ZTF_LOADER_MANIFEST_PIN")
        body = json.loads(raw, object_pairs_hook=from_pairs)
        need(type(body) is dict and set(body) == {"schema", "files"} and body["schema"] == SCHEMA and
             type(body["files"]) is list and body["files"], "ZTF_LOADER_MANIFEST")
        files = {manifest: (identity, stream)}
        sources, keys = {}, set()
        for row in body["files"]:
            need(type(row) is dict and set(row) == {"file", "bytes", "sha256"} and
                 isinstance(row["file"], str) and type(row["bytes"]) is int and
                 0 < row["bytes"] <= 1024 * 1024 and isinstance(row["sha256"], str) and
                 PIN.fullmatch(row["sha256"]), "ZTF_LOADER_MEMBER")
            rel = PurePosixPath(row["file"])
            need(len(rel.parts) == 2 and rel.parts[0] == "probe" and MEMBER.fullmatch(rel.name) and
                 rel.as_posix() == row["file"] and rel.suffix in {".py", ".cjs", ".js", ".json"},
                 "ZTF_LOADER_PATH")
            key = rel.as_posix().casefold()
            need(key not in keys, "ZTF_LOADER_MEMBER_ALIAS")
            keys.add(key)
            source = root.joinpath(*rel.parts)
            if source.parent not in dirs:
                dirs[source.parent] = inspect(source.parent, directory=True)
            prior, current = stack.enter_context(retained(source))
            contents = current.read(row["bytes"]+1)
            need(len(contents) == row["bytes"] and sha256(contents).hexdigest() == row["sha256"],
                 "ZTF_LOADER_MEMBER_PIN")
            files[source] = (prior, current)
            if rel.suffix == ".py" and rel.name != "dpapi-precedente.py":
                need(rel.stem.isidentifier() and rel.stem not in sys.modules, "ZTF_LOADER_MODULE")
                sources[rel.stem] = source, compile(contents, str(source), "exec", dont_inherit=True)
        need(ENTRY in sources and all("probe/" + name in keys for name in REQUIRED_NODE),
             "ZTF_LOADER_ENTRY")
        def confirm():
            need(all(p == inspect(path, directory=True) for path, p in dirs.items()) and
                 all(p == file_id(os.fstat(f.fileno())) == inspect(path)
                     for path, (p, f) in files.items()), "ZTF_LOADER_PACKAGE_DRIFT")
            return True

        confirm()
        finder = ReviewedModules(sources)
        sys.meta_path.insert(0, finder)
        try:
            yield (len(keys),confirm) if expose_guard else len(keys)
        finally:
            sys.meta_path.remove(finder)
            for name in sources:
                sys.modules.pop(name, None)


def main(argv):
    if len(argv) == 4 and argv[0] == "--verify":
        _, package, manifest_pin, mode = argv
        need(mode == "import-only", "ZTF_LOADER_ARGUMENTS")
        with open_package(Path(package), manifest_pin) as count:
            from dispatcher_sonda import run_service
            from launcher_orientamento import launch_orientation
            from padre_operativo import run_parent
            from handoff_osservatore import serve_observer_process
            need(all(callable(fun) for fun in (run_service,launch_orientation,run_parent,serve_observer_process)),
                 "ZTF_LOADER_ENTRY")
            print(json.dumps({"verifiedFiles": count, "rolesImported":["service","controller","parent","observer"],
                              "serviceStarted": False}))
        return 0
    need(len(argv) == 2 and all(PIN.fullmatch(pin) for pin in argv), "ZTF_LOADER_ARGUMENTS")
    for name in ("NODE_OPTIONS", "NODE_PATH"):
        os.environ.pop(name, None)
    with open_package(ROOT, argv[0]):
        from dispatcher_sonda import run_service
        return run_service(argv[1])


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
