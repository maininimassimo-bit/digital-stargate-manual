from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from urllib.request import Request,urlopen


API="https://astroarchive.noirlab.edu/api"


def retrieve(url,limit,body=None):
    req=Request(url,data=None if body is None else json.dumps(body).encode("utf-8"),
                headers={} if body is None else {"Content-Type":"application/json"})
    with urlopen(req,timeout=30) as f:
        raw=f.read(limit+1)
    if not raw or len(raw)>limit:
        raise ValueError(f"Oversize response {url}")
    return raw


def main():
    directory,runtime=map(Path,sys.argv[1:])
    sys.path.insert(0,str(runtime))
    import numpy as np
    from astropy.io import fits

    original=(directory/"provenienza-estesa.json").read_bytes()
    pin="9cf57087b60877aa41f3079d0213ec866461cf8208365f0341c43b06fe704d10"
    if sha256(original).hexdigest()!=pin:
        raise ValueError("Calibration provenance differs")
    matches=json.loads(original)["exact"]

    def fetch(label):
        candidate,=matches[label]
        key=candidate["archiveMd5"]
        body=dict(outfields=["md5sum","hdu:hdu_idx","hdu:EXTNAME","hdu:CCDNUM","hdu:NAXIS1","hdu:NAXIS2"],
                  search=[["instrument","decam"],["proc_type","mastercal"],["md5sum",key]])
        metadata=retrieve(API+"/adv_search/find/?rectype=hdu&limit=100",1024*1024,body)
        rows=json.loads(metadata)
        if rows[0]["PARAMETERS"]["json_payload"]!=body or len(rows)>=101:
            raise ValueError("Mismatch in master HDU query")
        names={"N5":36,"N17":48}
        selected=[r for r in rows[1:] if r["hdu:EXTNAME"] in names]
        if len(selected)!=2 or any(int(r["hdu:CCDNUM"])!=names[r["hdu:EXTNAME"]] for r in selected):
            raise ValueError("Different calibration detectors")
        ids=sorted(int(r["hdu:hdu_idx"])+1 for r in selected)
        url=f"{API}/retrieve/{key}/?hdus=0,"+",".join(map(str,ids))
        data=retrieve(url,55*1024*1024)
        checks=[]
        with fits.open(BytesIO(data),disable_image_compression=True) as f:
            if len(f)!=3:
                raise ValueError("Unexpected stored HDUs")
            for hdu in f:
                assertion={}
                for name,validator in (("CHECKSUM",hdu.verify_checksum),("DATASUM",hdu.verify_datasum)):
                    if name in hdu.header:
                        assertion[name]=validator()
                if any(v!=1 for v in assertion.values()):
                    raise ValueError("Calibration FITS checksum mismatch")
                checks.append(assertion)
        actual={}
        with fits.open(BytesIO(data)) as f:
            if f[0].header["FILENAME"]!=candidate["primaryFilename"]:
                raise ValueError("Calibration FILENAME mismatch")
            if {r.name:int(r.header["CCDNUM"]) for r in f[1:]}!=names:
                raise ValueError("Calibration FITS detector mismatch")
            for master in f[1:]:
                v=master.data
                if len(master.shape)!=2 or not np.isfinite(v).any():
                    raise ValueError("Master has no finite pixel data")
                actual[master.name]=dict(ccdNum=names[master.name],shape=list(master.shape),
                    dataSec=master.header.get("DATASEC"),detSec=master.header.get("DETSEC"),
                    centralMedian=float(np.nanmedian(v[256:-256,256:-256])),
                    dtype=str(v.dtype),finiteFraction=float(np.isfinite(v).mean()))
        name=label+"-N5-N17.fits"
        r=dict(label=label,file=name,sha256=sha256(data).hexdigest(),bytes=len(data),url=url,
               master=candidate,selectedHdus=selected,verifiedStoredHdus=checks,
               extensions=actual,hduQuerySha256=sha256(metadata).hexdigest())
        return r,data,metadata

    labels=[key for key,rows in matches.items() if key.endswith(("FLATFIL","BIASFIL")) and len(rows)==1]
    if len(labels)!=4:
        raise ValueError("Expected both bias and flat from each night")
    with ThreadPoolExecutor(max_workers=3) as executor:
        products=list(executor.map(fetch,labels))
    for r,data,metadata in products:
        with (directory/r["file"]).open("xb") as f:
            f.write(data)
        with (directory/(r["label"]+"-hdu.json")).open("xb") as f:
            f.write(metadata)
    with (directory/"master-verificati.json").open("x",encoding="utf-8",newline="\n") as out:
        json.dump(dict(schema="BKL046_ORION_DECAM_EXACT_BIAS_FLAT_V1",provenanceSha256=pin,
                       assets=[r for r,_,_ in products],scientificClosures=0,pixInsightStarted=False),
                  out,indent=2,allow_nan=False)
        out.write("\n")
    for item,_,_ in products:
        print(item["label"],item["extensions"])


if __name__=="__main__":
    main()

