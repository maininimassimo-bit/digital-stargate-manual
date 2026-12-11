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
verifier=load(HERE/"verifica.py","a418c79fb78a323fb37684f8af9c0a1c868ad59e68cca4278e5c42b928a2b078")
adapter=load(O/"BKL046-MARS-ZTF-XSPD-Custodia-SPFC-20261207/xspd_custody.py",
    "91059c8f37f32ad731b77560e4bd9ab2237eeb59221ba3576e915de4f07b417a")
factory,fragment=(verifier[key].read_bytes() for key in ("INSTALLED","SOURCE"))
exports={name:b64decode(value) for name,value in verifier["fixture"](factory,fragment).items()}
for namespace in (custody,custody["HeldArtifacts"].__init__.__globals__):
    namespace["ARTIFACTS"].update({"xspdBefore":("before-spfc.xspd",1024**2),
                                   "xspdAfter":("after-spfc.xspd",1024**2)})


def read_pin(parent, expected_leaf, proposed):
    path=parent/expected_leaf
    if set(proposed)!={"path","byteLength","sha256"} or Path(proposed["path"])!=path or safe(path)!=path:
        raise ValueError("XSPD_TEST_PATH")
    raw=path.read_bytes()
    if len(raw)!=proposed["byteLength"] or sha256(raw).hexdigest()!=proposed["sha256"]:
        raise ValueError("XSPD_TEST_PIN")
    return raw


def exercise(mode, node):
    with tempfile.TemporaryDirectory(prefix="xspd-supervisor-",dir=HERE) as name:
        reservation = str(uuid4())
        root = Path(name)/reservation
        root.mkdir()
        sources = {"factory.xspd":factory,"merged.xspd":exports["regenerated"],
                   "altered.xspd":exports["altered"],"ztf-fragment.xspd":fragment}
        for filename,content in sources.items():
            (root/filename).write_bytes(content)
        scope=dict(operation=adapter["FAMILY"],request="fixture",reservation=reservation,session=2)
        profile_scope=dict(**scope,subjectSha256="1"*64,descriptorSha256="2"*64,nonce="3"*32)
        invocations={"Orion":"orion-fixture","M20":"m20-fixture"}
        witness=subprocess.Popen([node,str(HERE/"ponte.cjs"),str(root),mode],stdin=subprocess.PIPE,
                                 stdout=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW)
        pinned={}
        owner=custody["HeldArtifacts"](root,scope=scope,invocations=invocations,safe_path=safe,api=api,
                     assert_live=lambda _:witness.poll() is None,
                     attested_identity=lambda slot,role,*args:pinned[(slot["field"],role)])
        profile=None
        locked={}
        finish=None
        try:
            for _ in range(7):
                payload=witness.stdout.readline(8193)
                assert 0<len(payload)<=8192 and payload.endswith(b"\n")
                row=json.loads(payload)
                action=row["name"]
                try:
                    if action=="before":
                        assert row["scope"]==dict(scope,subjectSha256="1"*64)
                        raw=read_pin(root,"filters-before.xspd",row["before"])
                        result=verifier["before_check"](factory,raw,read_pin(root,"ztf-fragment.xspd",row["input"]))
                        assert len(result)==2
                        result=True
                    elif action=="merged":
                        assert row["scope"]==dict(scope,subjectSha256="1"*64)
                        profile=adapter["SpectralEvidence"](scope=profile_scope,invocations=invocations,owner=owner,
                                live=lambda _:witness.poll() is None,verifier=verifier,factory=factory,
                                baseline=read_pin(root,"filters-before.xspd",row["before"]),
                                merged=read_pin(root,"filters-after.xspd",row["after"]),
                                fragment=read_pin(root,"ztf-fragment.xspd",row["input"]))
                        result=profile.configuration()
                    elif action=="export":
                        binding, proposed=row["binding"],row["proposed"]
                        field,phase=binding["field"],binding["phase"]
                        role=adapter["ROLES"][phase]
                        number=custody["FIELDS"][field]
                        path=root/f"stage-{number}-{phase}-spfc.xspd"
                        if Path(proposed["path"])!=path:
                            raise ValueError("XSPD_TEST_PATH")
                        pinned[field,role]=custody["identity"](path)
                        if mode=="changedBeforeCustody" and field=="M20" and phase=="after":
                            with path.open("r+b") as writer:
                                writer.write(b"[")
                                writer.flush()
                                os.fsync(writer.fileno())
                        result=profile.verify_export(binding,byte_length=proposed["byteLength"],
                                                     sha256_hex=proposed["sha256"])
                        locked[result["exportPin"]["objectId"]]=path
                        try:
                            with path.open("r+b"):
                                pass
                        except PermissionError:
                            pass
                        else:
                            raise ValueError("XSPD_TEST_WRITE_OPEN")
                    else:
                        assert action=="done" and row["accepted"]==list(locked)
                        finish=row["status"]
                        try:
                            owner.release_original(lambda _:witness.poll()==0)
                        except ValueError as exc:
                            assert str(exc)=="DECAM_ARTIFACT_EXIT_UNPROVEN"
                        else:
                            raise ValueError("Early custody release")
                        result=True
                except ValueError as exc:
                    reply={"error":str(exc)}
                else:
                    reply={"result":result}
                witness.stdin.write(json.dumps(reply).encode()+b"\n")
                witness.stdin.flush()
                if finish is not None:
                    break
            assert witness.wait(timeout=10)==0
        finally:
            if witness.poll() is None:
                witness.kill()
                witness.wait(timeout=5)
            witness.stdin.close()
            witness.stdout.close()
            owner.release_original(lambda _ : witness.returncode==0)
        expected={"ordinary":{"accepted"},"qeDrift":{"ZTF_PROFILE_CATALOG_READBACK"},
                  "changedBeforeCustody":{"DECAM_ARTIFACT_ATTESTED_IDENTITY","DECAM_ARTIFACT_READBACK"}}
        assert finish in expected[mode]
        assert len(locked)==(4 if mode=="ordinary" else 3)
        for path in locked.values():
            with path.open("r+b"):
                pass
        status="changed export rejected" if mode=="changedBeforeCustody" else finish
        return dict(case=mode,status=status,verified=len(locked),releasedAfterExit=True)


if __name__=="__main__":
    if os.environ["COMPUTERNAME"].upper()!="DSG-SHARED":
        raise ValueError("Wrong VM")
    print(json.dumps(dict(schema="BKL046_SPFC_PROFILE_PIPE_AND_NTFS_FIXTURE_V1",
         cases=[exercise(mode,sys.argv[1]) for mode in ("ordinary","qeDrift","changedBeforeCustody")],
         filterManagerSimulated=True,nativeAdmission=False,pixInsightStarted=False,scientificClosures=0),indent=2))
