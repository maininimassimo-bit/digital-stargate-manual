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
import xml.etree.ElementTree as ET
from astropy.io.votable import parse
import numpy as np

HERE=Path(__file__).parent
PLAN="c80b78c97766f6c08e8c9345012b12078e6d95fe4fd72e6dbd4bbf3729a035c2"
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


def cone(label,ra,dec,radius):
    source=("CoadID","RA_ICRS","DE_ICRS","gmagPSF","e_gmagPSF","rmagPSF","e_rmagPSF","ClCoad")
    q=plan["endpoint"]+"?"+urlencode({"-source":plan["catalog"],"-c":f"{ra:.8f} {dec:.8f}",
           "-c.rs":radius,"-out":",".join(source),"-out.max":100})
    query=HERE/(label+".cone.url")
    response=HERE/(label+".cone.vot")
    error=HERE/(label+".cone.transport.json")
    if mode=="capture":
        write(query,(q+"\n").encode())
        try:
            with urlopen(q,timeout=10) as stream:
                raw=stream.read(500001)
            if len(raw)>500000:
                raise ValueError("RESPONSE_LIMIT")
        except (ValueError,OSError) as exc:
            write(error,json.dumps(dict(status="UNAVAILABLE",error=type(exc).__name__)).encode())
        else:
            write(response,raw)
    assert query.read_bytes()==(q+"\n").encode()
    if error.exists():
        return dict(status="UNAVAILABLE",transport=json.loads(error.read_bytes()))
    raw=response.read_bytes()
    xml=ET.fromstring(raw)
    table_node=xml.find(".//{*}TABLE")
    infos=xml.findall(".//{*}INFO")
    if (table_node is None or table_node.get("name")!=plan["catalog"] or
        any(x.get("value")=="ERROR" or x.get("value")=="OVERFLOW" for x in infos)):
        return dict(status="NOT_CONFIRMED",responseSha256=digest(raw))
    table=parse(BytesIO(raw)).get_first_table().to_table(use_names_over_ids=True)
    assert set(table.colnames)==set(source) and len(table)<100
    result=dict(status="OK",returned=len(table),responseSha256=digest(raw),querySha256=digest(query.read_bytes()))
    if radius!=2.5:
        return result
    pos=SkyCoord(table["RA_ICRS"],table["DE_ICRS"],unit="deg")
    distance=SkyCoord(ra,dec,unit="deg").separation(pos).arcsec
    near=np.flatnonzero(distance<=2.5+1e-8)
    if len(near)!=1 or distance[near[0]]>1:
        return {**result,"reason":"no-unique-match-within-limit"}
    row=table[near[0]]
    values=[row[k] for k in source[3:]]
    g,eg,r,er,morph=values
    if any(np.ma.is_masked(v) for v in values) or not (
            10<g<25 and 10<r<25 and 0<eg<=.05 and 0<er<=.05 and morph in (0,1)):
        return {**result,"reason":"quality"}
    return {**result,"match":dict(objectId=str(row["CoadID"]),g=float(g),r=float(r),
                                  distanceArcsec=float(distance[near[0]]))}


def obtain(field,stars):
    records={sid:cone(field+"-"+sid,ra,dec,2.5) for sid,(ra,dec) in stars.items()}
    matches={sid:r["match"] for sid,r in records.items() if "match" in r}
    assert len({match["objectId"] for match in matches.values()})==len(matches)
    return dict(status="OK" if all(r["status"]=="OK" for r in records.values()) else "PARTIAL",
                matches=matches,cones=records)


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
plan=read(HERE/"protocollo-coni.json",PLAN)
gaia=read(HERE.parent/"BKL046-DECam-Gaia-astrometria-v1/riscontro.json",plan["gaia"])
past=read(HERE.parent/"BKL046-DECam-SkyMapper-doppia-banda-v392/riscontro.json",plan["v392"])
xp=read(HERE.parent/"BKL046-DECam-XP-esterno-v294/riscontro.json",plan["v294"])
control=cone("control",54.62,-35.45,60)
with ThreadPoolExecutor(max_workers=2) as pool:
    rows=list(pool.map(field_result,past["fields"]))
left,right=rows
eligible=all(len(field.get("matches",{}))>=3 for field in rows)
contrasts={}
if eligible:
    sample=next(iter(right["medians"].values()))
    contrasts={exp:{k:sample[k]-field[k] for k in sample} for exp,field in left["medians"].items()}
result=dict(schema="BKL046_DECAM_DES_PAIRED_REFERENCE_COVERAGE_RESULT_V1",planSha256=PLAN,
            fields=rows,contrasts=contrasts,positiveControl=control,desImageIndependenceEstablished=False,
            nativeStarted=False,scientificClosures=0)
write(Path(out),(json.dumps(result,sort_keys=True,indent=2,allow_nan=False)+"\n").encode())
print(json.dumps([{key:len(row.get("matches",{})) if key=="matches" else row.get(key)
                  for key in ("field","status","returned","matches","frozenGaiaXpPresent")} for row in rows]))