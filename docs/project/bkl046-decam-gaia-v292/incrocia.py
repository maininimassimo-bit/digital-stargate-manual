"""Gaia DR3 association pilot for the frozen BKL-046 DECam source sample."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import io
import json
import sys
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

sys.path.insert(0,"O:/BKL046-ACS-WFC-runtime-7.2.0")
import numpy as np
from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.io.votable import parse_single_table
from astropy.time import Time
import astropy.units as u

ROOT=Path(__file__).parent
sample=Path("O:/BKL046-DECam-aperture-pilota-v1/riscontro.json")
data=Path("U:/coordinatore-r4-bkl046/BKL046-DECam-90s-FITS-v1")
def load(path,pin):
    raw=path.read_bytes()
    assert sha256(raw).hexdigest()==pin,path
    return json.loads(raw)
settings=load(ROOT/"protocollo.json","730a7c68891e5718ac8306eb3f5c8cf337816cdc10259ee1c5e5bc43d2300270")
source=load(sample,settings["matchedSampleSha256"])
acq=load(data/"acquisizione-parziale.json",settings["referenceAcquisitionSha256"])

COLUMNS=("source_id","ra","dec","ref_epoch","pmra","pmdec","parallax","parallax_error","astrometric_params_solved",
         "ruwe","phot_g_mean_mag","phot_bp_mean_mag","phot_rp_mean_mag")


def freeze(path,raw):
    with path.open("xb") as f:f.write(raw)


def query(field):
    world=np.array([item["worldDeg"] for item in field["measurements"]])
    lo=world.min(axis=0)-settings["boundingMarginDeg"]
    hi=world.max(axis=0)+settings["boundingMarginDeg"]
    assert 0<lo[0]<hi[0]<360 and -90<lo[1]<hi[1]<90
    return (f"SELECT {','.join(COLUMNS)} FROM {settings['catalog']} WHERE "
            f"ra BETWEEN {lo[0]:.10f} AND {hi[0]:.10f} AND dec BETWEEN {lo[1]:.10f} AND {hi[1]:.10f} ORDER BY source_id")


def table(raw):
    assert b"<!DOCTYPE" not in raw
    root=ET.fromstring(raw)
    status=[el.get("value") for el in root.iter() if el.tag.rsplit("}",1)[-1]=="INFO" and el.get("name")=="QUERY_STATUS"]
    assert status and all(s=="OK" for s in status),status
    t=parse_single_table(io.BytesIO(raw)).to_table(use_names_over_ids=True)
    assert len(t)<settings["maxRows"] and set(t.colnames)==set(COLUMNS)
    ids=[int(x) for x in t["source_id"]]
    assert len(ids)==len(set(ids)) and ids==sorted(ids)
    return t


def fetch():
    transport=load(ROOT/"trasporto-aip.json","222e5422bd8960b0de47441a7c315e6ef039e96ef68c8029278033e22f7e1c55")
    manifest={}
    for field in source["fields"]:
        name=field["field"]
        adql=query(field)
        raw_query=adql.encode()
        query_path=ROOT/(name+".adql")
        if query_path.exists():
            assert query_path.read_bytes()==raw_query
        else:
            freeze(query_path,raw_query)
        form={"REQUEST":"doQuery","LANG":"ADQL","FORMAT":"votable","MAXREC":settings["maxRows"],"QUERY":adql}
        req=urllib.request.Request(transport["tap"]+"?"+urllib.parse.urlencode(form),
                                   headers={"User-Agent":"BKL046-catalog-association/1.0"})
        with urllib.request.urlopen(req,timeout=35) as response:
            assert urllib.parse.urlparse(response.geturl()).hostname=="gaia.aip.de"
            raw=response.read(12*1024*1024+1)
            assert len(raw)<=12*1024*1024
        t=table(raw)
        freeze(ROOT/(name+".xml"),raw)
        manifest[name]={"querySha256":sha256(raw_query).hexdigest(),"catalogSha256":sha256(raw).hexdigest(),
                        "catalogRows":len(t),"queryStatus":"OK","tap":transport["tap"]}
    freeze(ROOT/"cataloghi.json",(json.dumps(manifest,sort_keys=True,indent=2)+"\n").encode())
    print(json.dumps(manifest))


def value(row,key):
    v=row[key]
    return None if np.ma.is_masked(v) or not np.isfinite(v) else float(v)


def epoch_for(field):
    visit=field["visits"][0]["visit"]
    item=acq["visits"][visit]["sci"]
    file=data/item["file"]
    assert file.parent==data and sha256(file.read_bytes()).hexdigest()==item["sha256"]
    with fits.open(file,memmap=True) as hdus:
        mjd=float(hdus[0].header["MJD-OBS"])
    return visit,mjd,float(Time(mjd,format="mjd",scale="utc").jyear)


def evaluate(field,manifest):
    name=field["field"]
    proof=manifest[name]
    assert query(field).encode()==(ROOT/(name+".adql")).read_bytes()
    assert sha256(query(field).encode()).hexdigest()==proof["querySha256"]
    raw=(ROOT/(name+".xml")).read_bytes()
    assert sha256(raw).hexdigest()==proof["catalogSha256"]
    rows=table(raw)
    assert len(rows)==proof["catalogRows"]
    visit,mjd,year=epoch_for(field)
    base=SkyCoord(ra=np.asarray(rows["ra"],dtype=float)*u.deg,dec=np.asarray(rows["dec"],dtype=float)*u.deg)
    def numbers(key):return np.array([np.nan if (v:=value(r,key)) is None else v for r in rows])
    east,north,ref=numbers("pmra"),numbers("pmdec"),numbers("ref_epoch")
    pm=np.isfinite(east)&np.isfinite(north)&np.isfinite(ref)
    dt=np.where(pm,year-ref,0)
    east=np.where(pm,east,0)*dt
    north=np.where(pm,north,0)*dt
    positions=base.directional_offset_by(np.arctan2(east,north)*u.rad,np.hypot(east,north)*u.mas)
    def pick(position):
        d=position.separation(positions).arcsec
        within=np.flatnonzero(d<=settings["matchingRadiusArcsec"])
        neighbour=np.flatnonzero(d<=settings["isolationRadiusArcsec"])
        if not len(within):return "unmatched",None
        if len(within)!=1 or len(neighbour)!=1:return "ambiguous",None
        idx=int(within[0])
        return "unique",(idx,float(d[idx]))
    provisional=[]
    for src in field["measurements"]:
        sky=SkyCoord(*src["worldDeg"],unit="deg")
        status,pair=pick(sky)
        result={"referencePixel":src["referencePixel"],"worldDeg":src["worldDeg"],"status":status}
        if pair:
            idx,separation=pair
            row=rows[idx]
            v={k:value(row,k) for k in ("ruwe","phot_g_mean_mag","phot_bp_mean_mag","phot_rp_mean_mag")}
            solved=int(row["astrometric_params_solved"])
            strict=pm[idx] and solved in (31,95) and v["ruwe"] is not None and v["ruwe"]<=1.4 and all(
                v[k] is not None for k in ("phot_g_mean_mag","phot_bp_mean_mag","phot_rp_mean_mag"))
            result.update(sourceId=str(int(row["source_id"])),separationArcsec=round(separation,7),
                          properMotionApplied=bool(pm[idx]),astrometricParamsSolved=solved,strictSubset=bool(strict),photometry=v)
        provisional.append((result,sky))
    counts=Counter(r["sourceId"] for r,_ in provisional if r["status"]=="unique")
    matches=[r for r,_ in provisional]
    for r in matches:
        if r["status"]=="unique" and counts[r["sourceId"]]!=1:r.update(status="reused_source",strictSubset=False)
    controls=[]
    for angle in settings["controlPositionAnglesDeg"]:
        ctrl=Counter(pick(pos.directional_offset_by(angle*u.deg,settings["controlOffsetArcsec"]*u.arcsec))[0] for _,pos in provisional)
        controls.append({"positionAngleDeg":angle,"statuses":dict(ctrl)})
    unique=[r for r in matches if r["status"]=="unique"]
    return {"field":name,"epoch":{"firstVisit":visit,"mjdObs":mjd,"julianYear":year},"candidates":len(matches),
            "statuses":dict(Counter(r["status"] for r in matches)),"strictSubset":sum(r["strictSubset"] for r in unique),
            "medianUniqueSeparationArcsec":round(float(np.median([r["separationArcsec"] for r in unique])),7) if unique else None,
            "controls":controls,"matches":matches}


def analyze(output):
    manifest=json.loads((ROOT/"cataloghi.json").read_bytes())
    report={"schema":"BKL046_DECAM_GAIA_CROSSMATCH_PILOT_V1","catalog":settings["catalog"],"catalogs":manifest,
            "matchedSampleSha256":settings["matchedSampleSha256"],
            "fields":[evaluate(f,manifest) for f in source["fields"]],
            "usesSpaceMotionApproximation":True,"absoluteCalibration":False,"scientificClosures":0}
    freeze(output,(json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n").encode())
    print(json.dumps({"fields":[{k:v for k,v in f.items() if k!="matches"} for f in report["fields"]]}))

if sys.argv[1]=="fetch":fetch()
elif sys.argv[1]=="analyze":analyze(Path(sys.argv[2]))
else:raise ValueError("mode")
