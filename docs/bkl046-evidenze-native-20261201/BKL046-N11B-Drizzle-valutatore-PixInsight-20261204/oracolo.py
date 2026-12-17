from hashlib import sha256
import io
import json
from pathlib import Path
import runpy
import sys
import zipfile

HERE=Path(__file__).parent
ROOT=HERE.parent
NATIVE=ROOT/"BKL046-N11B-Drizzle-ingressi-PixInsight-20261204"
XDRZ=ROOT/"BKL046-Orion-XDRZ-DQ-monocromatico-20261204"
UNC=ROOT/"BKL046-N11B-Drizzle-incertezza-centro-20261204"
PACKAGE="38927ba9095fc6787806bfea3a01e0bc6a3d834ff8ad1b7ba50f161e8191039c"
PLAN="526780857f57a2593fa44ca4a11d6f92482f25a3b45c8fc01c3a4618280bbc92"
CODEC="53a47f6b8807b0b2bcd0db5e2ae9a948fd18aeb62d770f84988f06c91f9dc316"
UNC_CODE="277def6a5cfe04b98e6bc843a8ec899fd1f23c3f6ee8907fe5a17e237ec71514"
ENGINE_PINS={"resample.py":"00b8d27ed5200ded69d5175b92daa3b2c7f13d5a3ec3442131c1ac62b1d1b49b",
             "cdrizzle.cp312-win_amd64.pyd":"a6a7029c1c3c593784cf437d791bc9a536d6ff5f3ad50c7a8404e3b038845e73"}


def need(ok,message):
    if not ok:
        raise ValueError(message)


def digest(raw):
    return sha256(raw).hexdigest()


def read(path,pin):
    raw=path.read_bytes()
    need(digest(raw)==pin,"PIN:"+path.name)
    return raw


