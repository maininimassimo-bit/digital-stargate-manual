"""Stage the inactive deployment signer and its NTFS compartments."""
from contextlib import ExitStack
import ctypes as ct
from ctypes import wintypes as w
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
from uuid import uuid4
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parent
BASE = ROOT.parent
PACKAGE = BASE / "BKL046-MARS-DECam-Deployment-SCM-R5-Scadenze-20261210"
MANIFEST_PIN = "1e55fb36c207c5ccecd978bda17c7bfba5dcaf6188b6d1c33a911738a779f64c"
ARCHIVE_PIN = "64610d62e7f528e80e2cbe9b9b3ed87eb04762b80f80a67781b72633d22550d6"
DEPLOYMENT = "S-1-5-80-1971840987-1227746385-4222169090-3446975832-2680377561"
SERVICE = "DSGDecamV4Deployment"
STORE = "deployment-issuance-r5"
DESTINATION = "deployment-r5"
SHIP = ("BKL046-MARS-DECam-Consegna-SCM-R5-20261210/consegna-protetta.py",
        "cbf9870a25cfa963a68ea6e6721e76cb71dd26cb16cd12dcefb3946155d08f06")
SCM = ("BKL046-MARS-DECam-Legame-SCM-V4-20261210/scm.py",
       "4efac1c8bd4a7bfafab11f372f9d50a8204306828ca423dcbd25c5008a1b3fc0")
ACCESS = ("BKL046-MARS-DECam-Accesso-Processi-SCM-V4-20261210/accesso.py",
          "655cbd06c9a03f0e740d04a1456c95d0e523e4a27e6129ac943eab2ae435e37b")
BUILDER = ("BKL046-MARS-DECam-Pacchetto-Deployment-SCM-R5-20261210/pacchetto.py",
           "055d7e2be8c1ff5484e5baacbacc78bfd2c570123d9f3d18f174c6aa580c22a1")


def need(test,label):
    if not test:
        raise ValueError(label)


def read(path,pin):
    need(path.resolve(strict=True)==path,"DECAM_DEPLOYMENT_INSTALL_PATH")
    raw=path.read_bytes()
    need(sha256(raw).hexdigest()==pin,"DECAM_DEPLOYMENT_INSTALL_PIN")
    return raw


def load(spec):
    leaf,pin=spec
    path=BASE/leaf
    raw=read(path,pin)
    module={"__name__":"pinned_deployment_install","__file__":str(path)}
    exec(compile(raw,str(path),"exec"),module)
    return module


def sddl(owner,reader,zone):
    common=f"O:{owner}D:P(A;OICI;FA;;;SY)(A;OICI;FA;;;{owner})"
    if zone in ("install","inbox"):
        return common+f"(A;OICI;0x1200a9;;;{reader})"
    need(zone in ("outbox","issuance"),"DECAM_DEPLOYMENT_INSTALL_ZONE")
    child="0x13019f" if zone=="outbox" else "0x12019f"
    return common+f"(A;;0x1200ab;;;{reader})(A;OIIO;{child};;;{reader})(A;OIIO;{child};;;S-1-3-4)"


P=ct.c_void_p


class Attributes(ct.Structure):
    _fields_=[("length",w.DWORD),("descriptor",P),("inherit_handle",w.BOOL)]


def descriptor(api,text,stack):
    raw=P()
    convert=api["api"](api["security"],"ConvertStringSecurityDescriptorToSecurityDescriptorW",
                       [w.LPCWSTR,w.DWORD,ct.POINTER(P),ct.POINTER(w.ULONG)],w.BOOL)
    if not convert(text,1,ct.byref(raw),None):
        raise ct.WinError(ct.get_last_error())
    stack.callback(api["free"],raw)
    return raw


def create(path,text,api):
    create_directory=api["api"](api["kernel"],"CreateDirectoryW",[w.LPCWSTR,ct.POINTER(Attributes)],w.BOOL)
    with ExitStack() as stack:
        raw=descriptor(api,text,stack)
        attrs=Attributes(ct.sizeof(Attributes),raw,False)
        if not create_directory(str(path),ct.byref(attrs)):
            raise ct.WinError(ct.get_last_error())


