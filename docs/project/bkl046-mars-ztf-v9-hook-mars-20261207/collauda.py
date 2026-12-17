"""Pin the real MARS atlas and test MGC result custody with laboratory outputs."""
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
stage=runpy.run_path(str(HERE/"mars_custodia.py"))
prior=O/"BKL046-MARS-ZTF-V9-Hook-SPFC-20261207/collauda.py"
assert sha256(prior.read_bytes()).hexdigest()=="b63c74b095aea32c26ef88b3974a9f1be5ca482c859d39592cefb769b60599b3"
fixture=runpy.run_path(str(prior))
owner_type=fixture["custody"]["HeldArtifacts"]
identity=fixture["custody"]["identity"]
api,safe=fixture["api"],fixture["safe"]
verify=O/"BKL046-MARS-ZTF-XISF-custodia-20261204/verifica.py"
raw=verify.read_bytes()
assert sha256(raw).hexdigest()=="4b947a5414c60eb3dd84121a82da392146531fd4162696f73b952a0ec9206cad"
scope={"__name__":"model_fixture"}
args=sys.argv
try:
    sys.argv=[args[0],str(O),str(O/"BKL046-ACS-WFC-runtime-7.2.0"),str(HERE),str(HERE),str(HERE)]
    exec(compile(raw,str(verify),"exec"),scope)
finally:
    sys.argv=args
scope["ROOT"]=Path("U:/coordinatore-r4-bkl046")
read_xisf,ns=scope["product_parser"]()
np=scope["np"]
fits=scope["fits"]
source=O/"BKL046-MARS-ZTF-ingressi-codificati-20261204-r2/Orion-pre-spfc-encoded.fits"
source_bytes=source.read_bytes()
assert sha256(source_bytes).hexdigest()==fixture["source_sha"]
with fits.open(BytesIO(source_bytes),checksum=True,memmap=False) as stack:
    header=stack[0].header.copy()
baseline_raw=fixture["normal"]
grid=np.zeros((3080,3072),dtype="<f4")
grid[2,3]=-0.125
grid[25,21]=0.375
model_raw=scope["fixture_data"](header,grid.tobytes(),ns)
expect_stats=dict(width=3072,height=3080,minimum=-0.125,maximum=0.375,
    negative=1,positive=1,zero=3072*3080-2)
atlas=Path("U:/coordinatore-r4-bkl046/MARS-DR2-download")/stage["ATLAS_LEAF"]
need=stage["need"]


def read_model(raw):
    _,values=read_xisf(raw)
    need(values.shape==(3080,3072) and values.dtype.kind=="f" and values.dtype.itemsize==4 and
         np.isfinite(values).all(),"ZTF_MARS_SIGNED_PIXELS")
    return dict(width=values.shape[1],height=values.shape[0],minimum=float(values.min()),maximum=float(values.max()),
                negative=int(np.count_nonzero(values<0)),positive=int(np.count_nonzero(values>0)),
                zero=int(np.count_nonzero(values==0)))


def pin(raw):
    return dict(sha256=sha256(raw).hexdigest(),byteLength=len(raw))


