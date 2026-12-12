from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import re
import sys
import warnings

ROOT=Path(__file__).parent
SCI=Path("U:/coordinatore-r4-bkl046/BKL046-DECam-controlli-indipendenti-FITS-v1")
sys.path.insert(0,"O:/BKL046-ACS-WFC-runtime-7.2.0")
import numpy as np
from astropy.io import fits

def require(test,reason):
    if not test:
        raise ValueError(reason)

def pinned(path,pin):
    data=path.read_bytes()
    require(sha256(data).hexdigest()==pin,f"Pin differs: {path}")
    return data

def rawjson(data):
    return json.loads(data)

def percentiles(a):
    return list(map(float,np.percentile(a,[1,50,99])))

def match(science_name,flat_filename):
    if science_name.endswith("_ci[S12]"):
        return science_name.removesuffix("[S12]")==flat_filename
    part=re.fullmatch(r"(CAL_\d{6}_[0-9a-f]{7}-\d{5}rF)_23\.fits",science_name)
    return bool(part and part[1]+"_ci"==flat_filename)

pin="1560d80d8d4f9e489d1d183c40b8296b801d857cdfb44b1241ce2485a48243ce"
manifest=rawjson(pinned(ROOT/"acquisizione.json",pin))
for path,digest in manifest.items():
    pinned(ROOT/path,digest)
science=rawjson(pinned(SCI/"acquisizione.json","95ac803ca984ea42d420e1dadf9475bc6199c393c9c20e026ef64e295cfbe9c9"))
flat_ids={"m83":"22acf1b35c6cc426959b7a38c5f44f4d","cal-59947":"5d8fb680ff32d032a79bc82e5b3b6363",
          "cal-59951":"71ada49813b5055a60dc20ff6d811788","cal-59973":"913cf8865429d9d7a9ae084db9059ec2"}
meta,arrays={},{}
for key,identifier in flat_ids.items():
    archive_rows=rawjson(pinned(ROOT/(key+".reply.json"),manifest[key+".reply.json"]))
    row,=[r for r in archive_rows[1:] if r["md5sum"]==identifier]
    require(row["proc_type"]=="mastercal" and row["prod_type"]=="image" and row["obs_type"]=="dome flat","Archive product differs")
    rows=rawjson(pinned(ROOT/(key+".hdu.reply.json"),manifest[key+".hdu.reply.json"]))
    s12,=[r for r in rows[1:] if r["hdu:EXTNAME"]=="S12"]
    require(s12["md5sum"]==identifier and s12["hdu:CCDNUM"]==23 and s12["hdu:hdu_idx"]==22,"Archive HDU differs")
    path=ROOT/(key+"-S12.fits")
    require(path.stat().st_size%2880==0,"FITS size is not block aligned")
    with fits.open(path,memmap=False,disable_image_compression=True) as stored:
        checksums=[{"hdu":i,"checksum":unit.verify_checksum(),"datasum":unit.verify_datasum()} for i,unit in enumerate(stored)]
    require(all(c["datasum"]==1 for c in checksums),"FITS data checksum invalid")
    if key=="m83":
        pinned(ROOT/"m83-rilettura.fits",manifest[path.name])
        require(all(c["checksum"]==0 for c in checksums),"Expected M83 header checksum discrepancy changed")
    else:
        require(all(c["checksum"]==1 for c in checksums),"FITS combined checksum invalid")
    with warnings.catch_warnings():
        warnings.filterwarnings("error",message="File may have been truncated.*")
        with fits.open(path,memmap=False) as hdus:
            require(len(hdus)==2 and hdus[1].name=="S12","FITS HDU selection differs")
            h,det=hdus[0].header,hdus[1].header
            require(h["FILENAME"]==h["PLFNAME"] and h["FILTER"]==row["ifilter"] and h["OBSTYPE"]=="dome flat","Header identity differs")
            require(det["CCDNUM"]==23,"CCD number differs")
            data=hdus[1].data.astype(float)
            require(data.shape==(s12["hdu:NAXIS2"],s12["hdu:NAXIS1"]),"HDU data shape differs")
            core=data[64:-64,64:-64]
            good=np.isfinite(core)&(core>0)
            scale=float(np.median(core[good]))
            arrays[key]=np.where(good,core/scale,np.nan)
            meta[key]={
                "archiveMd5":identifier,"archiveBasename":Path(row["archive_filename"]).name,
                "subsetSha256":manifest[path.name],"subsetBytes":path.stat().st_size,"pipelineFilename":h["FILENAME"],
                "pipelineVersion":h["PLVER"],"dateObs":h["DATE-OBS"],"ccdNumber":int(det["CCDNUM"]),
                "arrayShape":list(data.shape),"detsec":det.get("DETSEC"),"centralMedian":scale,
                "centralGoodFraction":float(good.mean()),"centralNormalizedPercentiles":percentiles(arrays[key][good]),
                "fitsChecksums":checksums
            }
matches={}
for visit,products in science["visits"].items():
    item=products["sci"]
    with fits.open(SCI/item["file"],memmap=True) as hdus:
        pinned(SCI/item["file"],item["sha256"])
        name=hdus["S12"].header["FLATFIL"]
        key,=[key for key,v in meta.items() if match(name,v["pipelineFilename"])]
        require(hdus[0].header["PLVER"]==meta[key]["pipelineVersion"],"Pipeline version differs")
        matches[visit]={"scienceSha256":item["sha256"],"flatKeyword":name,"archiveProduct":key,
                        "scienceArrayShape":list(hdus["S12"].shape),"scienceDetsec":hdus["S12"].header.get("DETSEC")}
ratios={}
for a,b in combinations(sorted(k for k in arrays if k!="m83"),2):
    A,B=arrays[a],arrays[b]
    keep=np.isfinite(A)&np.isfinite(B)
    values=(A[keep]/B[keep])-1
    ratios[f"{a}/{b}"]={"pixels":int(keep.sum()),"signedDeltaPercentiles":percentiles(values),
                        "medianAbsoluteFraction":float(np.median(abs(values))),
                        "p99AbsoluteFraction":float(np.percentile(abs(values),99))}
report={"schema":"BKL046_DECAM_S12_ARCHIVED_FLAT_LINEAGE_V1","captureSha256":pin,"flats":meta,"visits":matches,
        "normalizedCentralFlatRatios":ratios,"scienceRecalibrated":False,"scientificClosures":0}
with (ROOT / sys.argv[1]).open("x", encoding="utf-8", newline="\n") as out:
    out.write(json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n")