def main():
    report=Path(sys.argv[1])
    read(XDRZ/"verifica.py",CODEC)
    codec=runpy.run_path(str(XDRZ/"verifica.py"))
    read(UNC/"verifica.py",UNC_CODE)
    util=runpy.run_path(str(UNC/"verifica.py"))
    for name,pin in ENGINE_PINS.items():
        read(util["ENGINE"]/"drizzle"/name,pin)
    sys.path[:0]=[str(util["RUNTIME"]),str(util["ENGINE"])]
    import numpy as np
    from drizzle.resample import Drizzle

    checked=read(NATIVE/"N11B-Drizzle-ingressi-PixInsight.zip",PACKAGE)
    case_outputs=[]
    with zipfile.ZipFile(io.BytesIO(checked)) as package:
        raw=package.read("piano.json")
        need(digest(raw)==PLAN,"PLAN_PIN")
        plan=json.loads(raw)
        manifest=json.loads(package.read("manifest.json"))
        for path,row in manifest.items():
            entry=package.read(path)
            need(len(entry)==row["bytes"] and digest(entry)==row["sha256"],"INPUT_PIN")
        matrices={(m["source"],m["phase"],m["mode"]):m for m in plan["matrices"]}
        oy,ox=np.mgrid[-27:28,-27:28]
        iy,ix=np.mgrid[:33,:33]
        input_grid=np.stack([ix,iy,np.ones_like(ix)],axis=-1)
        for case in plan["cases"]:
            phase=case["phase"]
            scale=case["scaleArcsec"]
            p=case["pixfrac"]
            xy=np.stack([(ox-phase)*scale,(oy-phase)*scale],axis=-1)
            areas={
                "reference":util["circle_weights"](np,xy,np.array(case["fixedGridApertureOffsetArcsec"])),
                "registered":util["circle_weights"](np,xy,np.zeros(2)),
            }
            arms=[]
            for mode in ("reference","registered"):
                use=areas[mode]>0
                gy,gx=np.nonzero(use)
                aux=areas[mode][use]
                paths=case["sidecars"][mode]
                matrix=matrices[case["source"],phase,mode]
                absolute=np.asarray(matrix["sourceToReference"])
                reference=input_grid@absolute[:2,:].T
                pixmap=np.ascontiguousarray((reference-16.)*case["relativeScale"]+27.)
                for label in ("quiet","dq-probe"):
                    data=codec["decode_xisf"](package.read(f"{case['source']}/{label}.xisf"),np)
                    xdrz=package.read(paths[label])
                    stamp=codec["decode_mask"](xdrz,np)
                    # Interpret the XDRZ only as an offline candidate; actual convention is witnessed separately.
                    root=codec["ET"].fromstring(xdrz)
                    entered=np.array(root.find(codec["tag"]("AlignmentMatrix")).text.split(","),dtype=float)
                    np.testing.assert_array_equal(entered.reshape(3,3),matrix["candidateSerializedReferenceToSource"])
                    valid=(stamp&0x3f)==0
                    dz=Drizzle(kernel="square",out_shape=ox.shape,fillval="NaN")
                    dz.add_image(data,exptime=1.,pixmap=pixmap,pixfrac=p,in_units="counts",
                                 weight_map=valid.astype("float32"))
                    values=dz.out_img[use].astype(float)
                    weight=dz.out_wht[use].astype(float)
                    need(np.all(np.isfinite(values)) and np.all(weight>0),"REFERENCE_APERTURE_SUPPORT")
                    normalized=weight/weight.max()
                    rate=float(((values-case["pedestal"])*case["ratePerXisfUnit"])@aux/.05**2)
                    arms.append(dict(mode=mode,label=label,xdrzSha256=digest(xdrz),
                                     sourceSha256=manifest[f"{case['source']}/{label}.xisf"]["sha256"],
                                     pixels=np.stack([gx,gy],axis=-1).tolist(),areasArcsec2=aux.tolist(),
                                     normalizedWeights=normalized.tolist(),samples=values.tolist(),rate=rate))
            quiet={a["mode"]:a for a in arms if a["label"]=="quiet"}
            probe={a["mode"]:a for a in arms if a["label"]=="dq-probe"}
            for mode in quiet:
                need(quiet[mode]["samples"]==probe[mode]["samples"] and
                     quiet[mode]["normalizedWeights"]==probe[mode]["normalizedWeights"],"MASKED_PROBE_LEAK")
            contrast=100*(quiet["registered"]["rate"]-quiet["reference"]["rate"])/case["detectorRateAreaNormalized"]
            np.testing.assert_allclose(contrast,case["encodedDifferencePp"],rtol=0,atol=2e-6)
            shape=dict(logicalWidth=55,logicalHeight=55,outputCenterPixel=[27,27])
            case_outputs.append(dict(source=case["source"],phase=phase,pixfrac=p,geometry=shape,
                    normalization=dict(detectorRate=case["detectorRateAreaNormalized"],pedestal=case["pedestal"],
                                       ratePerUnit=case["ratePerXisfUnit"],nominalArea=.05**2),
                    contrastPp=contrast,arms=arms))
    need(len(case_outputs)==8 and sum(len(r["arms"]) for r in case_outputs)==32,"ORACLE_SCOPE")
    oracle=dict(schema="BKL046_N11B_DRIZZLE_CAPTURE_ORACLE_V1",archiveSha256=PACKAGE,planSha256=PLAN,
                nativeConventionVerified=False,cases=case_outputs)
    raw=util["encode"](oracle)
    archive=HERE/"oracolo.zip"
    if not archive.exists():
        with zipfile.ZipFile(archive,"x",compression=zipfile.ZIP_DEFLATED) as z:
            entry=zipfile.ZipInfo("oracolo.json",date_time=(2026,12,4,0,0,0))
            z.writestr(entry,raw,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    with zipfile.ZipFile(archive) as z:
        need(z.namelist()==["oracolo.json"] and z.read("oracolo.json")==raw,"ORACLE_ARCHIVE")
    matrix_error=max(abs(p["contrastPp"]-r["encodedDifferencePp"]) for p,r in zip(case_outputs,plan["cases"],strict=True))
    result=dict(schema="BKL046_N11B_DRIZZLE_CAPTURE_ORACLE_READBACK_V1",cases=len(case_outputs),
                captureVariants=sum(len(row["arms"]) for row in case_outputs),
                samples=sum(len(arm["samples"]) for row in case_outputs for arm in row["arms"]),
                maximumContrastReplayDifferencePp=matrix_error,
                oracleSha256=digest(raw),zipSha256=digest(archive.read_bytes()),nativeExecutions=0)
    print(util["stable"](report,util["encode"](result)))


if __name__=="__main__":
    main()