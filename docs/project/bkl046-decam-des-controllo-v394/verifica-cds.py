from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from statistics import median
import sys
from urllib.parse import urlencode
from urllib.request import Request, urlopen

sys.path.insert(0,"O:/BKL046-ACS-WFC-runtime-7.2.0")
from astropy.coordinates import SkyCoord
from astropy.io.votable import parse
import numpy as np

HERE=Path(__file__).parent
PLAN="4af2a0b851718adc7916e926bcddd3d2f5bf5f7268eac5983fc58c20bd100f1b"
columns=("coadd_object_id","ra","dec","wavg_mag_psf_g","wavg_magerr_psf_g",
         "wavg_mag_psf_r","wavg_magerr_psf_r","extended_class_coadd")


def digest(raw):
    return sha256(raw).hexdigest()


def read(path,pin):
    raw=path.read_bytes()
    if digest(raw)!=pin:
        raise ValueError(f"Pin differs: {path.name}")
    return json.loads(raw)


def write(path,raw):
    with path.open("xb") as file:
        file.write(raw)


def obtain(field,stars):
    cones=[f"1=CONTAINS(POINT('ICRS',RA_ICRS,DE_ICRS),CIRCLE('ICRS',{ra:.8f},{dec:.8f},0.00069444444444))"
           for ra,dec in stars.values()]
    source=("CoadID","RA_ICRS","DE_ICRS","gmagPSF","e_gmagPSF","rmagPSF","e_rmagPSF","ClCoad")
    select=",".join(f"{key} AS {name}" for key,name in zip(source,columns,strict=True))
    query="SELECT "+select+" FROM "+plan["catalog"]+" WHERE "+" OR ".join(cones)
    adql=HERE/(field+".cds.adql")
    response=HERE/(field+".cds.vot")
    error=HERE/(field+".cds.transport.json")
    if mode=="capture":
        write(adql,(query+"\n").encode())
        data=urlencode(dict(REQUEST="doQuery",LANG="ADQL",FORMAT="votable",MAXREC=100,QUERY=query)).encode()
        try:
            with urlopen(Request(plan["endpoint"],data=data,
                         headers={"User-Agent":"DigitalStarGate/BKL046"}),timeout=15) as reply:
                raw=reply.read(500001)
            if len(raw)>500000:
                raise ValueError("RESPONSE_LIMIT")
        except (ValueError,OSError) as exc:
            raw=json.dumps(dict(status="UNAVAILABLE",error=type(exc).__name__)).encode()
            write(error,raw)
        else:
            write(response,raw)
    assert adql.read_bytes()==(query+"\n").encode()
    if error.exists():
        assert not response.exists()
        return dict(status="UNAVAILABLE",transport=json.loads(error.read_bytes()),
                    querySha256=digest(adql.read_bytes()))
    raw=response.read_bytes()
    parsed=parse(BytesIO(raw))
    statuses={info.value for node in parsed.resources for info in node.infos if info.name=="QUERY_STATUS"}
    statuses|={info.value for info in parsed.infos if info.name=="QUERY_STATUS"}
    if statuses!={"OK"}:
        return dict(status="NOT_CONFIRMED",queryStatus=sorted(statuses),
                    querySha256=digest(adql.read_bytes()),responseSha256=digest(raw))
    table=parsed.get_first_table().to_table()
    assert set(table.colnames)==set(columns) and len(table)<100
    positions=SkyCoord(table["ra"],table["dec"],unit="deg")
    used={}
    rejects={}
    seen=set()
    for sid,(ra,dec) in stars.items():
        distances=SkyCoord(ra,dec,unit="deg").separation(positions).arcsec
        nearby=np.flatnonzero(distances<=2.5+1e-8)
        if len(nearby)!=1 or distances[nearby[0]]>1:
            rejects[sid]="no-unique-match-within-limit"
            continue
        index=nearby[0]
        row=table[index]
        values=[row[key] for key in columns[3:]]
        g,eg,r,er,morph=values
        if any(np.ma.is_masked(v) for v in values) or not (
                10<g<25 and 10<r<25 and 0<eg<=.05 and 0<er<=.05 and morph in (0,1)):
            rejects[sid]="quality"
            continue
        oid=str(row["coadd_object_id"])
        assert oid not in seen
        seen.add(oid)
        used[sid]=dict(objectId=oid,g=float(g),r=float(r),distanceArcsec=float(distances[index]))
    return dict(status="OK",returned=len(table),matches=used,rejects=rejects,
                querySha256=digest(adql.read_bytes()),responseSha256=digest(raw))


def field_result(current):
    field=current["field"]
    want=set(current["matches"])
    stars={row["sourceId"]:row["worldDeg"] for group in gaia["fields"] if group["field"]==field
           for row in group["matches"] if row.get("strictSubset") and row["sourceId"] in want}
    stars=dict(sorted(stars.items()))
    assert set(stars)==want
    result=obtain(field,stars)
    result["field"]=field
    result["stars"]=len(stars)
    result["frozenGaiaXpPresent"]=sorted(want&set(xp["fields"][field]["continuousIds"]))
    results={}
    for exp,visit in current["exposures"].items():
        rows=[]
        for sid,match in result.get("matches",{}).items():
            sky=current["matches"][sid]
            values=visit["stars"][sid]
            g=values["g"]+sky["smG"]-match["g"]
            r=values["r"]+sky["smR"]-match["r"]
            rows.append((g,r,g-r))
        results[exp]={key:median(row[i] for row in rows) for i,key in enumerate(("g","r","color"))} if rows else {}
    result["medians"]=results
    return result


mode,out=sys.argv[1:]
assert mode in ("capture","replay")
plan=read(HERE/"protocollo-cds.json",PLAN)
gaia=read(HERE.parent/"BKL046-DECam-Gaia-astrometria-v1/riscontro.json",plan["gaia"])
past=read(HERE.parent/"BKL046-DECam-SkyMapper-doppia-banda-v392/riscontro.json",plan["v392"])
xp=read(HERE.parent/"BKL046-DECam-XP-esterno-v294/riscontro.json",plan["v294"])
with ThreadPoolExecutor(max_workers=2) as pool:
    rows=list(pool.map(field_result,past["fields"]))
left,right=rows
eligible=all(len(field.get("matches",{}))>=3 for field in rows)
contrasts={}
if eligible:
    sample=next(iter(right["medians"].values()))
    contrasts={exp:{k:sample[k]-field[k] for k in sample} for exp,field in left["medians"].items()}
result=dict(schema="BKL046_DECAM_DES_PAIRED_REFERENCE_COVERAGE_RESULT_V1",planSha256=PLAN,
            fields=rows,contrasts=contrasts,desImageIndependenceEstablished=False,
            nativeStarted=False,scientificClosures=0)
write(Path(out),(json.dumps(result,sort_keys=True,indent=2,allow_nan=False)+"\n").encode())
print(json.dumps([{key:len(row.get("matches",{})) if key=="matches" else row.get(key)
                  for key in ("field","status","returned","matches","frozenGaiaXpPresent")} for row in rows]))