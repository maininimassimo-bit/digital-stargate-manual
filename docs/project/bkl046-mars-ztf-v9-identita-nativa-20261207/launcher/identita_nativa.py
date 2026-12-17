"""Publish and independently verify the native process descended from the R4 parent."""
import ctypes as ct
from ctypes import wintypes as w
from hashlib import file_digest
import json
import os
from pathlib import Path
import re

from avvio_produzione import EXECUTABLE,EXECUTABLE_SHA256
from conferma import require,wire
from custodia import write_once
from fonte_r4 import ProcessWitness,from_pairs,identity,kernel,open_record,record_identity
from pipe_firmatario import verified_scope

LEAF="native-original.json"
SCHEMA="BKL046_ZTF_NATIVE_ORIGINAL_V1"
INVALID=ct.c_void_p(-1).value
ERROR_NO_MORE_FILES=18
TIME_PIN=re.compile(r"[1-9][0-9]{0,19}")


class ProcessEntry(ct.Structure):
    _fields_=[("size",w.DWORD),("usage",w.DWORD),("pid",w.DWORD),("heap",ct.c_size_t),
              ("module",w.DWORD),("threads",w.DWORD),("parent",w.DWORD),
              ("basePriority",w.LONG),("flags",w.DWORD),("image",w.WCHAR*260)]


snapshot=kernel.CreateToolhelp32Snapshot
snapshot.argtypes=(w.DWORD,w.DWORD)
snapshot.restype=w.HANDLE
first=kernel.Process32FirstW
next_process=kernel.Process32NextW
for function in (first,next_process):
    function.argtypes=(w.HANDLE,ct.POINTER(ProcessEntry))
    function.restype=w.BOOL
image_name=kernel.QueryFullProcessImageNameW
image_name.argtypes=(w.HANDLE,w.DWORD,w.LPWSTR,ct.POINTER(w.DWORD))
image_name.restype=w.BOOL


def child_with_image(witness,parent,executable):
    parent.check()
    witness.check()
    require(witness.session==parent.session and witness.creation>parent.creation and witness.pid!=parent.pid,
            "ZTF_NATIVE_ORIGINAL_ANCESTRY")
    path=ct.create_unicode_buffer(32768)
    count=w.DWORD(len(path))
    if not image_name(witness.handle,0,path,ct.byref(count)):
        raise ct.WinError(ct.get_last_error())
    require(Path(path.value)==executable,"ZTF_NATIVE_ORIGINAL_IMAGE")
    handle=snapshot(2,0)
    if handle==INVALID:
        raise ct.WinError(ct.get_last_error())
    try:
        row=ProcessEntry()
        row.size=ct.sizeof(row)
        found=first(handle,ct.byref(row))
        while found and row.pid!=witness.pid:
            found=next_process(handle,ct.byref(row))
        if not found and ct.get_last_error()!=ERROR_NO_MORE_FILES:
            raise ct.WinError(ct.get_last_error())
        require(found and row.parent==parent.pid,"ZTF_NATIVE_ORIGINAL_ANCESTRY")
    finally:
        kernel.CloseHandle(handle)
    parent.check()
    witness.check()


def verify_original(original,parent,executable):
    require(type(original) is dict and set(original)=={"pid","creationFiletime","session"} and
            type(original["pid"]) is int and original["pid"]!=parent.pid and
            isinstance(original["creationFiletime"],str) and TIME_PIN.fullmatch(original["creationFiletime"]),
            "ZTF_NATIVE_ORIGINAL_RECORD")
    witness=ProcessWitness(original["pid"],int(original["creationFiletime"]),original["session"])
    try:
        child_with_image(witness,parent,executable)
    finally:
        witness.close()


def _bind_material(work,authority,executable,image_sha256):
    scope=verified_scope(authority.read())
    parent=authority.original
    require(parent.pid==scope["originalParentPid"] and parent.session==scope["session"],
            "ZTF_NATIVE_ORIGINAL_PARENT")
    root=Path(work)
    require(root.is_absolute() and root.drive=="O:" and root.name==scope["reservation"] and
            root.resolve(strict=True)==root,"ZTF_NATIVE_ORIGINAL_DIRECTORY")
    chain={path:identity(path,directory=True) for path in (root,*root.parents)}
    image_pin=identity(executable)
    with open_record(executable) as stream:
        require(file_digest(stream,"sha256").hexdigest()==image_sha256 and
                record_identity(os.fstat(stream.fileno()))==image_pin and identity(executable)==image_pin,
                "ZTF_NATIVE_ORIGINAL_IMAGE_PIN")

    def guard():
        require(authority.read()==scope and identity(executable)==image_pin and
                all(identity(path,directory=True)==old for path,old in chain.items()),
                "ZTF_NATIVE_ORIGINAL_CUSTODY")

    return scope,parent,root/LEAF,guard


def publish_original(work,authority,original,*,executable=EXECUTABLE,image_sha256=EXECUTABLE_SHA256):
    scope,parent,target,guard=_bind_material(work,authority,executable,image_sha256)
    guard()
    verify_original(original,parent,executable)
    payload=wire(dict(schema=SCHEMA,admission=scope,executableSha256=image_sha256,original=original))
    write_once(target,payload)
    with open_record(target) as stream:
        require(stream.read(2049)==payload,"ZTF_NATIVE_ORIGINAL_READBACK")
    guard()


def bind_original_reader(work,authority,*,executable=EXECUTABLE,image_sha256=EXECUTABLE_SHA256):
    scope,parent,target,guard=_bind_material(work,authority,executable,image_sha256)
    initial=None

    def read_original():
        nonlocal initial
        guard()
        prior=identity(target)
        with open_record(target) as stream:
            raw=stream.read(2049)
            require(0<len(raw)<=2048 and prior==identity(target)==record_identity(os.fstat(stream.fileno())),
                    "ZTF_NATIVE_ORIGINAL_FILE")
            row=json.loads(raw,object_pairs_hook=from_pairs)
            require(type(row) is dict and wire(row)==raw and
                set(row)=={"schema","admission","executableSha256","original"} and
                row["schema"]==SCHEMA and row["admission"]==scope and row["executableSha256"]==image_sha256,
                "ZTF_NATIVE_ORIGINAL_RECORD")
            require(initial is None or initial==(prior,raw),"ZTF_NATIVE_ORIGINAL_DRIFT")
            verify_original(row["original"],parent,executable)
            guard()
            require(prior==identity(target)==record_identity(os.fstat(stream.fileno())),"ZTF_NATIVE_ORIGINAL_FILE")
            initial=(prior,raw)
            return dict(row["original"])
    return read_original
