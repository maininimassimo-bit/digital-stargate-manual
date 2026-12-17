from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import struct
import subprocess
import sys
import tempfile
from uuid import uuid4

HERE=Path(__file__).parent
O=Path("O:/")
R=O/"BKL046-MARS-ZTF-V9-Conferma-R4-Integrata-20261207/replica"


def load(path,pin,extras=None):
    raw=path.read_bytes()
    assert sha256(raw).hexdigest()==pin
    module={"__name__":"spfc_fixture","__file__":str(path)}
    module.update(extras or {})
    exec(compile(raw,str(path),"exec"),module)
    return module


import types
stage=types.ModuleType("spfc_stage")
source=R/"proprieta.py"
raw=source.read_bytes()
assert sha256(raw).hexdigest()=="c1ee5c5c35f70bf71203f47119bfa24210369cd768f2ae5098d8cb875a5a86aa"
exec(compile(raw,str(source),"exec"),stage.__dict__)
gen=load(R/"fixture_spfc.py","410080ec68b2f6b9313f110abd283b60c0fcd316f7bfdb4ebdc612dccc9b9f90",
         dict(SPFC_PROPERTY_MODULE=stage,SPFC_TEST_PATHS=(O,O/"BKL046-ACS-WFC-runtime-7.2.0",HERE)))
custody=load(R/"custodia_ztf.py","d4e34a1738a99cd7859d3da291a59237e736de6fbd79edf28e02df985446b8ea")
locks=load(O/"BKL046-MARS-DECam-Gaia-custodia-v1/custodia_gaia.py",
    "8af29ef24395b2a8c3d053a9000eb4d4a4a86425ff953c50e9bce74f3ea1797d")
safe,api=locks["load_windows_io"](O/"BKL051-F06-bootstrap-compose-v1/package")
module=runpy.run_path(str(HERE/"spfc_custodia.py"))
terms=dict(zip((stage.PREFIX+name for name in stage.TYPES),(1.39,0.06,2.4,2.7,311,0.97,1),strict=True))
properties=[[name,stage.TYPES[name.removeprefix(stage.PREFIX)][0],
             [value] if stage.TYPES[name.removeprefix(stage.PREFIX)][0].endswith("Vector") else value]
            for name,value in terms.items()]
f32=lambda value:struct.unpack("<f",struct.pack("<f",value))[0]
readback=[[name,kind,[f32(val[0])] if kind=="F32Vector" else val] for name,kind,val in properties]
data=bytes(3072*3080*4)
xml=(b'<xisf xmlns="http://www.pixinsight.com/xisf" version="1.0">'
     b'<Image geometry="3072:3080:1" sampleFormat="Float32" location="attachment:{:010d}:{:d}"/>'
     b'</xisf>')
body=xml.decode().format(0,len(data)).encode()
body=xml.decode().format(len(body)+16,len(data)).encode()
base=b"XISF0100"+struct.pack("<II",len(body),0)+body+data
normal=gen["fixture"](base,"inline",terms)
damaged=gen["fixture"](base,"inline",terms,"value")
nominal=dict(executeGlobal=True,isValid=True,processSettings=module["NATIVE_SETTINGS"],
    startOrdinal=1,endOrdinal=2,properties=properties,xisfReadback=dict(endOrdinal=3,properties=readback))

FAMILY="BKL046_MARS_ZTF_ORION_M20_PAIR_SPFC_MGC"
source_sha="1c35d7126f8d6ea9f283d238ceaf8c21752c74e228a72498a619a33af0dc72ee"


def attempt(root,case,field="Orion"):
    directory=root/str(uuid4())
    directory.mkdir()
    scope=dict(operation=FAMILY,request="spfc-fixture",session=2,reservation=directory.name)
    invocations=dict(Orion="orion-fixture",M20="m20-fixture")
    slot={**scope,"field":field,"invocation":invocations[field]}
    registered={}
    admitted=True
    producer=None

    def live(observed):
        return admitted and observed==slot and (producer is None or producer.poll() is None)

    def register(obs,role,identity):
        assert obs==slot and role=="calibratedImage"
        registered["id"]=identity

    owner=custody["HeldArtifacts"](directory,scope=scope,invocations=invocations,safe_path=safe,api=api,
        assert_live=live,attested_identity=lambda *_:registered["id"])
    bridge=module["SpfcBaseline"](root=directory,slot=slot,source_sha256=source_sha,
        owner=owner,api=api,safe_path=safe,identity=custody["identity"],verified_stage=stage.verified_stage,
        property_types={stage.PREFIX+name:kind for name,(kind,_) in stage.TYPES.items()},
        assert_live=live,assert_source=lambda candidate,pin:candidate==slot and pin==source_sha,register=register)
    output=bridge.output
    assert output.name==f"stage-{1 if field=='Orion' else 2}-calibrated.xisf"
    result=None
    error=None
    if case=="collision":
        output.write_bytes(b"existing")
    try:
        try:
            bridge.reserve_output(output.as_posix())
            output.write_bytes(damaged if case=="serializedDiffers" else normal)
            producer=subprocess.Popen([sys.executable,"-I","-S","-B","-c","input()"],stdin=subprocess.PIPE,text=True)
            bridge.hold_output(output.as_posix())
            try:
                with output.open("r+b"):
                    pass
            except PermissionError:
                pass
            else:
                raise AssertionError("Baseline not held")
            admitted=case!="leaseLost"
            evidence=nominal if case!="reportedDiffers" else {**nominal,
                "xisfReadback":dict(endOrdinal=3,properties=[*readback[:-1],["PCL:SPFC:Version","UInt32",2]])}
            if case=="wrongType":
                malformed=[*properties[:-1],["PCL:SPFC:Version","Float64",1]]
                evidence={**nominal,"properties":malformed,"xisfReadback":dict(endOrdinal=3,properties=[*readback[:-1],malformed[-1]])}
            result=bridge.verify_readback(evidence)
            if result:
                assert result["baseline"]["sha256"]==sha256(normal).hexdigest()
                assert owner.read(slot,"calibratedImage",len(normal),sha256(normal).hexdigest())==normal
        except ValueError as exc:
            error=str(exc)
    finally:
        if producer is not None:
            producer.communicate("\n",timeout=10)
        bridge.release_pending_after_exit(lambda:producer is None or producer.returncode==0)
        owner.release_original(lambda original:original==scope and (producer is None or producer.returncode==0))
    expected={"ordinary":None,"collision":"ZTF_SPFC_BASELINE_OUTPUT","serializedDiffers":"SPFC_XISF_PROPERTY_VALUE",
              "leaseLost":"ZTF_SPFC_BASELINE_AUTHORITY","reportedDiffers":"ZTF_SPFC_BASELINE_PROPERTY_REREAD",
              "wrongType":"ZTF_SPFC_BASELINE_PROPERTY_TYPE"}
    assert error==expected[case],(case,error)
    if case=="collision":
        assert output.read_bytes()==b"existing"
    return dict(case=case,field=field,error=error,verifiedProperties=result["verifiedProperties"] if result else 0)


if __name__=="__main__":
    with tempfile.TemporaryDirectory(prefix="spfc-hook-",dir=HERE) as name:
        cases=[attempt(Path(name),case) for case in ("ordinary","collision","serializedDiffers","leaseLost","reportedDiffers","wrongType")]
        cases.append(attempt(Path(name),"ordinary","M20"))
    print(json.dumps(dict(cases=cases,realWindowsCustody=True,generatedXisfFixture=True,
        pixInsightStarted=False,nativeAdmission=False,scientificClosures=0),indent=2))
