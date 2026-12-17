"""Compare native and PSF-matched VPHAS+ on the exact same M8 sky samples."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys

ROOT=Path("O:/")
PARENT=ROOT/"BKL046-M8-Fotometria-Interepoca-20261207"
DRIVER="4071ae1c8ffac0ca6354f5a529d7b6446f22db8a8d6abf0966d2c7dbc571a225"
REPORT="b6cd8072da0b159632adf839e0def88c1f6efd8a9468b166546b8cf472ad9482"
BANDS=("ha","r","i")


def need(condition,reason):
    if not condition:
        raise ValueError(reason)


def pinned(path,digest):
    raw=Path(path).read_bytes()
    need(sha256(raw).hexdigest()==digest,f"INPUT_PIN:{path.name}")
    return raw


def main(raw_dir,base,transfer_sha,output):
    context={"__name__":"m8_matched_support"}
    exec(compile(pinned(PARENT/"confronta.py",DRIVER),str(PARENT/"confronta.py"),"exec"),context)
    np=context["np"]
    source=context["pinned"]
    prior=json.loads(pinned(PARENT/"con-blocchi.json",REPORT))
    transfer=json.loads(pinned(base/"riscontro.json",transfer_sha))
    need(transfer["schema"]=="BKL046_M8_VPHAS_PSF_KERNEL_TRANSFER_V1"
         and len(transfer["kernels"])==6 and not transfer["absoluteFourArcsecResponseQualified"],
         "TRANSFER_SCOPE")
    coverage=json.loads(source("BKL046-M8-ZTF-Gaia-Copertura-20261207/risultato.json"))
    matches=pinned(base/"campioni-psf.npz",transfer["matchedSampleTableSha256"])
    raw=pinned(ROOT/"BKL046-M8-ZTF-Gaia-Copertura-20261207/flussi.npz",coverage["convolvedFluxSha256"])
    names=sorted(prior["zeropoints"])
    with np.load(BytesIO(raw)) as archive:
        need(set(names)==set(archive.files),"FIXED_VISITS")
        flux=np.stack([archive[k] for k in names])
    zp=prior["zeropoints"]
    anchor=zp[prior["zeropointReferenceVisit"]]
    for name in names:
        header=context["fits"].getheader(raw_dir/f"{name}-sciimg.fits")
        need(float(header["MAGZP"])==zp[name],"MAGZP_REPLAY")
    flux*=np.array([10**((anchor-zp[name])/2.5) for name in names])[:,None,None]
    with np.load(BytesIO(matches)) as arrays:
        matched=[arrays[b] for b in BANDS]
        support=arrays["common"]
    with np.load(BytesIO(source("BKL046-M8-Pesi-Pixel-20261207/campioni.npz"))) as originals:
        sky=context["SkyCoord"](originals["ra"],originals["dec"],unit="deg")
        native=[originals[b+"_flux"] for b in BANDS]
        valid=np.logical_and.reduce([np.isfinite(b)&(originals[k+"_quality"]>=90)
                                      for b,k in zip(native,BANDS,strict=True)])
    need(np.array_equal(support,np.logical_and.reduce([np.isfinite(b) for b in matched]))
         and np.all(valid[support]) and int(support.sum())==transfer["commonThreeBandKernelSupport"],
         "COMMON_SAMPLE_IDENTITY")
    e18=np.array([k.startswith("2018") for k in names])
    yearly=(np.isfinite(flux[e18]).sum(axis=0),np.isfinite(flux[~e18]).sum(axis=0))
    metrics=context["load_m20_metrics"](lambda *_:None)
    output_panels={}
    for field in ("119","153"):
        data,slots=context["shassa_reference"](field,sky)
        output_panels[field]={}
        for minimum in (1,2):
            both=support&(yearly[0]>=minimum)&(yearly[1]>=minimum)
            previous=prior["shassaFields"][field][str(minimum)]
            result={role:metrics(np,sky,slots,data,bands,both,flux,names)
                    for role,bands in (("native",native),("matched",matched))}
            same=(result["native"],result["matched"])
            need(all(a[k]==b[k] and a[k]<=previous[k] for k in ("pixels","cells","samples") for a,b in (same,)),
                 "UNMATCHED_COMPARISON")
            output_panels[field][str(minimum)]=result
    report=dict(schema="BKL046_M8_VPHAS_PSF_DIFFUSE_MATCHED_COMPARISON_V1",
                inputTransferSha256=transfer_sha, parentReportSha256=REPORT,parentDriverSha256=DRIVER,
                sourceSupportShared=True, ztfScaleAndVisitsUnchanged=True,
                absolutePsfOrDiffuseCalibrationQualified=False, scientificClosures=0,nativeExecutions=0,
                shassaFields=output_panels)
    with output.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    main(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3],Path(sys.argv[4]))
