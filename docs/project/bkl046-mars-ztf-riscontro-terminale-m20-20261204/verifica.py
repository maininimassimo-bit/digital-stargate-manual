import ctypes
from ctypes import wintypes
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from uuid import uuid4

STORE,CUSTODY,WINDOWS,SCRATCH=map(Path,sys.argv[1:])
OPERATION="BKL046_MARS_ZTF_ORION_M20_PAIR_SPFC_MGC"
ATLAS="ac1e1ef999c63e82aa8c2b1630f229e61deb3d704fcd48cff06ad3f828620f19"
CUSTODY_PIN="34055c22e78753f2c496ca80ef7aeb5fea26be1ca7b1b4d71c6992f935277d90"
WINDOWS_PIN="8af29ef24395b2a8c3d053a9000eb4d4a4a86425ff953c50e9bce74f3ea1797d"
INPUT_PIN="41ec073f4050587a5e672f06771329ab8434ff9e9b368f9bbb6b0a00c0ebbe4e"
CONTINUATION_PIN="18c95db47de04c032b253421be33be071d7f6dc7982e3b6a66f1b16e0e0a2f7e"


def sha(raw):
    return sha256(raw).hexdigest()


def read(path,pin):
    raw=path.read_bytes()
    if sha(raw)!=pin:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def verify_terminal(expected, receipt, artifacts, verify_review):
    if any(type(receipt.get(key)) is not type(value) or receipt[key]!=value for key,value in expected.items()):
        raise ValueError("M20_SCOPE_DIFFERS")
    if (expected.get("operation")!=OPERATION or expected.get("field")!="M20" or expected.get("atlasSha256")!=ATLAS
            or expected.get("channel")!="R" or expected.get("stage")!="POST_SPFC_BEFORE_MGC"
            or type(expected.get("processCreationFiletime")) is not int or expected["processCreationFiletime"] <= 0
            or not re.fullmatch(r"[a-f0-9]{64}",expected.get("continuationStartSha256",""))):
        raise ValueError("M20_EXPECTED_SCOPE_INVALID")
    if receipt.get("attempted") is not True:
        return "INCONCLUSIVE_MISSING_ATTEMPT"
    start,end=receipt.get("startOrdinal"),receipt.get("endOrdinal")
    if type(start) is not int or type(end) is not int or not 1<=start<end:
        raise ValueError("M20_ORDINALS_INVALID")
    before, after = artifacts["before"], artifacts["after"]
    if before["identity"]==after["identity"]:
        raise ValueError("M20_SNAPSHOTS_ALIAS")
    for kind in ("before","after","console"):
        raw=artifacts[kind]["bytes"]
        declared=receipt["artifacts"][kind]
        if (type(raw) is not bytes or type(declared["byteLength"]) is not int
                or len(raw)!=declared["byteLength"] or sha(raw)!=declared["sha256"]):
            raise ValueError("M20_ARTIFACT_PIN_DIFFERS:"+kind)
    if before["bytes"]!=after["bytes"]:
        return "UNEXPECTED_REFERENCE_CHANGE"
    if receipt.get("treatmentPublished") is True:
        return "UNEXPECTED_TREATMENT_PUBLICATION"
    if receipt.get("modelValid") is True or receipt.get("unexpectedModelFile") is True:
        return "UNEXPECTED_MODEL_OUTCOME"
    if any(receipt.get(key) is not False for key in ("treatmentPublished","modelValid","unexpectedModelFile")):
        return "INCONCLUSIVE_MISSING_MODEL_OR_PUBLICATION_STATE"
    console=artifacts["console"]["bytes"]
    review=receipt.get("independentDiagnostic")
    if not console or review is None:
        return "INCONCLUSIVE_MISSING_DIAGNOSTIC"
    if review.get("classification")!="EXPLICIT_NO_ATLAS_COVERAGE":
        return "INCONCLUSIVE_FAILURE_REASON"
    offset,length=review.get("offset"),review.get("length")
    if type(offset) is not int or type(length) is not int or offset<0 or length<1 or offset+length>len(console):
        raise ValueError("M20_DIAGNOSTIC_SLICE")
    excerpt=console[offset:offset+length]
    if (review.get("consoleSha256")!=sha(console) or review.get("excerptSha256")!=sha(excerpt) or
            verify_review(expected, {"startOrdinal":start,"endOrdinal":end}, review, excerpt) is not True):
        raise ValueError("M20_DIAGNOSTIC_REVIEW_UNVERIFIED")
    return "NO_COVERAGE_EVIDENCE_READY_FOR_REVIEW"


