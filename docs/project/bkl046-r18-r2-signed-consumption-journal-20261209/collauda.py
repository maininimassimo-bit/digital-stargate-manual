"""Test retention of the single-use grant against exact same-object rollback in replica."""
import base64
import ctypes as ct
from ctypes import wintypes as w
from hashlib import sha256
import json
import msvcrt
import os
from pathlib import Path
import secrets
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parent
NODE=Path(r"C:\Program Files\DSG-MARS-v12-Signer\node.exe")
NODE_PIN="b29e0c4f4f9ebcd1aabc5824a0ac8993b407733c3531d6f486bcc0f39051c484"
API_PATH=Path("O:/BKL046-R18-R2-Custodia-ACL-Token-Ristretti-20261209/collauda.py")
API_PIN="a8f8035a223cdcf9fdc84d824dbb500f0d647ae9d365f710d953d11adf4408ce"
JS_PIN="07d70439b160aeb6a536338f7e5fb8d457144592e64753fc17c8a7359b43473a"


def pin(file,expected):
    raw=file.read_bytes()
    if sha256(raw).hexdigest()!=expected:
        raise ValueError(f"Pin differs: {file.name}")
    return raw


api={"__name__":"fixture_acl","__file__":str(API_PATH)}
exec(compile(pin(API_PATH,API_PIN),str(API_PATH),"exec"),api)
read_file=api["bind"](api["K"],"ReadFile",w.BOOL,w.HANDLE,api["POINTER"],
                      w.DWORD,ct.POINTER(w.DWORD),api["POINTER"])


def valid_folder(root):
    return root.parent==api["ANCHOR_PARENT"] and root.name.startswith("rq-rollback-log-")


def worker(action,folder,sid):
    if not valid_folder(folder):
        raise ValueError("Requires the isolated ledger directory")
    journal=folder/"journal.log"
    with api["role"](sid):
        if action=="read":
            fd=os.open(journal,os.O_RDONLY|os.O_BINARY)
            try:
                info=os.fstat(fd)
                handle=msvcrt.get_osfhandle(fd)
                buffer=ct.create_string_buffer(4097)
                actual=w.DWORD()
                api["must"](read_file(handle,buffer,len(buffer),ct.byref(actual),None))
                value=buffer.raw[:actual.value]
            finally:
                os.close(fd)
            if info.st_size!=len(value) or not 0<len(value)<=4096:
                raise ValueError("Journal size or type differs")
            return dict(bytes=base64.b64encode(value).decode("ascii"),
                        volume=str(info.st_dev),inode=str(info.st_ino))
        if action=="overwrite":
            return dict(win32=api["probe"](journal,2))
        if action in ("append","append-and-stop"):
            payload=sys.stdin.buffer.read(2001)
            if not 0<len(payload)<=2000:
                raise ValueError("Invalid fixture record size")
            stat=api["probe"](journal,4,payload=payload)
            if action=="append-and-stop" and stat==0:
                os._exit(74)
            return dict(win32=stat)
        raise ValueError("Unknown fixture action")


