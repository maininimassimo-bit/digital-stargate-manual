"""Replicated witness entry. Hold a verified duplicate while the witness signs."""
from hashlib import sha256
from pathlib import Path
import base64
import ctypes as ct
from ctypes import wintypes as w
import json
import os
import subprocess
import sys

NODE=Path(r"C:\Program Files\DSG-MARS-v12-Signer\node.exe")
files=Path("O:/BKL046-API-probe-R4-Custodia-Avvio-R18-20261208/release_custody.py")
NODE_PIN="b29e0c4f4f9ebcd1aabc5824a0ac8993b407733c3531d6f486bcc0f39051c484"
FILES_PIN="4445af66551a9986cc6cf50af049b63519e9f2fdea2a7054b032e77e553750cd"


def exact(path,pin):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError(f"WITNESS_PIN {path.name}")
    return raw


def bind(dll,name,args,res):
    fn=getattr(dll,name)
    fn.argtypes=args
    fn.restype=res
    return fn


def check(ok,reason):
    if not ok:
        raise ValueError(reason)


def verify_lock_object(api, scope, dll, handle, directory, leaf):
    final_path = bind(dll, "GetFinalPathNameByHandleW",
                      [w.HANDLE, w.LPWSTR, w.DWORD, w.DWORD], w.DWORD)

    def name(open_handle):
        value = ct.create_unicode_buffer(32768)
        size = final_path(open_handle, value, len(value), 0)
        check(0 < size < len(value), "WITNESS_LOCK_PATH_UNAVAILABLE")
        return Path(value.value)

    expected = name(directory) / leaf
    named = api.open(expected, 0x80, 7, 0)
    try:
        check(api.identity(named) == api.identity(handle), "WITNESS_NAMED_FILE_ID_MISMATCH")
    finally:
        api.close_handle(named)
    check(str(name(handle)) == str(expected), "WITNESS_LOCK_PATH_MISMATCH")
    file_info = api.info(handle, 1, scope["StandardInfo"])
    attrs = api.info(handle, 0, scope["BasicInfo"]).attributes
    check(file_info.links == 1 and file_info.size == 0 and not file_info.delete_pending and not file_info.directory
          and not attrs & 0x410, "WITNESS_LOCK_OBJECT_TYPE")


def main(package, folder, sender, created, inherited, volume, file_id, anchor, code_pin):
    workspace=Path(package).resolve(strict=True)
    root=Path(folder).resolve(strict=True)
    check(root.parent==workspace and root.name.startswith("replica-"),"WITNESS_FIXTURE_ROOT")
    check(int(sender)==os.getppid() and int(sender)!=os.getpid(),"WITNESS_PARENT_MISMATCH")
    check(int(inherited)>0,"WITNESS_HANDLE_REQUIRED")
    check(created.isascii() and created.isdecimal() and 1 <= len(created) <= 20
          and str(int(created))==created and 0 < int(created) < 2**64, "WITNESS_PARENT_CREATION_FORMAT")
    helper = workspace/"process-time.py"
    process_time = {"__name__":"witness_process_time"}
    exec(compile(exact(helper,"e4f8f4f63a48ee6c5c95ebaaef13fb1578e06e786675832ff016378e4263e0f2"),str(helper),"exec"),process_time)
    read_creation = process_time["creation_filetime"]
    exact(NODE,NODE_PIN)
    code=exact(workspace/"testimone.cjs",code_pin).decode("ascii")
    check(len(anchor)==64 and all(char in "0123456789abcdef" for char in anchor),"WITNESS_CONTEXT_PIN")
    source=exact(files,FILES_PIN)
    scope={"__name__":"witness_files_fixture"}
    exec(compile(source,str(files),"exec"),scope)
    api=scope["WindowsFiles"]()
    dll=ct.WinDLL("kernel32",use_last_error=True)
    parent_open=bind(dll,"OpenProcess",[w.DWORD,w.BOOL,w.DWORD],w.HANDLE)
    payload=sys.stdin.buffer.read(6501)
    check(0<len(payload)<=6500,"WITNESS_REQUEST_LIMIT")
    incoming=json.loads(payload)
    check(set(incoming)=={"intent","launch"},"WITNESS_REQUEST_FIELDS")
    raw=base64.b64decode(incoming["intent"],validate=True)
    launch=base64.b64decode(incoming["launch"],validate=True)
    check(0<len(raw)<=4096 and 0<len(launch)<=700,"WITNESS_REQUEST_LIMIT")
    parent=parent_open(0x101040,False,int(sender))
    if not parent:
        raise ct.WinError(ct.get_last_error())
    lock=w.HANDLE()
    try:
        with api.directory(root) as directory:
            attest(api, scope, dll, parent, lock, raw, root, sender, inherited,
                   volume, file_id, anchor, code, directory, int(created), read_creation, launch)
    finally:
        api.close_handle(parent)


