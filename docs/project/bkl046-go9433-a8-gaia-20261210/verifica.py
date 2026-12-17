"""Screen the three A8 high-flux sources against Gaia DR3."""

import csv
from hashlib import sha256
from io import StringIO
import json
import math
from pathlib import Path
import runpy
import sys
from urllib.parse import urlencode
from urllib.request import Request,urlopen


ROOT=Path(__file__).resolve().parent
PLAN="781eb95549f8615d229488a4b172a4416d89617105d79adf379b7a1b82ba97b4"
ASTRO="763d3f0ed03332598d864f63ad3caf28a154f77652a0c16ce39b995368d516ad"
REGISTER="85267f3b793ac67c35330e8ff115cd30f94c4e4edd83692c985179ccd5560306"
PHOTO="d968a1118948cf8e0f28965f0c579ed6ccecd3c687a81cf05616887f39e2e375"
ENDPOINT="https://gea.esac.esa.int/tap-server/tap/sync"
FIELDS=("source_id","ra","dec","ref_epoch","pmra","pmdec","parallax","ra_error","dec_error",
        "pmra_error","pmdec_error","phot_g_mean_mag","bp_rp","ruwe","astrometric_params_solved","duplicated_source")


def checked(path,pin):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError(f"{path.name} differs")
    return raw


def save(path,data):
    with path.open("x",encoding="utf-8",newline="\n") as file:
        json.dump(data,file,indent=2,sort_keys=True,allow_nan=False)
        file.write("\n")


def positions(data,runtime,output):
    sys.path.insert(0,str(runtime))
    import numpy as np
    from astropy.io import fits
    from astropy.time import Time
    from astropy.wcs import WCS

    astro_path=ROOT.parent/"BKL046-GO9433-A8-Registrazione-20261210"
    photo_path=ROOT.parent/"BKL046-GO9433-A8-Fotometria-20261210"
    checked(astro_path/"registra.py",ASTRO)
    astro=runpy.run_path(str(astro_path/"registra.py"))
    load=astro["image"]
    load.__globals__.update(np=np,fits=fits,WCS=WCS)
    a8=load(data,astro["A8"],1.0,"j6mfa8v8q")
    h=fits.getheader(data)
    epoch=float(Time((h["EXPSTART"]+h["EXPEND"])/2,format="mjd",scale="utc").jyear)
    registered={row["ordinal"]:row for row in json.loads(checked(astro_path/"riscontro-0.json",REGISTER))["rows"]}
    measured=json.loads(checked(photo_path/"riscontro-0.json",PHOTO))["rows"]
    rows={}
    for row in measured:
        ext,peak=registered[row["ordinal"]]["a8Extension"],row["peakXY"]
        key=(ext,*peak)
        if key not in rows:
            frame=a8[ext]
            measured_center=astro["centroid"](frame,peak)
            if measured_center is None or np.linalg.norm(measured_center-peak)>1:
                raise ValueError("A8 center not reproduced")
            ra,dec=frame[3].all_pix2world(measured_center[None,:],0)[0]
            rows[key]={"ordinals":[],"centroidXY":measured_center.tolist(),"ra":float(ra),"dec":float(dec)}
        rows[key]["ordinals"].append(row["ordinal"])
    if len(rows)!=3:
        raise ValueError("Unexpected distinct A8 source count")
    save(output,{"jyear":epoch,"a8Sha256":astro["A8"],"rows":list(rows.values())})


def records(row,adql):
    if tuple(row)!=FIELDS:
        raise ValueError(f"Unexpected TAP schema for {adql}")
    result={"source_id":row["source_id"],"duplicated_source":row["duplicated_source"]}
    for field in FIELDS[1:-1]:
        value=row[field].strip()
        result[field]=float(value) if value else None
    return result


def query(coord,raw_path,runtime,output):
    sys.path.insert(0,str(runtime))
    from astropy.coordinates import SkyCoord
    import astropy.units as u

    inputs=json.loads(coord.read_bytes())
    radius=2/3600
    cones=[f"CONTAINS(POINT('ICRS',ra,dec),CIRCLE('ICRS',{row['ra']:.12f},{row['dec']:.12f},{radius:.12f}))=1"
           for row in inputs["rows"]]
    adql="SELECT "+", ".join(FIELDS)+" FROM gaiadr3.gaia_source WHERE "+" OR ".join(cones)+" ORDER BY source_id"
    payload=urlencode({"REQUEST":"doQuery","LANG":"ADQL","FORMAT":"csv","MAXREC":"300","QUERY":adql}).encode()
    with urlopen(Request(ENDPOINT,payload,headers={"User-Agent":"DigitalStarGate GO9433 archive research"}),timeout=30) as reply:
        raw=reply.read(1024*1024+1)
    if len(raw)>1024*1024:
        raise ValueError("Gaia response exceeds bound")
    reader=csv.DictReader(StringIO(raw.decode("utf-8-sig"),newline=""))
    values=[records(row,adql) for row in reader]
    if tuple(reader.fieldnames or ())!=FIELDS or len(values)>=300 or len({row["source_id"] for row in values})!=len(values):
        raise ValueError("Gaia response incomplete or invalid")
    with raw_path.open("xb") as file:
        file.write(raw)
    results=[]
    for row in inputs["rows"]:
        loc=SkyCoord(row["ra"]*u.deg,row["dec"]*u.deg)
        matches=[]
        for value in values:
            orig=SkyCoord(value["ra"]*u.deg,value["dec"]*u.deg)
            d0=float(loc.separation(orig).arcsec)
            if d0>2.00001:
                continue
            d=None
            if value["pmra"] is not None and value["pmdec"] is not None:
                dt=inputs["jyear"]-value["ref_epoch"]
                mapped=orig.spherical_offsets_by(value["pmra"]*dt*u.mas,value["pmdec"]*dt*u.mas)
                d=float(loc.separation(mapped).arcsec)
            matches.append({**value,"catalogueSeparationArcsec":d0,"hstEpochSeparationArcsec":d})
        close=[item for item in matches if item["hstEpochSeparationArcsec"] is not None and
               item["hstEpochSeparationArcsec"]<=.3]
        unpropagated=[item for item in matches if item["hstEpochSeparationArcsec"] is None and
                      item["catalogueSeparationArcsec"]<=.3]
        results.append({**row,"candidates":matches,"uniqueGeometricCandidate":
                        close[0]["source_id"] if len(close)==1 and not unpropagated else None})
    report={"schema":"BKL046_GO9433_A8_GAIA_DR3_GEOMETRIC_MATCH_V1","protocolSha256":PLAN,"endpoint":ENDPOINT,
            "adql":adql,"gaiaCsvSha256":sha256(raw).hexdigest(),"hstEpochJyear":inputs["jyear"],"rows":results,
            "photometricMatchValidated":False,"scientificClosures":0}
    save(output,report)
    for row in results:
        print(row["ordinals"],row["uniqueGeometricCandidate"],
              [(item["source_id"],item["hstEpochSeparationArcsec"]) for item in row["candidates"]])


if __name__=="__main__":
    checked(ROOT/"PROTOCOLLO.md",PLAN)
    command,*args=sys.argv[1:]
    {"positions":positions,"query":query}[command](*map(Path,args))
