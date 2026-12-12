from concurrent.futures import ThreadPoolExecutor
import csv
from hashlib import sha256
from io import StringIO
import json
from math import asin, cos, degrees, radians, sin, sqrt
from pathlib import Path
import sys
from urllib.parse import urlencode
from urllib.request import urlopen


INPUT_SHA256 = "f9d4bfa59979286a7f77423a9a850ec0886d9148ab4acafd3c678b882d8c3023"
BASE = "https://archive.cefca.es/catalogues/vo/tap/jplus-dr4/sync"
COLS = ("tile_id,number,alpha_j2000,delta_j2000,class_star,mag_aper_cor_3_0,"
        "mag_err_aper_cor_3_0,flags,mask_flags,norm_wmap_val")
RADIUS = 5 / 3600


def table(root, name, statement, mode):
    path = root / name
    if mode == "acquire" and not path.exists():
        url = BASE + "?" + urlencode(dict(REQUEST="doQuery", LANG="ADQL", FORMAT="csv", QUERY=statement))
        with urlopen(url, timeout=18) as response:
            payload = response.read(60_001)
    else:
        payload = path.read_bytes()
    if len(payload) > 60_000:
        raise ValueError(f"Oversize response for {name}")
    lines = payload.decode("utf-8-sig").splitlines()
    if not lines or lines[0].removeprefix("#") != statement:
        raise ValueError(f"Unmatched query echo for {name}")
    body = csv.DictReader(StringIO("\n".join(lines[1:])))
    rows = [{key.lower():val for key,val in row.items()} for row in body]
    if not body.fieldnames:
        raise ValueError(f"Missing header for {name}")
    if mode=="acquire" and not path.exists():
        with path.open("xb") as file:
            file.write(payload)
    return rows, sha256(payload).hexdigest()


def distance(ra, dec, ra2, dec2):
    a,b,c,d=map(radians,(ra,dec,ra2,dec2))
    return degrees(2*asin(sqrt(sin((b-d)/2)**2+cos(b)*cos(d)*sin((a-c)/2)**2)))*3600


def find(root, item, mode):
    ident,ra,dec=item["nativeRow"],item["targetRa"],item["targetDec"]
    q=(f"SELECT TOP 32 {COLS} FROM jplus.MagABDualObj WHERE 1=CONTAINS("
       f"POINT('ICRS',alpha_j2000,delta_j2000),CIRCLE('ICRS',{ra:.10f},{dec:.10f},{RADIUS:.12f}))")
    rows,digest=table(root,f"jplus-{ident:03}.csv",q,mode)
    if len(rows)>=32:raise ValueError("Cone response may be truncated")
    for row in rows:
        row["offsetArcsec"]=round(distance(ra,dec,float(row["alpha_j2000"]),float(row["delta_j2000"])),9)
    rows.sort(key=lambda r:r["offsetArcsec"])
    return dict(nativeRow=ident,sha256=digest,coneCandidates=len(rows),candidateRows=rows)


def main():
    root, upstream=map(Path,sys.argv[1:3])
    mode=sys.argv[3]
    if mode not in {"acquire","replay"}:raise ValueError("Expected acquire or replay")
    raw=(upstream/"riscontro.json").read_bytes()
    if sha256(raw).hexdigest()!=INPUT_SHA256:raise ValueError("Frozen cohort differs")
    inputs=[]
    for row in json.loads(raw)["matches"]:
        ident=row["nativeRow"]
        spectrum=(upstream/f"xp-{ident:03}.tsv").read_bytes()
        if sha256(spectrum).hexdigest()!=row["responseSha256"]:
            raise ValueError(f"Spectrum hash mismatch: {ident}")
        coords={(float(x[1]),float(x[2])) for line in spectrum.decode().splitlines()
                if len(x:=line.split())==6 and x[0]==row["gaiaDr3SourceId"]}
        (ra,dec),=coords
        inputs.append({"nativeRow":ident,"targetRa":ra,"targetDec":dec})
    filters,pin=table(root,"filters.csv","SELECT * FROM jplus.Filter",mode)
    with ThreadPoolExecutor(max_workers=4 if mode=="acquire" else 1) as pool:
        rows=list(pool.map(lambda row:find(root,row,mode),inputs))
    print(json.dumps(dict(schema="BKL046_JPLUS_DR4_NEGATIVE_XP_CANDIDATES_V1", cohortSha256=INPUT_SHA256,
                          filterTableSha256=pin, filterIds=filters, radiusArcsec=5,
                          targetCount=len(rows), targetsWithCandidate=sum(r["coneCandidates"]>0 for r in rows),
                          rows=rows, scientificClosures=0),indent=2,allow_nan=False))


if __name__=="__main__":
    main()