def attest(api, scope, dll, parent, lock, raw, root, sender, inherited,
           volume, file_id, anchor, code, directory, created, read_creation, launch):
    current=bind(dll,"GetCurrentProcess",[],w.HANDLE)
    duplicate=bind(dll,"DuplicateHandle",[w.HANDLE,w.HANDLE,w.HANDLE,ct.POINTER(w.HANDLE),w.DWORD,w.BOOL,w.DWORD],w.BOOL)
    read_file=bind(dll,"ReadFile",[w.HANDLE,ct.c_void_p,w.DWORD,ct.POINTER(w.DWORD),ct.c_void_p],w.BOOL)
    wait=bind(dll,"WaitForSingleObject",[w.HANDLE,w.DWORD],w.DWORD)
    image=bind(dll,"QueryFullProcessImageNameW",[w.HANDLE,w.DWORD,w.LPWSTR,ct.POINTER(w.DWORD)],w.BOOL)
    pid=bind(dll,"GetProcessId",[w.HANDLE],w.DWORD)
    try:
        found=ct.create_unicode_buffer(32768)
        capacity=w.DWORD(len(found))
        check(image(parent,0,found,ct.byref(capacity)) and Path(found.value).resolve()==NODE.resolve(),
              "WITNESS_PARENT_IMAGE")
        check(pid(parent)==int(sender) and wait(parent,0)==258,"WITNESS_PARENT_EXIT")
        check(read_creation(parent)==created,"WITNESS_PARENT_CREATED_MISMATCH")
        if not duplicate(parent,int(inherited),current(),ct.byref(lock),0x100081,False,0):
            raise ct.WinError(ct.get_last_error())
        identity=api.identity(lock)
        check((str(identity[0]),identity[1].hex())==(volume,file_id),"WITNESS_LOCK_IDENTITY")
        verify_lock_object(api, scope, dll, lock, directory, "rq.lock")
        buf=ct.create_string_buffer(1)
        size=w.DWORD()
        ok=read_file(lock,buf,1,ct.byref(size),None)
        check((ok or ct.get_last_error()==38) and size.value==0,"WITNESS_LOCK_DATA")
        for access in (0x80000000,0x40000000,0x10000):
            try:
                contender=api.open(root/"rq.lock",access,7,0)
            except OSError as error:
                check(error.winerror==32,"WITNESS_LOCK_ACCESS")
            else:
                api.close_handle(contender)
                raise ValueError("WITNESS_LOCK_SHARED")
        observed=dict(contextSha256=anchor,creationFiletime=str(read_creation(parent)),
                      fileId=identity[1].hex(),pid=pid(parent),volume=str(identity[0]))
        finished=subprocess.run([str(NODE),"-e",code,"attest",str(root),anchor,
                                 base64.b64encode(launch).decode("ascii"),
                                 json.dumps(observed,sort_keys=True,separators=(",",":"))],
                                input=raw,capture_output=True,timeout=6)
        if finished.returncode:
            raise ValueError("WITNESS_DECISION_REJECTED "+finished.stderr.decode("utf8","replace"))
        check(wait(parent,0)==258 and read_creation(parent)==created and api.identity(lock)==identity,
              "WITNESS_CUSTODY_CHANGED")
        verify_lock_object(api, scope, dll, lock, directory, "rq.lock")
        sys.stdout.buffer.write(finished.stdout)
    finally:
        if lock.value:
            api.close_handle(lock)


if __name__=="__main__":
    main(*sys.argv[1:])