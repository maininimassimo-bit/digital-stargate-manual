"""Exercise the receipt journal across independent Windows processes."""
from base64 import b64decode,b64encode
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from time import monotonic,sleep

ROOT=Path(__file__).parent
sys.path.insert(0,str(ROOT))
from custodia import commit_receipt,digest

NODE=Path("C:/Program Files/DSG-MARS-v12-Signer/node.exe")
SUBJECT="accfec588da141221ce1ada16b37a9ab59131624e4b42f8dc73cedaa0b461478"


def run_node(mode,frame=None):
    cmd=[str(NODE),str(ROOT/"verifica-ricevuta.cjs"),mode]
    result=subprocess.run(cmd,input=frame,capture_output=True,check=True,timeout=8,
                          creationflags=subprocess.CREATE_NO_WINDOW)
    assert not result.stderr
    return result.stdout


def fixture(role,root,stop):
    package=json.loads(sys.stdin.buffer.readline())
    policy=b64decode(package["policy"],validate=True)
    label=role.lower()
    body=b"{}" if stop=="different-body" else b64decode(package[label+"Body"],validate=True)
    def sign():
        with (root/"signer-calls.txt").open("ab") as stream:
            stream.write(b"invoked\n")
            stream.flush()
            os.fsync(stream.fileno())
        return b64decode(package[label+"Receipt"],validate=True)
    def verify(raw,expected):
        data=dict(role=role,policy=package["policy"],policySha256=digest(policy),
                  expected=b64encode(expected).decode(),receipt=b64encode(raw).decode(),
                  arbReceipt=package["arbReceipt"])
        try:
            return run_node("verify",json.dumps(data).encode())==b"PASS"
        except subprocess.CalledProcessError:
            return False
    def checkpoint(stage):
        if stop==stage:
            os._exit(37)
        if stop=="hold" and stage=="intent":
            (root/"locked").write_text("held",encoding="ascii")
            limit=monotonic()+15
            while not (root/"finish").exists():
                if monotonic()>limit:
                    raise RuntimeError("CONTENTION_FIXTURE_DEADLINE")
                sleep(.04)
    try:
        status,raw=commit_receipt(root,role=role,policy_sha256=digest(policy),subject_sha256=SUBJECT,
            body_raw=body,issue=sign,verify=verify,checkpoint=checkpoint)
        print(json.dumps(dict(status=status,sha256=digest(raw))))
    except ValueError as exc:
        print(json.dumps(dict(status="REFUSED",reason=str(exc))))


