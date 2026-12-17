"""Confirm the deployment token's inherited intent ACL on a temporary NTFS root."""
import ctypes as ct
from ctypes import wintypes as w
from hashlib import sha256
import json
from pathlib import Path
import runpy
import tempfile

here = Path(__file__).parent
ns = runpy.run_path(str(here/"deployment.py"))
pre_path = ns["PREFLIGHT"]/"preflight.py"
pre = ns["load"]("preflight_fixture", pre_path, ns["checked"](
    pre_path, "6ea170c5993b62411c49c9a41698b72d04f0ed94c7bc3489b5ceee992ed6ab65"))
assert ct.WinDLL("shell32").IsUserAnAdmin()
fixture = runpy.run_path(str(ns["FIXTURE"]/"replica_acl.py"))
deps = {name:fixture["get_module"](fixture["V465"], f"payload/{name}.py", pre["COMPONENTS"][name])
        for name in ("acl_bootstrap","custodia_r4","r4_access","intento")}
acl, files, access, intent = (deps[name] for name in ("acl_bootstrap","custodia_r4","r4_access","intento"))

with tempfile.TemporaryDirectory(prefix="mars-intent-fixture-",dir=here) as path:
    root = Path(path).resolve()/"protected"
    root.mkdir()
    security, kernel = (ct.WinDLL(name,use_last_error=True) for name in ("advapi32","kernel32"))
    conv, set_file = security.ConvertStringSecurityDescriptorToSecurityDescriptorW, security.SetFileSecurityW
    conv.argtypes = [w.LPCWSTR,w.DWORD,ct.POINTER(ct.c_void_p),ct.POINTER(w.ULONG)]
    conv.restype = w.BOOL
    set_file.argtypes = [w.LPCWSTR,w.DWORD,ct.c_void_p]
    set_file.restype = w.BOOL
    kernel.LocalFree.argtypes = [ct.c_void_p]
    kernel.LocalFree.restype = ct.c_void_p
    ptr = ct.c_void_p()
    assert conv("O:BAD:P(A;OICI;0x1f01ff;;;BA)(A;OICI;0x1f01ff;;;SY)",1,ct.byref(ptr),None)
    try:
        if not set_file(str(root),0x80000005,ptr):
            raise ct.WinError(ct.get_last_error())
    finally:
        kernel.LocalFree(ptr)
    with files["hold"](root,True,0x20001,3) as (h,ident):
        intent["acl_required"](acl["descriptor"](h,access["sid_text"]),3,True)
        plan = {"attempt":"bdb77fdc16f34fe98136f290772768da","bootId":24,
              "protectedRootIdentity":":".join(map(str,ident)),
              **dict(zip(intent["MANIFEST_FIELDS"], [c*64 for c in "abcdef"],strict=True))}
        pin = intent["create"](root,plan)
        leaf = root/"transition-intent.json"
        with files["hold"](leaf,False,0x80020000,1) as (h,_):
            view = acl["descriptor"](h,access["sid_text"])
            intent["acl_required"](view,16,False)
            assert intent["readback"](root,plan,acl["object_id"]) == pin
        try:
            intent["create"](root,plan)
        except FileExistsError:
            pass
        else:
            raise AssertionError("existing intent was replaced")
    assert pin == sha256(leaf.read_bytes()).hexdigest()
print(json.dumps({"inheritedIntentAclMatched":True,"administratorOwnerMatched":True,
                  "nonReplacementVerified":True,"scope":"NTFS_TEMPORARY_FIXTURE","scmChanged":False}))