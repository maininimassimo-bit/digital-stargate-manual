from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import math
import re
import runpy
import sys
import urllib.parse
import urllib.request
import warnings


HERE=Path(__file__).resolve().parent
BASE=HERE.parent
ASTRO=Path("O:/BKL046-ACS-WFC-runtime-7.2.0")
DATA=BASE/"BKL046-F656N-censimento-pose-dirette-20261204"/"risposta.json"
MAST_PRODUCTS="https://mast.stsci.edu/search/hst/api/v0.1/post_list_products"
MAST_TAP="https://mast.stsci.edu/api/v0/invoke"
CUT="2026-12-04"
TARGETS=("NGC3372-TR14","NGC3372-TR14-COPY","NGC3372-TR14-ALT","NGC3372-HH666")
PINS={
    "catalogue":"f1052170fe1b68905dd13cb68b6270c1ab36672203784d5a4c492ef933bbc81a",
    "geometry":"e71625077d68c11e5b01d69dbfa1ec88a83384da00a2352fa5358b9be80d5598",
    "selector":"2af43348cecc078b1badbf2161b20a1f8826ae0a8699802b48672c22fd286206",
    "split":"5add902b24675ee4077a90ba379e4436c70b2df4be1fc136f5f0a01f490e9659",
    "calibrationGaia":"84ffb8a8f4b6ecc67a5c11d1408805eb71e2d5818d0f10f0bd434a4f822acb2d"
}


def need(ok,message):
    if not ok:
        raise ValueError(message)


def digest(raw):
    return sha256(raw).hexdigest()


def read(path,pin):
    raw=path.read_bytes()
    need(digest(raw)==pin,f"CARINA_PIN:{path.name}")
    return raw