def windows_identity(proc):
    win=ctypes.WinDLL("kernel32",use_last_error=True)
    times=win.GetProcessTimes
    times.argtypes=[wintypes.HANDLE]+[ctypes.POINTER(wintypes.FILETIME)]*4
    times.restype=wintypes.BOOL
    session_id=win.ProcessIdToSessionId
    session_id.argtypes=[wintypes.DWORD,ctypes.POINTER(wintypes.DWORD)]
    session_id.restype=wintypes.BOOL
    creation,release,kernel,user=[wintypes.FILETIME() for _ in range(4)]
    session=wintypes.DWORD()
    if not times(wintypes.HANDLE(int(proc._handle)),*[ctypes.byref(x) for x in (creation,release,kernel,user)]) or not session_id(proc.pid,ctypes.byref(session)):
        raise ctypes.WinError(ctypes.get_last_error())
    return ((creation.dwHighDateTime<<32)|creation.dwLowDateTime,session.value)


def main():
    cont=json.loads(read(STORE/"BKL046-MARS-ZTF-consenso-M20-20261204/riscontro.json",CONTINUATION_PIN))
    assert cont["cases"]["success"]["clientAccepted"] and not cont["nativeExecutions"]
    prepared=json.loads(read(STORE/"BKL046-MARS-ZTF-ingressi-codificati-20261204/riscontro.json",INPUT_PIN))
    pin=prepared["fields"]["M20"]["output"]
    source=read(STORE/"BKL046-MARS-ZTF-ingressi-codificati-20261204"/pin["name"],pin["sha256"])
    if len(source)!=pin["byteLength"]:
        raise ValueError("M20 source length differs")
    state={"__name__":"m20_artifact_custody"}
    prior=read(CUSTODY,CUSTODY_PIN)
    quote=b"BKL046_MARS_DECAM_REFERENCE_DIAGNOSTIC_001"
    if prior.count(quote)!=1:
        raise ValueError("Previous custodian differs")
    exec(compile(prior.replace(quote,OPERATION.encode("ascii")),"fixture-custodian","exec"),state)
    state["ARTIFACTS"]={**state["ARTIFACTS"],"before":("before.fits",80*1024**2),"after":("after.fits",80*1024**2)}
    win={"__name__":"pinned_windows"}
    exec(compile(read(WINDOWS,WINDOWS_PIN),"pinned-windows-custody","exec"),win)
    safe,api=win["load_windows_io"](Path("O:/BKL051-F06-bootstrap-compose-v1/package"))
    output={}
    phrase=b"TEST FIXTURE: explicit no atlas coverage"
    console=b"\xef\xbb\xbfheader\r\n"+phrase+b"\r\nfooter\r\n"
    with tempfile.TemporaryDirectory(prefix="M20-terminal-",dir=SCRATCH) as private:
        path=Path(private)/str(uuid4())
        path.mkdir()
        witness=subprocess.Popen([sys.executable,"-I","-S","-B","-c","import sys; sys.stdin.buffer.read(1)"],
                                 stdin=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW)
        creation,session=windows_identity(witness)
        scope=dict(operation=OPERATION,reservation=path.name,request="witness-only",session=session)
        slot={**scope,"field":"M20","invocation":"m20-fixture"}
        confirmed=lambda binding: binding==scope and witness.poll()==0
        files={}
        for name,value in (("before",source),("after",source),("console",console)):
            leaf=path/("stage-2-"+state["ARTIFACTS"][name][0])
            with leaf.open("xb") as stream:
                stream.write(value)
            files[name]=(leaf, len(value), sha(value), state["identity"](leaf))
        keeper=state["HeldArtifacts"](path,scope=scope,invocations={"Orion":"orion-fixture","M20":"m20-fixture"},
            safe_path=safe,api=api,assert_live=lambda _:witness.poll() is None,
            attested_identity=lambda slot,name,size,pin:files[name][3])
        try:
            actual={name:dict(identity=files[name][3],bytes=keeper.read(slot,name,files[name][1],files[name][2]))
                    for name in ("before","after","console")}
            expected={**slot,"pid":witness.pid,"processCreationFiletime":creation,"atlasSha256":ATLAS,"channel":"R",
                      "stage":"POST_SPFC_BEFORE_MGC","inputSha256":pin["sha256"],
                      "continuationStartSha256":sha(b"simulated fresh continuation")}
            diagnostic=dict(classification="EXPLICIT_NO_ATLAS_COVERAGE",consoleSha256=sha(console),
                            excerptSha256=sha(phrase),offset=console.index(phrase),length=len(phrase))
            contract={**expected,"attempted":True,"modelValid":False,"treatmentPublished":False,
                      "unexpectedModelFile":False,"startOrdinal":8,"endOrdinal":9,
                      "artifacts":{name:dict(byteLength=info[1],sha256=info[2]) for name,info in files.items()},
                      "independentDiagnostic":diagnostic}
            reviewer=lambda binding, window, row, excerpt:(binding==expected and row==diagnostic and
                window=={"startOrdinal":8,"endOrdinal":9} and excerpt==phrase)

            def test(name, change, wanted, *, data=actual, attest=reviewer):
                try:
                    result=verify_terminal(expected,contract|change,data,attest)
                except ValueError as exc:
                    result=str(exc)
                if result!=wanted:
                    raise RuntimeError(f"{name}: {result}")
                output[name]=result

            test("witnessFixture",{},"NO_COVERAGE_EVIDENCE_READY_FOR_REVIEW")
            test("genericMessage",{"independentDiagnostic":diagnostic|{"classification":"GENERIC"}},"INCONCLUSIVE_FAILURE_REASON")
            test("missingReview",{"independentDiagnostic":None},"INCONCLUSIVE_MISSING_DIAGNOSTIC")
            test("unattestedReview",{},"M20_DIAGNOSTIC_REVIEW_UNVERIFIED",attest=lambda *_:False)
            test("wrongSlice",{"independentDiagnostic":diagnostic|{"offset":diagnostic["offset"]+1}},"M20_DIAGNOSTIC_REVIEW_UNVERIFIED")
            test("badOrdinals",{"endOrdinal":8},"M20_ORDINALS_INVALID")
            test("foreignContinuation",{"continuationStartSha256":"0"*64},"M20_SCOPE_DIFFERS")
            test("wrongPid",{"pid":witness.pid+1},"M20_SCOPE_DIFFERS")
            test("samePidDifferentCreation",{"processCreationFiletime":creation+1},"M20_SCOPE_DIFFERS")
            test("tamperedConsole",{},"M20_ARTIFACT_PIN_DIFFERS:console",
                 data=actual|{"console":actual["console"]|{"bytes":console+b"!"}})
            test("aliasedSnapshots",{},"M20_SNAPSHOTS_ALIAS",data=actual|{"after":actual["before"]})
            test("unexpectedModelFile",{"unexpectedModelFile":True},"UNEXPECTED_MODEL_OUTCOME")
            test("unexpectedTreatment",{"treatmentPublished":True},"UNEXPECTED_TREATMENT_PUBLICATION")
            test("missingModelState",{"modelValid":None},"INCONCLUSIVE_MISSING_MODEL_OR_PUBLICATION_STATE")
            changed=source[:-1]+bytes([source[-1]^1])
            changed_pins=contract["artifacts"]|{"after":{"byteLength":len(changed),"sha256":sha(changed)}}
            test("alteredAfter",{"artifacts":changed_pins},"UNEXPECTED_REFERENCE_CHANGE",
                 data=actual|{"after":actual["after"]|{"bytes":changed}})
            try:
                keeper.release_original(confirmed)
            except ValueError as exc:
                if str(exc)!="DECAM_ARTIFACT_EXIT_UNPROVEN":
                    raise
            else:
                raise RuntimeError("Released before witness exit")
        finally:
            witness.stdin.close()
            witness.wait(timeout=10)
            keeper.release_original(confirmed)
    return dict(schema="BKL046_MARS_ZTF_M20_TERMINAL_CUSTODY_FIXTURE_V1",cases=output,
        m20WorkingInputSha256=pin["sha256"],snapshotBytes=len(source),fixtureConsoleSha256=sha(console),
        custodyWindowsHandles=True,witnessExitObserved=True,witnessIdentityFromWindows=True,reviewSimulated=True,nativeExecutions=0,
        admissionRequested=False,scientificClosures=0)


if __name__=="__main__":
    print(json.dumps(main(),indent=2,sort_keys=True))