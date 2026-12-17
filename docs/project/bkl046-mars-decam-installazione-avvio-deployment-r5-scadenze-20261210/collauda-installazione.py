"""Qualify the signer installation layout and restriction matrix on NTFS."""
from contextlib import ExitStack
import ctypes as ct
from ctypes import wintypes as w
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
import tempfile


ROOT=Path(__file__).resolve().parent
API=runpy.run_path(str(ROOT/"installa-inattivo.py"))
SHIP,ACCESS,SCM=(API["load"](API[name]) for name in ("SHIP","ACCESS","SCM"))
REFERENCE=ROOT.parent/"BKL046-MARS-DECam-Accesso-Processi-SCM-V4-20261210/collauda.py"
assert sha256(REFERENCE.read_bytes()).hexdigest()=="7a6cbbb61c64f1ce6adad9921fa8294d950c825f13320008e7a8e811b58ab97f"
WIN=runpy.run_path(str(REFERENCE))
P=ct.c_void_p
SCM["NAME"]=API["SERVICE"]


def ask(file,principal,allowed,forbidden):
    with ExitStack() as stack:
        sid,desc=P(),P()
        WIN["checked"](ACCESS["parse_sid"](principal,ct.byref(sid)))
        stack.callback(ACCESS["free"],sid)
        token=WIN["restrictive_token"](stack,sid)
        read=ACCESS["api"](ACCESS["security"],"GetNamedSecurityInfoW",
                           [w.LPWSTR,w.DWORD,w.DWORD,P,P,P,P,ct.POINTER(P)],w.DWORD)
        ACCESS["error_code"](read(str(file),1,7,None,None,None,None,ct.byref(desc)))
        stack.callback(ACCESS["free"],desc)
        check=ACCESS["api"](ACCESS["security"],"AccessCheck",[
            P,w.HANDLE,w.DWORD,ct.POINTER(WIN["GenericMapping"]),P,ct.POINTER(w.DWORD),
            ct.POINTER(w.DWORD),ct.POINTER(w.BOOL)],w.BOOL)
        mapping=WIN["GenericMapping"](0x120089,0x120116,0x1200a0,0x1f01ff)

        def permits(mask):
            buffer=ct.create_string_buffer(1024)
            count,result,status=w.DWORD(len(buffer)),w.DWORD(),w.BOOL()
            WIN["checked"](check(desc,token,mask,ct.byref(mapping),buffer,ct.byref(count),
                                  ct.byref(result),ct.byref(status)))
            return bool(status.value) and result.value==mask

        for mask in allowed:
            assert permits(mask),(file.name,hex(mask))
        for mask in forbidden:
            assert not permits(mask),(file.name,hex(mask))


def refusal(action,reason):
    try:
        action()
    except ValueError as error:
        assert str(error)==reason,str(error)
    else:
        raise AssertionError(reason)


if __name__=="__main__":
    owner,=sys.argv[1:]
    files=API["material"]()
    reader=API["DEPLOYMENT"]
    runtime=next(relative for relative in files if relative.name=="dispatcher.py" and "Dispatch-Deployment" in str(relative))
    with ExitStack() as stack:
        parent=Path(stack.enter_context(tempfile.TemporaryDirectory(prefix="decam-deploy-install-")))
        output=Path(stack.enter_context(tempfile.TemporaryDirectory(prefix="decam-deploy-store-",dir="O:/")))
        service=stack.enter_context(SCM["opened"]())
        before=SCM["snapshot"](service)
        assert before["name"]==API["SERVICE"] and before["pid"]==0 and before["sidType"]==3 and before["state"]==1

        def unchanged():
            assert SCM["snapshot"](service)==before

        def verify_stage(root,issuance):
            no_acl=[0x40000,0x80000]
            no_create=[2,4,0x10000]
            for leaf in (root,root/"inbox",root/"policy.json",root/runtime):
                ask(leaf,reader,[0x1200a9],no_create+no_acl)
            for leaf in (root/"outbox",issuance):
                ask(leaf,reader,[0x1200ab],[4,0x10000,0x40]+no_acl)
            response=root/"outbox"/"fixture.bin"
            record=issuance/"fixture.bin"
            try:
                response.write_bytes(b"fixture")
                record.write_bytes(b"fixture")
                ask(response,reader,[0x13019f],no_acl)
                ask(record,reader,[0x12019f],[0x10000]+no_acl)
                ask(root/"outbox","S-1-5-80-1971840987-1227746385-4222169090-3446975832-2680377562",[],[2,0x120089])
            finally:
                response.unlink(missing_ok=True)
                record.unlink(missing_ok=True)

        kwargs=dict(parent=parent,output=output,files=files,owner=owner,reader=reader,ship=SHIP,api=ACCESS,
                    still_stopped=unchanged,verify_stage=verify_stage)
        result=API["stage"](**kwargs)
        installed=parent/API["DESTINATION"]
        assert installed.is_dir() and sorted(leaf.name for leaf in installed.iterdir())==["inbox","outbox","policy.json","runtime"]
        refusal(lambda:API["stage"](**kwargs),"DECAM_DEPLOYMENT_INSTALL_ALREADY_EXISTS")
        unchanged()
        assert not Path("C:/ProgramData/DSG-DECam-V4/deployment-r5").exists()
        result.update(scopedNtfsAccess=True,restrictedNtfsAccessCheck=True,alreadyInstalledRefused=True,
                      commissioningServiceUnchanged=True,productionInstalled=False)
    print(json.dumps(result,indent=2))