def attempt(case,base,atlas_handle,atlas_info,atlas_identity):
    field="M20" if case in {"m20NoModel","m20NoConsent","unexpectedModel"} else "Orion"
    prefix=f"stage-{1 if field=='Orion' else 2}-"
    root=base/str(uuid4())
    root.mkdir()
    core=dict(operation=fixture["FAMILY"],reservation=root.name,session=2,request="testimone-mars")
    invocations=dict(Orion="orion-fixture",M20="m20-fixture")
    slot={**core,"field":field,"invocation":invocations[field]}
    args={**core,"field":field,"invocation":invocations[field]}
    ids={}
    process=subprocess.Popen([sys.executable,"-I","-S","-B","-c","input()"],stdin=subprocess.PIPE,text=True)
    owner=owner_type(root,scope=core,invocations=invocations,safe_path=safe,api=api,
                     assert_live=lambda candidate:candidate==slot and process.poll() is None,
                     attested_identity=lambda candidate,role,*_:ids[candidate["field"],role])

    def register(candidate,role,file_id):
        assert candidate==slot
        ids[field,role]=file_id

    def write(role,name,data):
        path=root/(prefix+name)
        with path.open("xb") as file:
            file.write(data)
        register(slot,role,identity(path))

    write("calibratedImage","calibrated.xisf",baseline_raw)
    base_pin=pin(baseline_raw)
    def verify_baseline(candidate,raw):
        claim=dict(schema="BKL046_ZTF_SPFC_BASELINE_RECEIPT_V1",scope=candidate,
            fitsSha256=fixture["source_sha"],xisfSha256=sha256(raw).hexdigest(),properties=fixture["terms"])
        assert fixture["stage"].verified_stage(raw,claim,slot,source_sha256=fixture["source_sha"],
            attest_original=lambda value:value is claim and process.poll() is None)==7
        return dict(field=field,xisfSha256=claim["xisfSha256"])
    owner.verify_before_mgc(slot,base_pin["byteLength"],base_pin["sha256"],verify_baseline)
    retained=owner.stage_pin(slot,"calibratedImage")
    model=stage["MarsModelStage"](root=root,slot=slot,atlas=atlas,scope=args,owner=owner,safe_path=safe,
        identify=identity,register=register,live=lambda cell:cell==slot and process.poll() is None,
        verified_spectra=lambda cell:cell==slot and case!="absentSpectra",
        atlas_custody=lambda path,expected:path==atlas.as_posix() and expected==stage["ATLAS_SHA256"] and
            case!="wrongAtlas" and api.info(atlas_handle)==atlas_info and identity(atlas)==atlas_identity,
        continuation=lambda cell:cell==slot and case!="m20NoConsent",read_model=read_model)
    reason=None
    result=None
    try:
        try:
            descriptor=model.descriptor({**retained,"sha256":"0"*64} if case=="wrongBaseline" else retained)
            assert descriptor["databaseTable"]==[[atlas.as_posix()]] and descriptor["step"]["grayMARSFilter"]=="R"
            console=b"MGC fixture diagnostic. The native cause remains unverified.\n"
            write("console","console.txt",console)
            status=dict(executeGlobal=True,isValid=True) if field=="Orion" else dict(executeGlobal=False,isValid=False)
            observation=dict(scope=args,startOrdinal=10,endOrdinal=11,nativeStatus=status,
                outcome="MODEL_READ_BACK" if field=="Orion" else "NATIVE_CAUSE_UNPROVEN",console=pin(console),model=None)
            if field=="Orion" or case=="unexpectedModel":
                write("model","model.xisf",model_raw)
            if field=="Orion":
                if case!="modelNotHeld":
                    assert model.hold_model(pin(model_raw))==pin(model_raw)
                    try:
                        with (root/(prefix+"model.xisf")).open("r+b"):
                            pass
                    except PermissionError:
                        pass
                    else:
                        raise AssertionError("MARS model was writable before child readback")
                stats={**expect_stats,"negative":2} if case=="modelClaimDrift" else expect_stats
                observation["model"]=dict(file=pin(model_raw),image=stats,endOrdinal=12,readWithoutNormalization=True)
            result=model.evaluate(observation)
            assert result["nativeReason"] is None and not result["reasonIndependentlyVerified"]
            assert result["validModel"] is (field=="Orion")
            for name in (["calibrated.xisf","console.txt","model.xisf"] if field=="Orion" else ["calibrated.xisf","console.txt"]):
                try:
                    with (root/(prefix+name)).open("r+b"):
                        pass
                except PermissionError:
                    pass
                else:
                    raise AssertionError("MARS retained artifact was writable")
        except ValueError as exc:
            reason=str(exc)
    finally:
        process.communicate("\n",timeout=10)
        owner.release_original(lambda original:original==core and process.returncode==0)
    expected=dict(orionModel=None,m20NoModel=None,wrongBaseline="ZTF_MARS_STAGE_BASELINE",
        wrongAtlas="ZTF_MARS_STAGE_ATLAS",absentSpectra="ZTF_MARS_STAGE_SPECTRA",
        m20NoConsent="ZTF_MARS_STAGE_M20_CONTINUATION",modelClaimDrift="ZTF_MARS_STAGE_MODEL_REREAD",
        unexpectedModel="ZTF_MARS_STAGE_UNEXPECTED_MODEL",modelNotHeld="ZTF_MARS_STAGE_MODEL_NOT_HELD")
    assert expected[case]==reason,(case,reason)
    return dict(case=case,field=field,reason=reason,result=result)


if __name__=="__main__":
    assert safe(atlas)==atlas
    handle=api.open(atlas)
    try:
        original=api.info(handle)
        atlas_identity=identity(atlas)
        size=(original[3]<<32)|original[4]
        atlas_sha=api.digest(handle,size,lambda:None)
        assert atlas_sha==stage["ATLAS_SHA256"] and api.info(handle)==original and identity(atlas)==atlas_identity
        with tempfile.TemporaryDirectory(prefix="mars-hook-",dir=HERE) as name:
            modes=("orionModel","m20NoModel","wrongBaseline","wrongAtlas","absentSpectra",
                   "m20NoConsent","modelClaimDrift","unexpectedModel","modelNotHeld")
            cases=[attempt(mode,Path(name),handle,original,atlas_identity) for mode in modes]
    finally:
        api.close(handle)
    print(json.dumps(dict(cases=cases,atlasBytes=size,atlasSha256=atlas_sha,realWindowsCustody=True,
        nativeOutcomesSimulated=True,nativeAdmission=False,pixInsightStarted=False,scientificClosures=0),indent=2))
