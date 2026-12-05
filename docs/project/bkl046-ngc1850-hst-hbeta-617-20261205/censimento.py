import collections
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import math
from pathlib import Path
import sys
import urllib.request


URL = "https://mast.stsci.edu/search/hst/api/v0.1/search"
SOURCE = (77.168554053, -68.765457977)
COLUMNS = ["sci_data_set_name","sci_spec_1234","sci_instrume","sci_instrument_config",
           "sci_aec","sci_targname","sci_pep_id","sci_ra","sci_dec","sci_release_date",
           "sci_start_time","sci_actual_duration","sci_aper_1234"]
DATE = "2026-12-05"
FILTERS = ("F487N","F486N","FQ492N","F656N")


def distance(ra,dec):
    a,b,x,y=map(math.radians,(*SOURCE,float(ra),float(dec)))
    h=math.sin((y-b)/2)**2+math.cos(y)*math.cos(b)*math.sin((x-a)/2)**2
    return math.degrees(2*math.asin(math.sqrt(h)))*60


def fetch(filter_name,directory):
    params=dict(conditions=[{"sci_spec_1234":filter_name}],select_cols=COLUMNS,limit=6000)
    if filter_name=="F656N":
        params["conditions"].append({"sci_instrument_config":"WFC3/UVIS"})
    payload=json.dumps(params,separators=(",",":")).encode()
    existing=directory/f"{filter_name}-richiesta.json"
    if existing.exists():
        if existing.read_bytes()!=payload or not (directory/f"{filter_name}-risposta.json").exists():
            raise ValueError(f"{filter_name}: incomplete or inconsistent saved response")
        return
    req=urllib.request.Request(URL,data=payload,headers={"Content-Type":"application/json","Accept":"application/json"})
    with urllib.request.urlopen(req,timeout=45) as response:
        if response.geturl()!=URL:
            raise ValueError(f"{filter_name}: unexpected redirect")
        raw=response.read(12_000_001)
    if len(raw)>12_000_000:
        raise ValueError(f"{filter_name}: response exceeds limit")
    record=json.loads(raw)
    rows=record["results"]
    if len(rows)!=record["totalResults"] or len(rows)>=params["limit"]:
        raise ValueError(f"{filter_name}: incomplete census")
    with (directory/f"{filter_name}-richiesta.json").open("xb") as file:
        file.write(payload)
    with (directory/f"{filter_name}-risposta.json").open("xb") as file:
        file.write(raw)


def summarize(filter_name,directory):
    raw=(directory/f"{filter_name}-risposta.json").read_bytes()
    record=json.loads(raw)
    rows=record["results"]
    if len(rows)!=record["totalResults"] or len({r["sci_data_set_name"] for r in rows})!=len(rows):
        raise ValueError(f"{filter_name}: incomplete census")
    exact=[r for r in rows if (r["sci_spec_1234"] or "").upper()==filter_name]
    public=[r for r in exact if r["sci_aec"]=="S" and
            r["sci_release_date"] and r["sci_release_date"][:10]<=DATE]
    located=[]
    for r in public:
        if r["sci_ra"] is not None and r["sci_dec"] is not None:
            located.append(dict(dataset=r["sci_data_set_name"], instrument=r["sci_instrument_config"],
                                target=r["sci_targname"],program=r["sci_pep_id"],
                                distanceArcmin=distance(r["sci_ra"],r["sci_dec"])))
    located.sort(key=lambda r:(r["distanceArcmin"],r["dataset"]))
    return dict(rows=len(rows),exactFilterRows=len(exact),publicScienceRows=len(public),
                publicScienceWithoutCoordinates=len(public)-len(located),
                publicScienceByInstrument=dict(collections.Counter(r["sci_instrument_config"] for r in public)),
                publicScienceWithinOneDegree=sum(r["distanceArcmin"]<=60 for r in located),
                nearestPublicScience=located[:8],
                responseSha256=hashlib.sha256(raw).hexdigest())


def main():
    directory, output, mode=sys.argv[1:]
    directory=Path(directory)
    if mode=="fetch":
        with ThreadPoolExecutor(max_workers=2) as pool:
            list(pool.map(lambda name:fetch(name,directory),FILTERS))
    elif mode!="offline":
        raise ValueError("Mode must be fetch or offline")
    evidence={name:summarize(name,directory) for name in FILTERS}
    assert evidence["F656N"]["publicScienceWithinOneDegree"]>0
    data=dict(schema="BKL046_NGC1850_HST_HBETA_CENTRE_CENSUS_V1", archive=URL,asOfDayUtc=DATE,
              sourcePositionICRSDeg=SOURCE, gaiaSourceId="4661271076597871488", records=evidence,
              exactDetectorCoverageVerified=False, independentSpectrumQualified=False)
    with Path(output).open("x",encoding="utf-8",newline="\n") as file:
        json.dump(data,file,indent=2,sort_keys=True)
        file.write("\n")


if __name__=="__main__":
    main()
