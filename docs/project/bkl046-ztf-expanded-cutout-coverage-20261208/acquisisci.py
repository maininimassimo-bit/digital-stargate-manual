"""Acquire larger cutouts for the frozen ZTF PSF transfer roster."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import gzip
import json
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from urllib.error import URLError

ROOT=Path(__file__).parent
PRIOR=ROOT.parent/"BKL046-ZTF-PSF-Trasferimento-Multiennale-20261208"
PLAN_PIN="752d78b9316bb899e7e2f802e4337eb47583390e89776b048ecf7a11ad9e77e6"
REPORT_PIN="ce671da89ce1b0dc3292d6ef7ef045d19c65eb62c23017be2cf96b9daa74780c"
MEASUREMENT_PIN="9b25cdf9ed1706266405a9e5a9571a1e7a4a4360532b21cc9eac391df4aeb045"
ACQ_PIN="ea7cd2571e83dd89ffee6d2148b58088463a0e851aed3353f7cc09d4a0eb57e2"
RECOVERY_PIN="1dc01cc39ece0cbd8c1bab1e8510719ac4d88f661981bf9f2f9429d2c0903510"
CENTER="270.675,-22.971667"
SIZES=(8,7,9)

def sha(raw):
    return sha256(raw).hexdigest()

def validate(file,pin):
    raw=file.read_bytes()
    if sha(raw)!=pin:
        raise ValueError(f"Pin differs: {file.name}")
    return raw

def dump(name,obj):
    with (ROOT/name).open("x",encoding="utf-8",newline="\n") as file:
        json.dump(obj,file,indent=2,sort_keys=True)
        file.write("\n")

def base(stub,name):
    return f"https://irsa.ipac.caltech.edu/ibe/data/ztf/products/sci/{stub[:4]}/{stub[4:8]}/{stub[8:]}/{name}"

def get(url):
    request = Request(url,headers={"User-Agent":"DigitalStarGate-archive-research/1.0"})
    with urlopen(request,timeout=12) as response:
        raw = response.read(8_000_001)
    if len(raw)>8_000_000 or not raw:
        raise ValueError("Unexpected product size")
    header=gzip.decompress(raw) if raw.startswith(bytes((31,139))) else raw
    if not header.startswith(b"SIMPLE  =") or len(header)%2880 or len(header)>8_000_000:
        raise ValueError("Not a bounded FITS stream")
    return raw

def new_psf(ref):
    name=f"ztf_{ref}_000282_zr_c11_o_q2_sciimgdaopsfcent.fits"
    url=base(ref,name)
    attempts=[]
    for candidate in (url+"?gzip=true",url+"?format=fits",
                      url.replace("irsa.ipac.caltech.edu","irsawebops2.ipac.caltech.edu")+"?gzip=false"):
        try:
            raw=get(candidate)
        except (URLError,TimeoutError,ValueError,OSError) as exc:
            attempts.append({"url":candidate,"error":str(exc)})
            continue
        with (ROOT/"new-psf"/name).open("xb") as file:
            file.write(raw)
        return {"ref":ref,"file":name,"url":candidate,"sha256":sha(raw),"attempts":attempts}
    return {"ref":ref,"unavailable":True,"attempts":attempts}

def download(ref):
    attempts=[]
    for size in SIZES:
        selected=[]
        for kind in ("sciimg","mskimg"):
            name=f"ztf_{ref}_000282_zr_c11_o_q2_{kind}.fits"
            query=urlencode({"center":CENTER,"size":f"{size}arcmin","gzip":"true" if size==7 else "false"},safe=",")
            url=base(ref,name)+"?"+query
            try:
                raw=get(url)
            except (URLError,TimeoutError,ValueError,OSError) as exc:
                attempts.append({"url":url,"error":str(exc)})
                continue
            selected.append((raw,{"ref":ref,"kind":kind,"file":name,"url":url,"sha256":sha(raw),"sizeBytes":len(raw)}))
        if len(selected)==2:
            for raw,entry in selected:
                with (ROOT/"cutouts"/entry["file"]).open("xb") as file:
                    file.write(raw)
            return {"ref":ref,"sizeArcmin":size,"products":[entry for _,entry in selected],"attempts":attempts}
    return {"ref":ref,"products":[],"attempts":attempts}

def main():
    before=json.loads(validate(PRIOR/"protocollo.json",PLAN_PIN))
    validate(PRIOR/"riscontro-esplorativo.json",REPORT_PIN)
    validate(PRIOR/"misura.py",MEASUREMENT_PIN)
    previous=json.loads(validate(PRIOR/"acquisizione.json",ACQ_PIN))["psfProducts"]
    recovered=json.loads(validate(PRIOR/"recupero.json",RECOVERY_PIN))
    available={row["ref"] for row in previous+recovered if not row.get("unavailable")}
    refs=sorted(ref for pair in before["pairs"] for ref in pair["visits"])
    missing=sorted(set(refs)-available)
    dump("protocollo.json",{
        "schema":"BKL046_ZTF_EPOCH_TRANSFER_EXPANDED_FOOTPRINT_V1",
        "originalPlanSha256":PLAN_PIN,"originalExploratoryReportSha256":REPORT_PIN,
        "measurementSha256":MEASUREMENT_PIN,"originalAcquisitionSha256":ACQ_PIN,
        "originalRecoverySha256":RECOVERY_PIN,"pairs":before["pairs"],"cutoutCenter":CENTER,
        "cutoutPriorityArcmin":SIZES,"minimumPairsStars":before["minimumPairsStars"],
        "nominalFactor":1.0,"primaryFactor":1.1,"descriptiveFactor":0.85,
        "selection":"Use first size with science and mask both retrieved. Where unavailable, retain the original two bytestrings. Use matched stellar support across widths for each pair.",
        "comparisons":"Report all measurable pairs, newly measurable pairs, and the repeat assessment of formerly measurable pairs. No fit or width selection on this cohort."
    })
    for name in ("cutouts","new-psf"):
        (ROOT/name).mkdir()
    with ThreadPoolExecutor(max_workers=6) as pool:
        psf_futures=[pool.submit(new_psf,ref) for ref in missing]
        cutouts=list(pool.map(download,refs))
        psfs=[future.result() for future in psf_futures]
    dump("acquisizione.json",{"cutouts":cutouts,"centrePSFRetries":psfs})
    print(json.dumps({"cutoutPairsAvailable":sum(bool(row["products"]) for row in cutouts),
                      "psfsRecovered":sum(not row.get("unavailable") for row in psfs)}))

if __name__=="__main__":
    main()