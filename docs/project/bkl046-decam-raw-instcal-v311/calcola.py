from hashlib import sha256
import json
from pathlib import Path
import sys
import warnings

ROOT=Path(__file__).parent
PRIOR=Path("O:/BKL046-DECam-flat-raw-v310")
SCI=Path("U:/coordinatore-r4-bkl046/BKL046-DECam-controlli-indipendenti-FITS-v1")

def require(test,reason):
    if not test:
        raise ValueError(reason)

def pinned(path,pin):
    data=path.read_bytes()
    require(sha256(data).hexdigest()==pin,f"Pin differs: {path}")
    return data

def doc(path,pin):
    return json.loads(pinned(path,pin))

plan=doc(ROOT/"protocollo.json","1127a84ad9daa9ebbc1b0380afda6e8903adcf5151630b0ca15d64a8cdce2255")
previous=doc(PRIOR/"riscontro.json",plan["masterToRawReceipt"])
require(previous["masterToRawPlacementSupported"],"Master placement is missing")
code_path=PRIOR/"calcola.py"
code=pinned(code_path,"85eda7b88389e197ef8511f6d68b3150b8984435294f006c5d9a1338e363e6a5").decode().split("\nplan=json.loads",1)
require(len(code)==2,"Pinned ranker boundary missing")
scope={"__file__":str(code_path),"__name__":"pinned_helpers"}
exec(compile(code[0],str(code_path),"exec"),scope)
np,fits=scope["np"],scope["fits"]
lap,normalized,rank,section=[scope[n] for n in ("lap","normalized","rank","section")]
science=doc(SCI/"acquisizione.json","95ac803ca984ea42d420e1dadf9475bc6199c393c9c20e026ef64e295cfbe9c9")
capture=doc(ROOT/"acquisizione.json","6267d43207f6e0929d3f5c41fd60d77addd3969829558fcadb3f272a43407501")
manifest=capture["sha256"]
visits=[s for s in science["visits"] if s.startswith("c4d_140715_")]
require(len(visits)==3,"M83 scope differs")
regions=[[(y,x) for x in (128,512,1280,1664)] for y in (512,2816)]
results={}
for visit in visits:
    suffix=visit.split("_")[-1]
    raw_name=suffix+"-S12.fits"
    if raw_name not in manifest:
        results[visit]={"status":"RAW_NOT_ACQUIRED"}
        continue
    orig=doc(ROOT/(suffix+".reply.json"),manifest[suffix+".reply.json"])
    item,=[a for a in orig[1:] if a["proc_type"]=="raw" and a["prod_type"]=="image"]
    require(Path(item["archive_filename"]).name==visit+"_ori.fits.fz","Exposure raw filename differs")
    queries=doc(ROOT/(suffix+".hdu.reply.json"),manifest[suffix+".hdu.reply.json"])
    hdu,=[a for a in queries[1:] if a["hdu:EXTNAME"]=="S12"]
    require(hdu["md5sum"]==item["md5sum"] and hdu["hdu:CCDNUM"]==23,"HDU catalogue differs")
    raw_path=ROOT/raw_name
    pinned(raw_path,manifest[raw_name])
    selected=science["visits"][visit]["sci"]
    sci_path=SCI/selected["file"]
    pinned(sci_path,selected["sha256"])
    with fits.open(raw_path,memmap=False,disable_image_compression=True) as stored:
        checksums=[{"checksum":v.verify_checksum(),"datasum":v.verify_datasum()} for v in stored]
        require(all(v["datasum"]==1 for v in checksums),"Raw stored FITS data checksum differs")
    with warnings.catch_warnings():
        warnings.filterwarnings("error",message="File may have been truncated.*")
        with fits.open(raw_path,memmap=False) as raw,fits.open(sci_path,memmap=False) as sci:
            rh,sh=raw[0].header,sci[0].header
            identity={k:rh[k] for k in ("EXPNUM","OBSID","DATE-OBS","FILTER","EXPTIME")}
            require(all(sh[k]==v for k,v in identity.items()),f"Raw/SCI identity differs: {visit}")
            ra,sa=raw["S12"],sci["S12"]
            require(len(raw)==2 and ra.header["CCDNUM"]==sa.header["CCDNUM"]==23 and
                    ra.header["DETECTOR"]==sa.header["DETECTOR"],"S12 physical detector differs")
            require(ra.shape==(hdu["hdu:NAXIS2"],hdu["hdu:NAXIS1"]),"Raw active HDU dimensions differ")
            sec=ra.header["DATASEC"]
            x0,x1,y0,y1=section(sec)
            ny,nx=ra.shape
            require(1<=x0<=x1<=nx and 1<=y0<=y1<=ny,"Bad DATASEC")
            active=ra.data[y0-1:y1,x0-1:x1].astype(float)
            reduced=sa.data.astype(float)
            ltv=[sa.header.get(k) for k in ("LTV1","LTV2")]
            geometry={"rawDataSec":sec,"rawDetSec":ra.header.get("DETSEC"),"instcalDetSec":sa.header.get("DETSEC"),
                      "instcalLtv":ltv,"activeShape":list(active.shape),"instcalShape":list(reduced.shape)}
    margins=tuple(a-b for a,b in zip(active.shape,reduced.shape,strict=True))
    require(margins==(2,2),"Unexpected active and InstCal shapes")
    z=lap(reduced)
    patterns=[[normalized(z[y:y+128,x:x+128]) for y,x in rows] for rows in regions]
    candidates,top=rank(active,margins,regions,patterns)
    positions={(v["best"]["dx"],v["best"]["dy"],v["best"]["flipX"],v["best"]["flipY"]) for v in top}
    valid=len(positions)==1 and all(v["margin"]>=.04 and v["best"]["scoreByBand"][i]>=.15 for i,v in enumerate(top))
    mapping=list(next(iter(positions))) if valid else None
    results[visit]={"status":"PLACEMENT_SUPPORTED" if valid else "PLACEMENT_NOT_SUPPORTED","identity":identity,
                    "archiveMd5":item["md5sum"],"rawSha256":manifest[raw_name],"fitsChecksums":checksums,"geometry":geometry,
                    "rankedBands":top,"candidates":candidates,"rawPlacement":mapping}
accepted=[v["rawPlacement"] for v in results.values() if v["status"]=="PLACEMENT_SUPPORTED"]
tested=sum(v["status"]!="RAW_NOT_ACQUIRED" for v in results.values())
can_compose=(len(accepted)==tested and tested>=2 and len({tuple(a) for a in accepted})==1 and not any(accepted[0][2:]))
composed=None
if can_compose:
    master=previous["placementDxDyFlipXFlipY"]
    require(not any(master[2:]),"Unexpected master orientation")
    composed=[m-a for m,a in zip(master[:2],accepted[0][:2],strict=True)]
    require(all(0<=x<=6 for x in composed),"Master would fall outside InstCal footprint")
ltv_agrees=None
if can_compose:
    ltv_agrees=all(result["geometry"]["instcalLtv"]==[-ix for ix in result["rawPlacement"][:2]]
                   for result in results.values() if result["status"]=="PLACEMENT_SUPPORTED")
report={"schema":plan["schema"],"ltvAgreesWithMeasuredPlacement":ltv_agrees,"results":results,"rawPairsTested":tested,"rawPairsSupported":len(accepted),
        "masterToInstCalOffsetDxDyZeroBased":composed,"flatApplied":False,"scientificClosures":0}
with (ROOT / sys.argv[1]).open("x", encoding="utf-8", newline="\n") as out:
    out.write(json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n")
