from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile

FITS_READER="84c509aea5ad9d28d5851e03c7dfc96188cb13f4214aa7c988e3a23a2749a8a4"
REGISTRATION="ed5f0a899dcffbd82045ff04aa5417b5f74821cb1b86a4eb45bf68a61c11b0b1"
APERTURE="c41359c2ea48c2d0a711a17a3a058b17b180e6ac57fbac7aa968163e3c3b4022"


def exact(path,pin):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError(f"Code pin differs: {path.name}")
    return raw.decode("utf-8")


def change(source,old,new):
    if source.count(old)!=1:
        raise ValueError("Frozen software integration boundary differs")
    return source.replace(old,new)


def load_reader(reader_path,registration_path,settings,np):
    spatial={"__name__":"fixed_aperture"}
    method_path=reader_path.with_name("misura.py")
    exec(compile(exact(method_path,APERTURE),str(method_path),"exec"),spatial)
    registration=exact(registration_path,REGISTRATION)
    signature="def score(field,science,dq,stars,settings,patch,np):"
    registration=change(registration,signature,
        "def score(field,science,dq,stars,settings,patch,np,treatment=None):")
    registration=change(registration,"    cases=[]",
        """    if treatment is not None:
        measured = model(patch(treatment,stars,12).astype(float),0,0,0)
        return measured["shiftAndCurvature"]
    cases=[]""")
    native={"__name__":"qualified_registration_math"}
    exec(compile(registration,str(registration_path),"exec"),native)

    def phased_grid(q,direction,shift):
        h,w=q.shape
        stride=settings["grid"]["stride"]
        return [(x,y)
                for y in range(stride//2+(shift if direction=="y" else 0),h-stride//2,stride)
                for x in range(stride//2+(shift if direction=="x" else 0),w-stride//2,stride)
                if (q[y-16:y+17,x-16:x+17]==0).sum()>=.8*33**2]

    def diagnostics(field,reference,treated,quality,astro):
        injection_settings={"background":{"amplitudeDn":64,"periodPixels":64,"phaseDeg":90}}
        result=native["score"](field,reference,quality,astro,injection_settings,spatial["patches"],np,
                              treatment=treated)
        # Native readbacks have no known true offset or gain. Report distances to identity.
        diag={"medianEstimatedGainPercent":result["medianEstimatedGainPercent"],
              "medianEstimatedShiftPx":result["medianEstimatedShiftPx"],
              "p95DistanceFromZeroGainPp":result["p95AbsoluteGainErrorPp"],
              "p95DistanceFromZeroShiftPx":result["p95VectorShiftErrorPx"]}
        backgrounds={}
        for direction in ("x","y"):
            boxes=[grid for shift in settings["grid"]["offsets"] for grid in phased_grid(quality,direction,shift)]
            mapped=spatial["background_delta"](reference,treated,quality,boxes)
            backgrounds[direction]={"boxes":len(boxes),"p05p50p95Dn":np.percentile(mapped,[5,50,95]).tolist()}
        return dict(pixelRegistration=diag,phasedBackground=backgrounds)

    loader={"__name__":"paired_fits_review","__file__":str(reader_path),"diagnostics":diagnostics}
    source=exact(reader_path,FITS_READER)
    source=change(source,"                            backgroundDeltaDnP05P50P95=quantiles(delta))",
        "                            backgroundDeltaDnP05P50P95=quantiles(delta),\n"
        "                            **diagnostics(field,reference,edited,quality,astro))")
    exec(compile(source,str(reader_path),"exec"),loader)
    return loader["compare"]


def fixture(store,source_root,protocol,scratch,reader,registration,output):
    sys.path.insert(0,str(source_root))
    from astropy.io import fits
    import numpy as np
    settings=json.loads(protocol.read_bytes())
    measure=load_reader(reader,registration,settings,np)

    gain,zero=131072.0,-1024.0
    unit="BKL046 NUMERICAL FIXTURE"
    def encode(path,data,header):
        header=header.copy()
        header["BUNIT"]=unit
        product=fits.PrimaryHDU(np.asarray((data-zero)/gain,dtype=np.float32),header=header)
        product.add_checksum(when="2026-12-03T00:00:00")
        product.writeto(path,checksum=False)
        return {"file":path.name,"sha256":sha256(path.read_bytes()).hexdigest(),"byteLength":path.stat().st_size}

    results={}
    for case in settings["fixtureCases"]:
        with tempfile.TemporaryDirectory(prefix="ZTF-paired-verify-",dir=scratch) as name:
            folder=Path(name)
            binding={"schema":"BKL046_ZTF_FITS_PAIRED_v1","fields":{}}
            for field in settings["fields"]:
                src=store/"BKL046-MARS-ZTF-coppia-continua-v1-input"/f"{field}-sci.fits"
                pixels,header=fits.getdata(src,header=True,memmap=False)
                data=pixels.astype(float)
                identity=encode(folder/f"{field}-identity.fits",data,header)
                neighbor=np.roll(data,-1,axis=1)
                neighbor[:,-1]=data[:,-1]
                shifted=data+case["dx"]*(neighbor-data)
                probe=shifted*(1+case["gain"])+case["offsetDn"]
                treatment=encode(folder/f"{field}-treatment.fits",probe,header)
                binding["fields"][field]=dict(identity=identity,treatment=treatment,encodedUnit=unit,
                                              dnPerEncodedUnit=gain,dnAtEncodedZero=zero)
            report=measure(store,folder,binding)
        for field,row in report["results"].items():
            if row["wcsMaxErrorArcsec"]!=[0,0]:
                raise ValueError("Fixture WCS was intended to remain identical")
            diag=row["pixelRegistration"]
            bounds=settings["fixtureChecks"]
            if abs(diag["medianEstimatedGainPercent"]-100*case["gain"])>bounds["gainMedianAbsErrorPp"]:
                raise ValueError("Known gain not reproduced")
            x_shift,y_shift=diag["medianEstimatedShiftPx"]
            tolerance=bounds["positiveShiftMedianAbsPx" if not case["dx"] else "shiftMedianAbsErrorPx"]
            if max(abs(x_shift-case["dx"]),abs(y_shift))>tolerance:
                raise ValueError("Known test shift not reproduced")
        results[case["name"]]=report
    result=dict(results=results,protocolSha256=sha256(protocol.read_bytes()).hexdigest(),
                syntheticFITS=True,nativeProvenanceVerified=False,scientificClosures=0,nativeExecutions=0)
    with output.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(result,f,indent=2,sort_keys=True,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    fixture(*(Path(value) for value in sys.argv[1:]))
