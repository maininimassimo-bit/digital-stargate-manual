"""Verify the exact encoded Orion source and an independently calculated XISF treatment."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
from uuid import uuid4

HERE=Path(__file__).parent
O=Path("O:/")
stage=runpy.run_path(str(HERE/"trattamento_orion.py"))
previous=O/"BKL046-MARS-ZTF-V9-Hook-MARS-20261207/collauda.py"
assert sha256(previous.read_bytes()).hexdigest()=="fa4b8f38f16dd2c6a3b64a0a660e697c7420e7892ec97633629175cb2c0e2c6b"
fixtures=runpy.run_path(str(previous))
np,source=fixtures["np"],fixtures["source_bytes"]
api,safe=fixtures["api"],fixtures["safe"]
spfc=fixtures["fixture"]
reader=fixtures["scope"]
parse,ns=fixtures["read_xisf"],fixtures["ns"]
held=runpy.run_path(str(HERE/"custodia_ztf.py"))
identity=held["identity"]


def pin(data):
    return dict(sha256=sha256(data).hexdigest(),byteLength=len(data))


with fixtures["fits"].open(BytesIO(source),checksum=True,memmap=False) as stack:
    image=stack[0].data.astype("<f4",copy=True)
    header=stack[0].header.copy()
mask=image!=0
yy=np.arange(image.shape[0],dtype=np.float32)[:,None]
signed=np.broadcast_to((yy%113-56)/131072,image.shape).astype("<f4",copy=True)
sample=signed[mask].astype(np.float64)
mid=sample.size//2
median=float(np.partition(sample,mid)[mid])
expected=np.zeros(image.shape,dtype="<f4")
expected[mask]=(image[mask].astype(np.float64)-sample+median).astype("<f4")
assert 0<np.min(expected[mask])<np.max(expected[mask])<1
encode=lambda pixels,metadata=header:reader["fixture_data"](metadata,pixels.tobytes(),ns)
baseline=spfc["gen"]["fixture"](encode(image),"inline",spfc["terms"])
model=encode(signed)
good=encode(expected)
broken=expected.copy()
y,x=np.argwhere(mask)[0]
broken[y,x]=np.nextafter(broken[y,x],np.float32(1))
wrong_pixel=encode(broken)
moved=header.copy()
moved["CRVAL1"]+=0.0001
wrong_wcs=encode(expected,moved)


def attempt(case,base):
    root=base/str(uuid4())
    root.mkdir()
    scope=dict(operation=stage["FAMILY"],reservation=root.name,session=2,request="testimone-orion")
    slot={**scope,"field":"Orion","invocation":"orion-fixture"}
    ids={}
    process=subprocess.Popen([sys.executable,"-I","-S","-B","-c","input()"],stdin=subprocess.PIPE,text=True)
    owner=held["HeldArtifacts"](root,scope=scope,invocations={"Orion":"orion-fixture","M20":"m20-fixture"},
        safe_path=safe,api=api,assert_live=lambda candidate:candidate==slot and process.poll() is None,
        attested_identity=lambda _,role,*__:ids[role])

    def register(candidate,role,file_id):
        assert candidate==slot
        ids[role]=file_id

    def write(role,raw):
        suffix=held["ARTIFACTS"][role][0]
        path=root/f"stage-1-{suffix}"
        with path.open("xb") as file:
            file.write(raw)
        register(slot,role,identity(path))

    write("calibratedImage",baseline)
    write("model",model)
    def verify_baseline(candidate,raw):
        claim=dict(schema="BKL046_ZTF_SPFC_BASELINE_RECEIPT_V1",scope=candidate,fitsSha256=stage["FITS_PIN"],
            xisfSha256=pin(raw)["sha256"],properties=spfc["terms"])
        assert spfc["stage"].verified_stage(raw,claim,slot,source_sha256=stage["FITS_PIN"],
            attest_original=lambda value:value is claim)==7
        return dict(field="Orion",xisfSha256=claim["xisfSha256"])
    first=pin(baseline)
    owner.verify_before_mgc(slot,first["byteLength"],first["sha256"],verify_baseline)
    data_pin=pin(model)
    owner.read(slot,"model",data_pin["byteLength"],data_pin["sha256"])
    first_pin=owner.stage_pin(slot,"calibratedImage")
    model_pin=owner.stage_pin(slot,"model")
    issuer=stage["OrionTreatment"](root=root,slot=slot,owner=owner,safe_path=safe,identify=identity,
        register=register,assert_live=lambda candidate:candidate==slot and process.poll() is None,
        read_source=lambda candidate,expected:source if case!="foreignFits" else source+b" ",
        verify_product=lambda candidate,**args:reader["verify_orion_product"](candidate,parse=parse,**args),
        allowed_wcs_arcsec=1e-6)
    result=None
    error=None
    if case=="collision":
        issuer.output.write_bytes(b"existing")
    try:
        try:
            proposed=first_pin if case!="foreignBaseline" else {**first_pin,"sha256":"0"*64}
            issuer.reserve(baseline=proposed,model=model_pin,output=issuer.output.as_posix())
            output={"wrongPixel":wrong_pixel,"wrongWcs":wrong_wcs}.get(case,good)
            write("treatedImage",output)
            result=issuer.verify_saved(pin(output))
            assert result["covered"]==int(mask.sum()) and result["medianEncoded"]==median
            assert owner.read(slot,"calibratedImage",first_pin["byteLength"],first_pin["sha256"])==baseline
            for name in ("calibrated.xisf","model.xisf","treated.xisf"):
                try:
                    with (root/f"stage-1-{name}").open("r+b"):
                        pass
                except PermissionError:
                    pass
                else:
                    raise AssertionError("Orion evidence was writable before witness exit")
        except ValueError as exc:
            error=str(exc)
    finally:
        process.communicate("\n",timeout=10)
        owner.release_original(lambda original:original==scope and process.returncode==0)
    expected=dict(ordinary=None,foreignBaseline="ZTF_ORION_TREATMENT_INPUT",collision="ZTF_ORION_TREATMENT_OUTPUT",
       wrongPixel="ZTF_XISF_TREATMENT_PIXELS",wrongWcs="ZTF_XISF_WCS_DRIFT",foreignFits="ZTF_ORION_TREATMENT_FITS")
    assert expected[case]==error,(case,error)
    if case=="collision":
        assert issuer.output.read_bytes()==b"existing"
    return dict(case=case,error=error,result=result)


if __name__=="__main__":
    with tempfile.TemporaryDirectory(prefix="orion-treatment-",dir=HERE) as name:
        modes=("ordinary","foreignBaseline","collision","wrongPixel","wrongWcs","foreignFits")
        cases=[attempt(mode,Path(name)) for mode in modes]
    print(json.dumps(dict(cases=cases,realEncodedFits=True,realWindowsCustody=True,synthesizedTreatment=True,
        nativeAdmission=False,pixInsightStarted=False,scientificClosures=0),indent=2))
