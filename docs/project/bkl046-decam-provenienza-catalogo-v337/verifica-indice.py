from hashlib import sha256
import json
from pathlib import Path
import re
import sys

root=Path(__file__).parent
cohort={"NGC1291":{514178,704234,791385},"NGC253":{570482}}
delve={"NGC1291":591263,"NGC253":797452}
keys=("EXPNUM","MAGZERO","MAGZPT","PHOTREF","PHOTFLAG","PLVER","AIRMASS","BUNIT","NPHTMTCH","MAGZUNC")

def require(valid,message):
    if not valid:
        raise ValueError(message)

def read(path,pin):
    raw=Path(path).read_bytes()
    require(sha256(raw).hexdigest()==pin,"Pin differs: "+str(path))
    return json.loads(raw)

def lookup(number):
    q=(root/f"exp-{number}.indexed-request.json").read_bytes()
    r=(root/f"exp-{number}.indexed-reply.json").read_bytes()
    rows=json.loads(r)
    require(1<len(rows)<80 and rows[0]["PARAMETERS"]["json_payload"]==json.loads(q),"Incomplete or changed query")
    images=[]
    excluded=0
    for row in rows[1:]:
        if row["prod_type"]!="image":
            continue
        if row["EXPNUM"]!=number:
            excluded+=1
            continue
        require(row["original_filename"].endswith(f"DECam_{number:08d}.fits.fz") and
                row["instrument"]=="decam" and row["proc_type"]=="instcal" and
                row["ifilter"].split()[0]=="g","Unexpected selected row")
        require(re.fullmatch(r"[a-f0-9]{32}",row["md5sum"]),"Missing archive ID")
        images.append({k:row[k] for k in (*keys,"archive_filename","md5sum")})
    require(len(images)==len({p["md5sum"] for p in images})==2,"Unexpected image product count")
    return {"requestSha256":sha256(q).hexdigest(),"responseSha256":sha256(r).hexdigest(),
            "images":images,"nonmatchingImageRowsExcluded":excluded}

def main(out):
    base=read("O:/BKL046-DECam-controllo-campo-v336/riscontro.json","ae36caad803eead9c01802e475e470616e69e74faba22ff57310d361105693e7")
    hdr=read("O:/BKL046-DECam-XP-g-r-v327/riscontro.json","1fd2ea9673603f6bad6778b801ee5e41a0ead11fa354ecae003792a622bbd7c4")
    report={}
    for field,science in cohort.items():
        vrows=base["train" if field=="NGC1291" else "test"]
        require({r["testExp"] for r in vrows}==science and {r["catalogExp"] for r in vrows}=={delve[field]},
                "Exposure IDs differ from v336")
        chosen={p["header"]["g"]["EXPNUM"]:p["header"]["g"] for p in hdr["pairs"] if p["field"]==field}
        require(set(chosen)==science,"Unexpected science provenance")
        checks={}
        for number in sorted(science):
            node=lookup(number)
            original=[p for p in node["images"] if p["archive_filename"].endswith("_ooi_g_v1.fits.fz")]
            require(len(original)==1,"The selected product is ambiguous")
            require(all(original[0][k]==chosen[number][k] for k in ("PHOTREF","MAGZERO","MAGZPT")),"Index differs from local FITS")
            alternatives=[p for p in node["images"] if p!=original[0]]
            for a in alternatives:
                a["deltaMagzeroFromUsedProduct"] = None if a["MAGZERO"] is None else a["MAGZERO"]-original[0]["MAGZERO"]
            checks[str(number)]=node
        index=lookup(delve[field])
        nonnull=[a for a in index["images"] if a["MAGZERO"] is not None]
        require(len(nonnull)==2,"Reference products incomplete")
        report[field]={"science":checks,"catalogueBestExposure":delve[field],
                       "catalogueExposureArchive":index,
                       "catalogueExposureArchiveVersionMagzeroSpan":max(a["MAGZERO"] for a in nonnull)-min(a["MAGZERO"] for a in nonnull),
                       "scienceUsedPhotref":sorted({h["PHOTREF"] for h in chosen.values()}),
                       "referenceExposureArchivePhotref":sorted({a["PHOTREF"] for a in nonnull})}
    result={"schema":"BKL046_DELVE_BEST_EXPOSURE_INDEX_PROVENANCE_V1","fields":report,
            "scienceFitsKeywordReadbackMatched":True,"catalogueExposureHeaderIndexOnly":True,
            "delveReductionProductIdentityProven":False,"scientificClosures":0}
    raw=(json.dumps(result,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
    with Path(out).open("xb") as f:
        f.write(raw)
    print(sha256(raw).hexdigest())
main(sys.argv[1])