"""Render a pinned offline oracle for the two Orion phases, including DQ controls."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import runpy
import sys
from types import FunctionType
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).parent.parent
INPUT = ROOT / "BKL046-Orion-F658N-XDRZ-traslazione-20261204/Orione-F658N-XDRZ.zip"
INPUT_SHA = "cc8e8f5e3bdec4552ec7d4b29db5e3d49cce83787f319b1c9504932971c7351e"
CODEC = ROOT / "BKL046-Orion-XDRZ-DQ-monocromatico-20261204/verifica.py"
GEOMETRY = ROOT / "BKL046-N11B-Drizzle-incertezza-centro-20261204/verifica.py"
ENGINE = Path("O:/BKL046-Orion-Drizzle-runtime-registrazione-2.2.0")


def need(ok,reason):
    if not ok:
        raise ValueError(reason)


def digest(raw):
    return sha256(raw).hexdigest()


def read(path,pin):
    raw=path.read_bytes()
    need(digest(raw)==pin,"INPUT_PIN:"+path.name)
    return raw


def module(path,pin):
    read(path,pin)
    return runpy.run_path(str(path))


def encode(value):
    return (json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()


def evaluate(archive):
    codec=module(CODEC,"53a47f6b8807b0b2bcd0db5e2ae9a948fd18aeb62d770f84988f06c91f9dc316")
    geom=module(GEOMETRY,"277def6a5cfe04b98e6bc843a8ec899fd1f23c3f6ee8907fe5a17e237ec71514")
    for name,pin in {
        "resample.py":"00b8d27ed5200ded69d5175b92daa3b2c7f13d5a3ec3442131c1ac62b1d1b49b",
        "cdrizzle.cp312-win_amd64.pyd":"a6a7029c1c3c593784cf437d791bc9a536d6ff5f3ad50c7a8404e3b038845e73",
    }.items():
        read(ENGINE/"drizzle"/name,pin)
    sys.path[:0]=["O:/BKL046-ACS-WFC-runtime-7.2.0",str(ENGINE)]
    import numpy as np
    from drizzle.resample import Drizzle

    plan_raw=archive.read("piano-riferimento.json")
    plan=json.loads(plan_raw)
    manifest=json.loads(archive.read("manifest.json"))
    need(len(manifest)==11 and set(archive.namelist())==set(manifest)|{"manifest.json"},"INPUT_ROSTER")
    for name,expected in manifest.items():
        raw=archive.read(name)
        need({"sha256":digest(raw),"bytes":len(raw)}==expected,"INPUT_MEMBER")
    scale,pixfrac=plan["pixelScaleArcsec"],plan["pixfrac"]
    radius=plan["apertureRadiusArcsec"]
    need((scale,pixfrac,radius)==(.05,.7,.25),"FROZEN_GEOMETRY")
    circle=geom["circle_weights"]
    area_function=FunctionType(circle.__code__,dict(circle.__globals__,SCALE=scale,RADIUS=radius))
    origin=plan["offsetArcsec"]
    yy,xx=np.mgrid[-27:28,-27:28]
    sy,sx=np.mgrid[:33,:33]
    grid=np.stack((sx,sy,np.ones_like(sx)),axis=-1)
    labels=("quiet","dq-probe")
    arrays={name:codec["decode_xisf"](archive.read(name+".xisf"),np) for name in labels}
    normalization=dict(detectorRate=plan["detectorRateAreaNormalized"],pedestal=plan["pedestal"],
                       ratePerUnit=plan["ratePerXisfUnit"],nominalArea=scale**2)
    result=[]
    maximum=0.
    for case in plan["cases"]:
        phase=case["phase"]
        xy=np.stack(((xx-phase)*scale,(yy-phase)*scale),axis=-1)
        arms=[]
        rates={}
        for arm,center in (("fixed",origin),("registered",[0.,0.])):
            area=area_function(np,xy,center)
            np.testing.assert_allclose(float(area.sum()),np.pi*radius**2,atol=1e-14)
            names={name:f"phase-{int(phase*10)}-{arm}-{name}.xdrz" for name in labels}
            rasters={}
            negative={}
            matrix=None
            for name in labels:
                raw=archive.read(names[name])
                sidecar=codec["ET"].fromstring(raw)
                need(sidecar.find(codec["tag"]("SourceImage")).text==name+".xisf","IMAGE_LINK")
                inverse=np.array(sidecar.find(codec["tag"]("AlignmentMatrix")).text.split(","),dtype=float).reshape(3,3)
                current=np.linalg.inv(inverse)
                if matrix is None:
                    matrix=current
                np.testing.assert_array_equal(matrix,current)
                pixmap=np.ascontiguousarray((grid@matrix[:2,:].T)-16.+27.)
                mask=codec["decode_mask"](raw,np)
                valid=(mask&0x3f)==0
                need(np.count_nonzero(~valid)==plan["maskedSamples"],"DQ_COUNT")
                for masked in (True,False):
                    dz=Drizzle(kernel="square",out_shape=xx.shape,fillval="NaN")
                    weight=(valid if masked else np.ones_like(valid)).astype("float32")
                    dz.add_image(arrays[name],exptime=1.,pixmap=pixmap,pixfrac=pixfrac,in_units="counts",weight_map=weight)
                    (rasters if masked else negative)[name]=(dz.out_img,dz.out_wht)
            masked,masked_weights=rasters["quiet"]
            probe,probe_weights=rasters["dq-probe"]
            np.testing.assert_array_equal(masked,probe)
            np.testing.assert_array_equal(masked_weights,probe_weights)
            left,right=negative["quiet"][0],negative["dq-probe"][0]
            supported=(masked_weights>0)&np.isfinite(left)&np.isfinite(right)&np.isfinite(masked)
            effect=np.where(supported,np.abs(right-left),-1.)
            ya,xa=np.unravel_index(effect.argmax(),effect.shape)
            need(effect[ya,xa]>.02,"NO_DQ_SENTINEL")
            use=area>0
            rates[arm]=float(((masked[use].astype(float)-normalization["pedestal"])*normalization["ratePerUnit"])
                             @area[use]/normalization["nominalArea"])
            use[ya,xa]=True
            y,x=np.nonzero(use)
            for name in labels:
                pixels,weights=rasters[name]
                need(np.all(np.isfinite(pixels[use])&(weights[use]>0.)),"ORACLE_SUPPORT")
                arms.append({"mode":arm,"label":name,"sidecarSha256":manifest[names[name]]["sha256"],
                             "sourceSha256":manifest[name+".xisf"]["sha256"],
                             "pixels":np.stack((x,y),axis=-1).tolist(),"area":area[use].tolist(),
                             "values":pixels[use].astype(float).tolist(),
                             "weights":(weights[use]/weights[use].max()).astype(float).tolist(),
                             "sentinel":[int(xa),int(ya)],"sentinelUnmaskedSample":float(negative[name][0][ya,xa]),
                             "sentinelUnmaskedDelta":float(effect[ya,xa])})
        contrast=100*(rates["registered"]-rates["fixed"])/normalization["detectorRate"]
        maximum=max(maximum,abs(contrast-case["serializedContrastPp"]))
        result.append({"phase":phase,"arms":arms,"contrastPp":contrast})
    need(len(result)==2 and maximum<.02 and result[0]["contrastPp"]*result[1]["contrastPp"]<0,
         "ORACLE_REPLAY")
    return {"schema":"BKL046_ORION_F658N_CAPTURE_ORACLE_V1","inputArchiveSha256":INPUT_SHA,
            "inputPlanSha256":digest(plan_raw),"normalization":normalization,
            "logicalGrid":dict(width=55,height=55,center=[27,27]),"cases":result,
            "maxDifferenceFromQuadratureReplayPp":maximum,"nativeConventionVerified":False}


def main():
    report, target=map(Path,sys.argv[1:])
    with ZipFile(BytesIO(read(INPUT,INPUT_SHA))) as z:
        oracle=evaluate(z)
    raw=encode(oracle)
    with ZipFile(target,"x") as z:
        z.writestr(ZipInfo("oracolo.json",date_time=(2026,12,4,0,0,0)),raw,compress_type=ZIP_DEFLATED)
    with ZipFile(target) as z:
        need(z.namelist()==["oracolo.json"] and z.read("oracolo.json")==raw,"ARCHIVE_READBACK")
    compact={"archiveSha256":digest(target.read_bytes()),"oracleSha256":digest(raw),
             "cases":len(oracle["cases"]),
             "sampleCount":sum(len(arm["pixels"]) for row in oracle["cases"] for arm in row["arms"]),
             "maxDifferenceFromQuadratureReplayPp":oracle["maxDifferenceFromQuadratureReplayPp"],
             "contrastPp":[c["contrastPp"] for c in oracle["cases"]],
             "minDqSentinelResponse":min(arm["sentinelUnmaskedDelta"] for c in oracle["cases"] for arm in c["arms"]),
             "nativeExecutions":0}
    with report.open("xb") as file:
        file.write(encode(compact))
    print(json.dumps(compact,sort_keys=True))


if __name__=="__main__":
    main()
