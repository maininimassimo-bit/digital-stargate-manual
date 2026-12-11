from concurrent.futures import ThreadPoolExecutor
from hashlib import file_digest,sha256
from io import BytesIO
import json, math, re, sys, time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request,urlopen

CENSUS_PIN="042f9c3a9fcabd45b46643f488ae1e1c15f94d2aa1572912bafddd0558bf5f3d"
CODES={4096,8192}
END=57599
KEYS=("ROOTNAME","PROPOSID","INSTRUME","DETECTOR","FILTER","TARGNAME","EXPSTART","EXPTIME","EXPFLAG",
      "SCAN_TYP","PCTECORR","FLUXCORR","APERTURE","OBSMODE")
BANDS=("F438W","F606W","F814W")

def sha(path):
    with path.open("rb") as f:
        return file_digest(f,"sha256").hexdigest()
def write(path,obj):
    b=(json.dumps(obj,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    if path.exists():
        if path.read_bytes()!=b:
            raise ValueError(f"Frozen output differs: {path.name}")
    else:
        with path.open("xb") as f:
            f.write(b)
    return sha256(b).hexdigest()

def selected(census):
    rows=census["groupsWithCandidate"]
    return [dict(program=g["program"], target=g["target"], catalogTriplets=g["count"],
                 assessed=[dict(rows=[{k:r[k] for k in ("obs_id","filters","t_exptime","dataRights","t_min")} for r in item["rows"]])
                           for item in g["triplets"]])
            for g in rows if (g["program"],g["target"]) in ((11923,"NGC-1850"),(17362,"TYC-4212-455-1"),(17682,"TYC-4212-455-1"))
            or g["program"]==17915]

def fetch(root,obs):
    uri="mast:HST/product/"+obs+"_flc.fits"
    url="https://mast.stsci.edu/api/v0.1/Download/file?"+urlencode({"uri":uri})
    path=root/"headers"/f"{obs}.bin"
    missing=path.with_suffix(".missing.json")
    request=Request(url,headers={"Range":f"bytes=0-{END}"})
    if not path.exists() and not missing.exists():
        for attempt in range(4):
            try:
                with urlopen(request,timeout=20) as r:
                    if r.status!=206 or not re.fullmatch(rf"bytes 0-{END}/[0-9]+",r.headers.get("Content-Range","")):
                        raise ValueError(f"Unexpected ranged response: {obs}")
                    raw=r.read(END+2)
                if len(raw)!=END+1 or not raw.startswith(b"SIMPLE  ="):
                    raise ValueError(f"Invalid FITS header bytes: {obs}")
                with path.open("xb") as f:
                    f.write(raw)
                break
            except HTTPError as e:
                if e.code==404:
                    write(missing,dict(status=404,url=url))
                    break
                if e.code not in (408,429,500,502,503,504) or attempt==3:
                    raise
                time.sleep(2+attempt)
            except (TimeoutError,URLError):
                if attempt==3:
                    raise
                time.sleep(2+attempt)
    return obs,url,path if path.exists() else missing

def inspect(item,fits):
    obs,url,path=item
    if path.suffix==".json":
        value=json.loads(path.read_bytes())
        if value!=dict(status=404,url=url):
            raise ValueError(f"Unexpected recorded missing outcome: {obs}")
        return dict(obs=obs,url=url,status=404,sha256=sha(path))
    raw=path.read_bytes()
    if len(raw)!=END+1:
        raise ValueError(f"Ranged FITS altered: {obs}")
    prefix=BytesIO(raw)
    h=fits.Header.fromfile(prefix)
    sci=fits.Header.fromfile(prefix)
    if h["NAXIS"]!=0 or sci["EXTNAME"]!="SCI" or h["ROOTNAME"].lower()!=obs:
        raise ValueError(f"Unexpected FITS structure or identity: {obs}")
    info={k:h.get(k) for k in KEYS}
    info.update({k:sci.get(k) for k in ("RA_APER","DEC_APER","CCDCHIP","NAXIS1","NAXIS2","BUNIT")})
    return dict(obs=obs,url=url,status=206,sha256=sha256(raw).hexdigest(),header=info)

def distance(a,b):
    x,y,z,w=map(math.radians,(a["RA_APER"],a["DEC_APER"],b["RA_APER"],b["DEC_APER"]))
    q=math.sin((y-w)/2)**2+math.cos(y)*math.cos(w)*math.sin((x-z)/2)**2
    return 7200*math.degrees(math.asin(math.sqrt(min(1,q))))

def check(s,obs):
    res=[]
    for group in s["groups"]:
        items=[]
        for triplet in group["assessed"]:
            rows=triplet["rows"]
            headers=[obs[r["obs_id"]].get("header") for r in rows]
            failures=[]
            if any(h is None for h in headers):
                failures.append("MISSING_FLC")
            else:
                for r,h in zip(rows,headers,strict=True):
                    if (h["PROPOSID"],h["FILTER"],h["TARGNAME"],h["INSTRUME"],h["DETECTOR"])!=(
                            group["program"],r["filters"],group["target"],"WFC3","UVIS"):
                        failures.append("IDENTITY_MISMATCH:"+r["obs_id"])
                    if not math.isclose(h["EXPTIME"],r["t_exptime"],abs_tol=1e-5):
                        failures.append("DURATION_MISMATCH:"+r["obs_id"])
                    if h["SCAN_TYP"]!="N":
                        failures.append("NOT_FIXED:"+r["obs_id"])
                    if (h["EXPFLAG"],h["PCTECORR"],h["FLUXCORR"],h["BUNIT"])!=("NORMAL","COMPLETE","COMPLETE","ELECTRONS"):
                        failures.append("CALIBRATION_OR_FLAG:"+r["obs_id"])
                span=max(h["EXPSTART"] for h in headers)-min(h["EXPSTART"] for h in headers)
                if span>s["maxTimeSpanDays"]:
                    failures.append("TIME_SPAN")
                if any(h[k] is None for h in headers for k in ("RA_APER","DEC_APER")):
                    failures.append("NO_POINTING")
                elif max(distance(a,b) for i,a in enumerate(headers) for b in headers[:i])>s["maxPointingArcsec"]:
                    failures.append("POINTING")
            items.append(dict(observations=[r["obs_id"] for r in rows],failures=failures))
        res.append(dict(program=group["program"],target=group["target"],reportedCatalogTriplets=group["catalogTriplets"],
                        checks=items))
    return res

def main():
    root,census,dep=map(Path,sys.argv[1:])
    sys.path.insert(0,str(dep))
    from astropy.io import fits
    if sha(census)!=CENSUS_PIN:
        raise ValueError("Census differs")
    groups=selected(json.loads(census.read_bytes()))
    assert len(groups)==21
    plan=dict(schema="BKL046_WFC3_SHORT_FIELD_HEADER_SCREEN_V1",source=CENSUS_PIN,bands=BANDS,
              maxTimeSpanDays=0.05,maxPointingArcsec=30,groups=groups,
              scope="Available ranked trio list of 2009-2025 census. Metadata only. Inspect public FLC headers before selecting exact qualified target exposures.")
    pp=write(root/"protocollo.json",plan)
    (root/"headers").mkdir(exist_ok=True)
    ids=sorted({r["obs_id"] for g in groups for t in g["assessed"] for r in t["rows"]})
    with ThreadPoolExecutor(max_workers=8) as pool:
        files=list(pool.map(lambda o:fetch(root,o),ids))
    headers={item[0]:inspect(item,fits) for item in files}
    hp=write(root/"intestazioni.json",headers)
    res=check(plan,headers)
    result=dict(protocolSha256=pp,headersSha256=hp,groups=res,scientificClosures=0,
                valid=sum(not c["failures"] for r in res for c in r["checks"]))
    write(root/"preflight.json",result)
    print(len(headers),sum(h["status"]==206 for h in headers.values()),result["valid"],flush=True)

if __name__=="__main__":
    main()

