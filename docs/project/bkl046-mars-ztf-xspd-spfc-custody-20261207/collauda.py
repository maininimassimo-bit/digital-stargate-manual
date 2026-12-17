from base64 import b64decode
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
from uuid import uuid4

HERE=Path(__file__).parent
O=HERE.parent


def load(path,pin):
    if sha256(path.read_bytes()).hexdigest()!=pin:
        raise ValueError(f"Pin differs: {path.name}")
    return runpy.run_path(str(path))


custody=load(O/"BKL046-MARS-ZTF-Catena-R4-Terminale-NTFS-v2-20261206/custodia_ztf.py",
    "d4e34a1738a99cd7859d3da291a59237e736de6fbd79edf28e02df985446b8ea")
locks=load(O/"BKL046-MARS-DECam-Gaia-custodia-v1/custodia_gaia.py",
    "8af29ef24395b2a8c3d053a9000eb4d4a4a86425ff953c50e9bce74f3ea1797d")
safe,api=locks["load_windows_io"](O/"BKL051-F06-bootstrap-compose-v1/package")
verifier=load(O/"BKL046-MARS-ZTF-Profilo-XSPD-20261207/verifica.py",
    "a418c79fb78a323fb37684f8af9c0a1c868ad59e68cca4278e5c42b928a2b078")
adapter=runpy.run_path(str(HERE/"xspd_custody.py"))
factory,fragment=(verifier[key].read_bytes() for key in ("INSTALLED","SOURCE"))
exports={name:b64decode(value) for name,value in verifier["fixture"](factory,fragment).items()}
for dictionary in (custody,custody["HeldArtifacts"].__init__.__globals__):
    dictionary["ARTIFACTS"].update({"xspdBefore":("before-spfc.xspd",1024**2),
                                   "xspdAfter":("after-spfc.xspd",1024**2)})


def case(mode):
    with tempfile.TemporaryDirectory(prefix="xspd-r4-",dir=HERE) as name:
        reservation = str(uuid4())
        root = Path(name)/reservation
        root.mkdir()
        scope = dict(operation=adapter["FAMILY"],request="fixture",reservation=reservation,session=2)
        binding = dict(**scope,subjectSha256="a"*64,descriptorSha256="b"*64,nonce="c"*32)
        invocations = {"Orion":"orion-fixture","M20":"m20-fixture"}
        witness = subprocess.Popen([sys.executable,"-I","-S","-B","-c","import sys; sys.stdin.buffer.read(1)"],
                                    stdin=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW)
        pinned = {}
        owner = custody["HeldArtifacts"](root,scope=scope,invocations=invocations,safe_path=safe,api=api,
                     assert_live=lambda _:witness.poll() is None,
                     attested_identity=lambda slot,role,*args:pinned[(slot["field"],role)])
        expired = False
        locks_verified = 0
        result = "accepted"
        try:
            staged = adapter["SpectralEvidence"](scope=binding,invocations=invocations,owner=owner,
                        live=lambda _:witness.poll() is None and not expired,verifier=verifier,
                        factory=factory,baseline=factory,merged=exports["readback"],fragment=fragment)
            profile = staged.configuration()
            assert profile["qeUnitary"] is True
            for field,phase in adapter["ORDER"]:
                role=adapter["ROLES"][phase]
                n=custody["FIELDS"][field]
                suffix=custody["ARTIFACTS"][role][0]
                path=root/f"stage-{n}-{suffix}"
                target=field=="M20" and phase=="after"
                raw=exports["altered" if mode=="qeDrift" and target else "regenerated"]
                with path.open("xb") as stream:
                    stream.write(raw)
                pinned[field,role]=custody["identity"](path)
                current={**binding,"field":field,"phase":phase,"invocation":invocations[field]}
                if mode=="wrongSession" and target:
                    current["session"]+=1
                if mode=="expired" and target:
                    expired=True
                request=dict(byte_length=len(raw),sha256_hex=sha256(raw).hexdigest())
                try:
                    output=staged.verify_export(current,**request)
                    if mode=="replay" and target:
                        staged.verify_export(current,**request)
                except ValueError as exc:
                    result=str(exc)
                    assert target
                    break
                assert output["semanticCatalogSha256"]==profile["semanticCatalogSha256"]
                try:
                    with path.open("r+b"):
                        pass
                except PermissionError:
                    locks_verified+=1
                else:
                    raise ValueError("Custody did not block writing")
            try:
                owner.release_original(lambda _:witness.poll()==0)
            except ValueError as exc:
                assert str(exc)=="DECAM_ARTIFACT_EXIT_UNPROVEN"
            else:
                raise ValueError("Released before original exit")
        finally:
            witness.stdin.close()
            witness.wait(timeout=10)
            owner.release_original(lambda value:value==scope and witness.returncode==0)
        expected={"ordinary":"accepted","wrongSession":"ZTF_XSPD_BINDING","qeDrift":"ZTF_PROFILE_CATALOG_READBACK",
                  "expired":"ZTF_XSPD_ADMISSION","replay":"ZTF_XSPD_ORDER"}
        assert result==expected[mode]
        assert locks_verified==(4 if mode=="ordinary" else 3)
        return dict(scenario=mode,result=result,writeOpensRejected=locks_verified)


if __name__=="__main__":
    if os.environ["COMPUTERNAME"].upper()!="DSG-SHARED":
        raise ValueError("Wrong VM")
    print(json.dumps(dict(schema="BKL046_ZTF_XSPD_SPFC_CUSTODY_FIXTURE",cases=[
        case(mode) for mode in ("ordinary","wrongSession","qeDrift","expired","replay")],
        actualNtfs=True,filterManagerSimulated=True,nativeAdmission=False,pixInsightStarted=False,
        scientificClosures=0),indent=2))