def verify_acl(handle,text,api):
    with ExitStack() as stack:
        expected=descriptor(api,text,stack)
        actual,acl,owner,wanted_acl,wanted_owner=[P() for _ in range(5)]
        api["error_code"](api["get_info"](handle,1,5,ct.byref(owner),None,ct.byref(acl),None,ct.byref(actual)))
        stack.callback(api["free"],actual)
        owner_of=api["api"](api["security"],"GetSecurityDescriptorOwner",
                           [P,ct.POINTER(P),ct.POINTER(w.BOOL)],w.BOOL)
        dacl_of=api["api"](api["security"],"GetSecurityDescriptorDacl",
                          [P,ct.POINTER(w.BOOL),ct.POINTER(P),ct.POINTER(w.BOOL)],w.BOOL)
        control=api["api"](api["security"],"GetSecurityDescriptorControl",
                          [P,ct.POINTER(w.WORD),ct.POINTER(w.DWORD)],w.BOOL)
        present,defaulted,flags,revision=w.BOOL(),w.BOOL(),w.WORD(),w.DWORD()
        need(owner_of(expected,ct.byref(wanted_owner),ct.byref(defaulted)) and
             dacl_of(expected,ct.byref(present),ct.byref(wanted_acl),ct.byref(defaulted)) and present.value and
             control(actual,ct.byref(flags),ct.byref(revision)) and flags.value&0x1000 and
             all((owner,wanted_owner,acl,wanted_acl)),"DECAM_DEPLOYMENT_INSTALL_DACL")
        need(ct.string_at(owner,api["sid_length"](owner))==ct.string_at(wanted_owner,api["sid_length"](wanted_owner))
             and api["aces"](acl)==api["aces"](wanted_acl),"DECAM_DEPLOYMENT_INSTALL_DACL")


def material():
    freeze=read(PACKAGE/"manifest-runtime.json",MANIFEST_PIN)
    raw=read(PACKAGE/"deployment-runtime.zip",ARCHIVE_PIN)
    compiler=load(BUILDER)
    compiler["verify_external"]()
    count=compiler["verify"](freeze,raw)
    with ZipFile(BytesIO(raw)) as archive:
        files={Path("runtime",*leaf.split("/")):archive.read(leaf) for leaf in archive.namelist()}
    need(len(files)==count+1,"DECAM_DEPLOYMENT_INSTALL_ARCHIVE")
    return files


def write_once(path,raw):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open("xb") as target:
        target.write(raw)
        target.flush()
        os.fsync(target.fileno())
    need(path.read_bytes()==raw,"DECAM_DEPLOYMENT_INSTALL_READBACK")


def stage(*,parent,output,files,owner,reader,ship,api,still_stopped,verify_stage):
    live=parent/DESTINATION
    issuance=output/STORE
    need(not os.path.lexists(live) and not os.path.lexists(issuance),"DECAM_DEPLOYMENT_INSTALL_ALREADY_EXISTS")
    pending=parent/(".deployment-r5-"+uuid4().hex)
    with ExitStack() as stack:
        fences=[stack.enter_context(ship["retained"](root))[1] for root in (parent,output)]
        still_stopped()
        for leaf,zone in ((pending,"install"),(pending/"inbox","inbox"),(pending/"outbox","outbox")):
            create(leaf,sddl(owner,reader,zone),api)
        for relative,data in sorted(files.items()):
            need(not relative.is_absolute() and ".." not in relative.parts and relative.parts[0]=="runtime",
                 "DECAM_DEPLOYMENT_INSTALL_MEMBER")
            write_once(pending/relative,data)
        create(issuance,sddl(owner,reader,"issuance"),api)
        with ship["retained"](issuance) as (store_handle,store_fence):
            info=issuance.lstat()
            identity=f"{info.st_dev}:{info.st_ino}:{info.st_birthtime_ns}"
            policy=(json.dumps({"schema":"BKL046_DECAM_DEPLOYMENT_POLICY_R5_V1","consumptionIdentity":identity},
                               sort_keys=True,separators=(",",":"))+"\n").encode("ascii")
            write_once(pending/"policy.json",policy)

            def verify(path):
                for leaf,zone in ((path,"install"),(path/"inbox","inbox"),(path/"outbox","outbox")):
                    with ship["retained"](leaf) as (handle,confirm):
                        verify_acl(handle,sddl(owner,reader,zone),api)
                        confirm()
                verify_acl(store_handle,sddl(owner,reader,"issuance"),api)
                store_fence()
                need(all((path/name).read_bytes()==raw for name,raw in files.items()) and
                     (path/"policy.json").read_bytes()==policy,"DECAM_DEPLOYMENT_INSTALL_VERIFICATION")
                still_stopped()
                for confirm in fences:
                    confirm()

            verify(pending)
            verify_stage(pending,issuance)
            pending.rename(live)
            verify(live)
    return {"installedFiles":len(files)+1,"runtimeManifestSha256":MANIFEST_PIN,
            "policySha256":sha256(policy).hexdigest(),"serviceStarted":False,"serviceConfigurationChanged":False,
            "admissionRequested":False,"pixInsightStarted":False}