def encode(data):
    return (json.dumps(data,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()


def request(leaf,url,body,content_type,max_bytes,allow_fetch):
    path=HERE/leaf
    if path.exists():
        return path.read_bytes()
    need(allow_fetch,"CARINA_INPUT_MISSING")
    req=urllib.request.Request(url,data=body,headers={"Content-Type":content_type,"Accept":"application/json"})
    with urllib.request.urlopen(req,timeout=40) as response:
        need(response.geturl()==url,"CARINA_UNEXPECTED_REDIRECT")
        raw=response.read(max_bytes+1)
    need(0<len(raw)<=max_bytes,"CARINA_RESPONSE_LIMIT")
    json.loads(raw)
    with path.open("xb") as file:
        file.write(raw)
    return raw


def separation(a,b):
    ra1,dec1=map(math.radians,(a["sci_ra"],a["sci_dec"]))
    ra2,dec2=map(math.radians,(b["sci_ra"],b["sci_dec"]))
    h=math.sin((dec1-dec2)/2)**2+math.cos(dec1)*math.cos(dec2)*math.sin((ra1-ra2)/2)**2
    return math.degrees(2*math.asin(math.sqrt(max(0,min(h,1)))))*3600


def cohorts():
    source=json.loads(read(DATA,PINS["catalogue"]))
    rows=source["results"]
    need(len(rows)==source["totalResults"]==1119,"CARINA_CATALOGUE_SCOPE")
    cal=Counter(row["sci_targname"].strip() for row in rows if row["sci_aec"]=="C")
    need(set(cal)=={"DARK","TUNGSTEN","BIAS","EARTH-CALIB"} and sum(cal.values())==221,
         "CARINA_CALIBRATION_AUDIT")
    science=[r for r in rows if r["sci_aec"]=="S" and r["sci_targname"].strip() in TARGETS
             and r["sci_release_date"][:10]<=CUT]
    pairs=[]
    for a,b in product([r for r in science if r["sci_pep_id"]==13390],
                        [r for r in science if r["sci_pep_id"]==17419]):
        distance=separation(a,b)
        if distance<=240:
            pairs.append((a,b,distance))
    need({(a["sci_data_set_name"],b["sci_data_set_name"]) for a,b,_ in pairs}==
         {("ICDH01030","IFAG01030"),("ICDH01030","IFAG02030")},"CARINA_SCREEN_SCOPE")
    return pairs,dict(cal),len(science)


def main():
    report=Path(sys.argv[1])
    allow_fetch=len(sys.argv)==3 and sys.argv[2]=="fetch"
    sys.path[1:1]=[str(BASE/"BKL046-F656N-NGC6440-pairability-20261204"/"runtime-scipy"),str(ASTRO)]
    sys.argv[1:]=[str(BASE),str(ASTRO)]
    scripts={}
    for key,relative in (
        ("geometry","BKL046-F656N-geometria-trasferimento-v711/geometria.py"),
        ("selector","BKL046-F656N-NGC6440-intervalli-profilo-v710/verifica.py"),
        ("split","BKL046-F656N-30Dor-profilo-stellare-v707/profili.py"),
    ):
        path=BASE/relative
        read(path,PINS[key])
        scripts[key]=runpy.run_path(str(path))
    geometry=scripts["geometry"]
    pairs,calibration,science=cohorts()
    datas={r["sci_data_set_name"]:r for a,b,_ in pairs for r in (a,b)}
    response=request("products.json",MAST_PRODUCTS,encode(dict(dataset_ids=sorted(datas))),
                     "application/json",8_000_000,allow_fetch)
    assets={}
    blocked=Counter()
    for row in json.loads(response)["products"]:
        dataset=row["dataset"]
        if dataset not in datas or row["file_suffix"]!="FLC" or row["filters"]!="F656N" or row["category"]!="CALIBRATED" or not row["filename"].endswith("_flc.fits"):
            continue
        if row["access"]!="PUBLIC":
            blocked[dataset]+=1
            continue
        leaf=row["filename"]
        need(re.fullmatch(r"(icdh|ifag)[a-z0-9]{5}_flc\.fits",leaf) is not None,"CARINA_PRODUCT_LEAF")
        key=leaf.removesuffix("_flc.fits")
        item=dict(dataset=dataset,size=int(row["size"]),program=datas[dataset]["sci_pep_id"])
        need(assets.setdefault(key,item)==item,"CARINA_PRODUCT_DUPLICATE")
    if not allow_fetch:
        need(all((HERE/f"{key}-flc.header").is_file() for key in assets),"CARINA_HEADER_NOT_CACHED")

    def get(row):
        key,item=row
        with warnings.catch_warnings():
            warnings.filterwarnings("ignore",category=geometry["FITSFixedWarning"])
            return key,geometry["header"](HERE,key,item["program"])

    with ThreadPoolExecutor(max_workers=4) as pool:
        frames=dict(pool.map(get,sorted(assets.items())))

    center=pairs[0][0]
    params=dict(ra=center["sci_ra"],dec=center["sci_dec"],radius=.085)
    query=dict(service="Mast.Catalogs.GaiaDR3.Cone",params=params,format="json",pagesize=30000,page=1)
    cone=request("gaia-mast-response.json",MAST_TAP,urllib.parse.urlencode(dict(request=json.dumps(query,sort_keys=True))).encode(),
                 "application/x-www-form-urlencoded",120*1024**2,allow_fetch)
    catalogue=HERE/"gaia-mast-response.json"
    payload=json.loads(cone)
    need(payload["status"]=="COMPLETE" and len(payload["data"])<30000,"CARINA_GAIA_COVERAGE")
    trained=json.loads(read(BASE/"BKL046-F656N-verifica-visite-30Dor-v702"/"gaia-mast-response.json",PINS["calibrationGaia"]))
    calibration_ids={str(row["source_id"]) for row in trained["data"]}
    ids,stars,total=scripts["selector"]["catalogue"](catalogue,digest(cone))
    need(not set(ids)&calibration_ids,"CARINA_NOT_INDEPENDENT_30DOR")
    projected={key:geometry["project"](stars,frame) for key,frame in frames.items()}
    ranked=[]
    for a,b,distance in pairs:
        left,right=a["sci_data_set_name"],b["sci_data_set_name"]
        comparisons=[]
        for x,y in product(sorted(k for k in assets if assets[k]["dataset"]==left),
                           sorted(k for k in assets if assets[k]["dataset"]==right)):
            f,g=frames[x][2],frames[y][2]
            if min(f["exptime"],g["exptime"])<300 or f["date"]==g["date"]:
                continue
            ypx,yin=projected[y]
            shared=projected[x][1]&yin
            groups=Counter(scripts["split"]["split"](p) for p in ypx[shared])
            counts=[groups[j] for j in range(3)]
            comparisons.append(dict(exposures=[x,y],counts=counts,minimum=min(counts),common=int(shared.sum()),
                                    forwardGrid=geometry["grid_overlap"](frames[x],frames[y]),
                                    reverseGrid=geometry["grid_overlap"](frames[y],frames[x])))
        comparisons.sort(key=lambda c:(-c["minimum"],-c["common"],c["exposures"]))
        ranked.append(dict(datasets=[left,right],centreSeparationArcsec=round(distance,3),comparisons=comparisons))
    result=dict(schema="BKL046_CARINA_F656N_TR14_PUBLIC_CROSS_PROGRAMMES_V1",pins=PINS,
                calibrationDatasetTargets=calibration,scienceCandidatesConsidered=science,screenRadiusArcsec=240,
                productsSha256=digest(response),gaiaSha256=digest(cone),gaiaSources=total,gaiaEligible=len(ids),
                gaiaCandidatesSharedWith30Dor=0,proprietaryFlcSkipped=dict(blocked),pairs=ranked,
                verifiedExposures={k:{**assets[k],**v[2]} for k,v in sorted(frames.items())},
                minimumSufficientPerGroup=20,chip="UVIS2",scientificPixelsRead=False,nativeExecutions=0,scientificClosures=0)
    with report.open("xb") as file:
        file.write(encode(result))
    print(json.dumps({row["datasets"][1]:[len(row["comparisons"]),row["comparisons"][:1]] for row in ranked}))


if __name__=="__main__":
    main()