def main(root,output):
    assert os.environ["COMPUTERNAME"].upper()=="DSG-SHARED" and root.drive=="O:" and root.resolve()==root
    assert digest(NODE.read_bytes())=="b29e0c4f4f9ebcd1aabc5824a0ac8993b407733c3531d6f486bcc0f39051c484"
    package=run_node("fixture")
    expected=json.loads(package)
    def launch(folder,role="ARB",stop="none"):
        return [sys.executable,"-I","-S","-B",str(Path(__file__)),"child",role,str(folder),stop]
    def call(folder,role="ARB",stop="none",forced_exit=False):
        result=subprocess.run(launch(folder,role,stop),input=package,capture_output=True,timeout=22,
            creationflags=subprocess.CREATE_NO_WINDOW)
        if result.stderr:
            sys.stderr.buffer.write(result.stderr)
        assert not result.stderr
        if forced_exit:
            assert result.returncode==37 and not result.stdout
            return
        assert result.returncode==0
        return json.loads(result.stdout)
    def check(folder,role,expected_state):
        want=digest(b64decode(expected[role.lower()+"Receipt"],validate=True))
        assert call(folder,role)==dict(status=expected_state,sha256=want)
    def reject(folder,reason,role="ARB",stop="none"):
        assert call(folder,role,stop)==dict(status="REFUSED",reason=reason)
    def calls(folder):
        p=folder/"signer-calls.txt"
        return len(p.read_bytes().splitlines()) if p.exists() else 0
    with tempfile.TemporaryDirectory(prefix="r18-receipt-journal-",dir=root) as name:
        lab=Path(name)
        assert lab.resolve().parent==root
        folders={key:lab/key for key in ("regular","after-intent","after-stage","after-publish",
                                          "tampered","partial","concurrent","rq")}
        for folder in folders.values():
            folder.mkdir()
        fo=folders
        check(fo["regular"],"ARB","ISSUED")
        check(fo["regular"],"ARB","EXISTING")
        reject(fo["regular"],"R18_JOURNAL_INTENT_MISMATCH",stop="different-body")
        assert calls(fo["regular"])==1
        call(fo["after-intent"],stop="intent",forced_exit=True)
        reject(fo["after-intent"],"R18_JOURNAL_INTENT_WITHOUT_RECEIPT")
        assert calls(fo["after-intent"])==0
        call(fo["after-stage"],stop="staged",forced_exit=True)
        check(fo["after-stage"],"ARB","RECOVERED")
        check(fo["after-stage"],"ARB","EXISTING")
        assert calls(fo["after-stage"])==1
        call(fo["after-publish"],stop="published",forced_exit=True)
        check(fo["after-publish"],"ARB","EXISTING")
        assert calls(fo["after-publish"])==1
        call(fo["tampered"],stop="staged",forced_exit=True)
        next(fo["tampered"].glob("*-staged.json")).write_bytes(b"{}")
        reject(fo["tampered"],"R18_JOURNAL_RECEIPT_INVALID")
        assert not list(fo["tampered"].glob("*-receipt.json")) and calls(fo["tampered"])==1
        call(fo["partial"],stop="intent",forced_exit=True)
        p=next(fo["partial"].glob("*-intent.json"))
        p.with_name(p.name.replace("-intent.json","-staged.writing")).write_bytes(b"{")
        reject(fo["partial"],"R18_JOURNAL_PARTIAL_WRITE")
        assert calls(fo["partial"])==0
        folder=fo["concurrent"]
        with subprocess.Popen(launch(folder,stop="hold"),stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW) as first:
            first.stdin.write(package)
            first.stdin.close()
            try:
                limit=monotonic()+12
                while not (folder/"locked").exists() and first.poll() is None and monotonic()<limit:
                    sleep(.04)
                assert (folder/"locked").exists()
                reject(folder,"R18_JOURNAL_BUSY")
            finally:
                (folder/"finish").write_text("continue",encoding="ascii")
            assert first.wait(timeout=20)==0 and not first.stderr.read()
            assert json.loads(first.stdout.read())["status"]=="ISSUED"
        check(folder,"ARB","EXISTING")
        assert calls(folder)==1
        check(fo["rq"],"RQ","ISSUED")
        check(fo["rq"],"RQ","EXISTING")
        assert calls(fo["rq"])==1
    result=dict(schema="BKL046_R18_R2_RECEIPT_JOURNAL_NTFS_REPLICA_V1",checks={
        "existingReadWithoutVault":True,"crashBeforeReceiptHeld":True,"durableStageRecovered":True,
        "crashAfterPublishExisting":True,"tamperedStageRefused":True,"incompleteWriteHeld":True,
        "simultaneousWriterRefused":True,"differentRequestRefused":True,
        "rqLinkedToVerifiedArb":True},ephemeralSignaturesVerified=True,actualServiceToken=False,
        productionReceiptsIssued=False,canonicalRegistryAccessed=False,nativeAdmissionRequested=False)
    with output.open("x", encoding="utf-8",newline="\n") as writer:
        writer.write(json.dumps(result,sort_keys=True,indent=2)+"\n")
    print(json.dumps(result,sort_keys=True))


if __name__=="__main__":
    if len(sys.argv)==5 and sys.argv[1]=="child":
        fixture(sys.argv[2],Path(sys.argv[3]),sys.argv[4])
    else:
        main(*map(Path,sys.argv[1:]))