def exercise(mode):
    base=api["ANCHOR_PARENT"]
    sids=["S-1-5-21-"+"-".join(str(secrets.randbits(32)) for _ in range(3))+"-1001" for _ in range(2)]
    custodian,rq=sids
    with (tempfile.TemporaryDirectory(prefix="replica-",dir=ROOT) as local,
          tempfile.TemporaryDirectory(prefix="rq-rollback-log-",dir=base) as log,
          tempfile.TemporaryDirectory(prefix="rq-anchor-",dir=base) as permit_dir):
        work,journal_dir,grant=(Path(folder).resolve() for folder in (local,log,permit_dir))
        assert work.stat().st_dev!=journal_dir.stat().st_dev
        assert journal_dir.stat().st_dev==grant.stat().st_dev
        journal=journal_dir/"journal.log"
        pin(NODE,NODE_PIN)
        runner=ROOT/"registro.cjs"
        pin(runner,JS_PIN)

        def node(command,anchor="",payload=None):
            return subprocess.run([str(NODE),str(runner),command,str(journal_dir),str(grant),anchor],
                                  input=payload,capture_output=True,check=True,timeout=12).stdout

        journal.touch(exist_ok=False)
        identity=journal.stat()
        ids=dict(volume=str(identity.st_dev),inode=str(identity.st_ino))
        node("fixture",payload=json.dumps(ids,separators=(",",":")).encode("ascii"))
        api["protect"](journal_dir,api["owner_sid"](),custodian,rq,(0x1200A9,0x1200A9),inherit=True)
        api["protect"](journal,api["owner_sid"](),custodian,rq,(0x1200AD,0x1200A9))
        context=(journal_dir/"context.json").read_bytes()
        anchor=sha256(context).hexdigest()
        records=json.loads((journal_dir/"test-records.json").read_bytes())
        initial=journal.read_bytes()
        expected_enrolled=base64.b64decode(records["enrolled"],validate=True)+b"\n"
        assert initial==expected_enrolled

        def invoke(action,sid,payload=None):
            return subprocess.run([sys.executable,"-I","-S","-B",str(Path(__file__)),action,str(journal_dir),sid],
                                  input=payload,capture_output=True,timeout=12)

        def decision():
            data=invoke("read",rq)
            data.check_returncode()
            packet=json.loads(data.stdout)

            return json.loads(node("observe",anchor,json.dumps(packet,separators=(",",":")).encode("ascii")))

        def append(role,which="consumed",stop=False,partial=False):
            body=base64.b64decode(records[which],validate=True)
            data=body[:len(body)//2] if partial else body+b"\n"
            return invoke("append-and-stop" if stop else "append",role,data)

        expected_fresh=dict(status="READY",v8StorageCondition="ABSENT_READY",authenticatedEntries=1,retryAllowed=True)
        assert decision()==expected_fresh
        denied=append(rq)
        denied.check_returncode()
        assert json.loads(denied.stdout)==dict(win32=5) and journal.read_bytes()==initial
        denied=invoke("overwrite",rq)
        denied.check_returncode()
        assert json.loads(denied.stdout)==dict(win32=5)
        if mode=="fresh":
            assert decision()==expected_fresh
            return dict(mode=mode,result="READY",rqAppendAndOverwriteDenied=True)
        if mode=="crash-after-append":
            written=append(custodian,stop=True)
            assert written.returncode==74 and not written.stdout
        else:
            mapping={"foreign-signer":"foreign","foreign-context":"otherContext"}
            written=append(custodian,which=mapping.get(mode,"consumed"),partial=mode=="partial-append")
            written.check_returncode()
            assert json.loads(written.stdout)==dict(win32=0)

        state_before=journal.read_bytes()
        assert state_before.startswith(initial) and state_before!=initial
        if mode=="rollback-exact-object":
            ready=grant/"permit-ready.json"
            spent=grant/"permit-spent.json"
            old_identity=(ready.stat().st_dev,ready.stat().st_ino)
            old_bytes=ready.read_bytes()
            # Only the unrestricted fixture owner models the rollback.
            ready.rename(spent)
            for artifact in (work/"rq.intent",work/"rq.json",grant/"before-sign.intent"):
                artifact.write_bytes(b"fixture publication marker")
            (work/"rq.intent").unlink()
            (work/"rq.json").unlink()
            (grant/"before-sign.intent").unlink()
            spent.rename(ready)
            assert (ready.stat().st_dev,ready.stat().st_ino)==old_identity and ready.read_bytes()==old_bytes
            assert not spent.exists() and not (work/"rq.intent").exists() and not (work/"rq.json").exists()
        if mode=="duplicate-record":
            duplicate=append(custodian)
            duplicate.check_returncode()
            assert json.loads(duplicate.stdout)==dict(win32=0)
            state_before=journal.read_bytes()
        validated=mode in {"rollback-exact-object","crash-after-append"}
        expected="HOLD_AUTHENTICATED_CONSUMPTION" if validated else "HOLD_JOURNAL_REJECTED"
        one,two=decision(),decision()
        assert one==two and one["status"]==expected and one["v8StorageCondition"]=="ABSENT_READY"
        assert not one["retryAllowed"] and journal.read_bytes()==state_before
        return dict(mode=mode,result=expected,baselineV8StorageCondition="ABSENT_READY",
                    sameObjectRestored=mode=="rollback-exact-object",evidencePreserved=True,
                    independentReadbacks=2,exitCode=74 if mode=="crash-after-append" else None,
                    retryAllowed=False)


def main():
    if os.environ.get("COMPUTERNAME","").upper()!="DSG-SHARED" or not api["unprivileged"]():
        raise ValueError("Requires ordinary DSG-Shared context")
    modes=("fresh","crash-after-append","rollback-exact-object","partial-append",
           "duplicate-record","foreign-signer","foreign-context")
    return dict(schema="BKL046_R18_R2_APPEND_ONLY_ROLLBACK_FIXTURE_V1",cases=[exercise(mode) for mode in modes],
                sameAccountCooperativeRoles=True,rqSignInvoked=False,nativeExecutions=0,productionQualified=False,
                canonicalRegistryAccessed=False,admissionRequested=False,pixInsightStarted=False)


if __name__=="__main__":
    result=worker(sys.argv[1],Path(sys.argv[2]).resolve(strict=True),sys.argv[3]) if len(sys.argv)>1 else main()
    print(json.dumps(result,sort_keys=True,indent=2))
