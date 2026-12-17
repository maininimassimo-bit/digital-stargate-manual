from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from tempfile import mkdtemp
from uuid import uuid4

sys.path.insert(0,str(Path(__file__).parent))
from custodia_output import HeldArtifacts, ARTIFACTS
from identita_artefatti import ArtifactIdentityLedger

windows_path=Path("O:/BKL046-MARS-DECam-Gaia-preflight-comune-v1/custodia_gaia.py")
raw=windows_path.read_bytes()
assert sha256(raw).hexdigest()=="8af29ef24395b2a8c3d053a9000eb4d4a4a86425ff953c50e9bce74f3ea1797d"
windows={"__name__":"windows_custody","__file__":str(windows_path)}
exec(compile(raw,str(windows_path),"exec"),windows)
safe,api=windows["load_windows_io"](Path("O:/BKL051-F06-bootstrap-compose-v1/package"))
fixture={"calibration":b"synthetic calibration","calibratedImage":b"synthetic XISF","console":b"synthetic console"}
parts={k:dict(byteLength=len(v),sha256=sha256(v).hexdigest()) for k,v in fixture.items()}
state=Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1/state/active.json")
before=state.read_bytes()

def trial(root,case):
    directory=root/str(uuid4())
    directory.mkdir()
    scope=dict(operation="BKL046_MARS_DECAM_REFERENCE_DIAGNOSTIC_001",reservation=directory.name,
               session=2,request=uuid4().hex)
    slots={"Orion":"orion-fixture","M20":"m20-fixture"}
    slot=dict(scope,field="Orion",invocation=slots["Orion"])
    live=True
    ledger=ArtifactIdentityLedger(directory,scope=scope,invocations=slots,assert_live=lambda _:live)
    holder=HeldArtifacts(directory,scope=scope,invocations=slots,safe_path=safe,api=api,
                         assert_live=lambda _:live,attested_identity=ledger.read_identity)
    paths={key:directory/f"stage-1-{ARTIFACTS[key][0]}" for key in parts}
    replacement=directory/"identical.tmp"
    try:
        for key,data in fixture.items():
            with paths[key].open("xb") as f: f.write(data)
        pin=parts["calibratedImage"]
        ledger.register_before_mgc(slot,pin["byteLength"],pin["sha256"])
        proof=holder.verify_before_mgc(slot,pin["byteLength"],pin["sha256"],
                                       lambda _,data:dict(field="Orion",xisfSha256=sha256(data).hexdigest()))
        assert proof["xisfSha256"]==pin["sha256"]
        if case!="not-attested":
            ledger.register_final(slot,parts)
        if case=="substituted-identical":
            with replacement.open("xb") as stream: stream.write(paths["console"].read_bytes())
            os.replace(replacement,paths["console"])
        if case=="admission-lost":
            live=False
        reads=[]
        for name,value in parts.items():
            try:
                value_read=holder.read(slot,name,value["byteLength"],value["sha256"])
            except ValueError as exc:
                expected={"substituted-identical":"DECAM_ARTIFACT_ATTESTED_IDENTITY",
                          "not-attested":"DECAM_IDENTITY_LEDGER_UNATTESTED","admission-lost":"DECAM_ARTIFACT_ADMISSION"}
                assert str(exc)==expected.get(case),(case,name,exc)
                break
            else:
                assert value_read==fixture[name]
                reads.append(name)
        assert len(reads)=={"valid":3,"substituted-identical":2,"not-attested":0,"admission-lost":0}[case]
        if case=="valid":
            assert holder.verify_stage(slot)
        return dict(case=case,verifiedReads=reads)
    finally:
        holder.release_original(lambda record:record==scope)
        for file in paths.values(): file.unlink(missing_ok=True)
        replacement.unlink(missing_ok=True)
        directory.rmdir()

root=Path(mkdtemp(prefix="BKL046-NTFS-artifact-fixture-",dir="O:/"))
try:
    cases=[trial(root,case) for case in ("valid","substituted-identical","not-attested","admission-lost")]
finally:
    root.rmdir()
assert state.read_bytes()==before
print(json.dumps(dict(cases=cases,activeSha256=sha256(before).hexdigest(),nativeCustody=True,
                      fixtureInputs=True,nativePixInsight=False,canonicalAdmissionRequested=False),sort_keys=True))