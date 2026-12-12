"""Look for HST direct narrow-band images and ESO H-alpha cubes near four nebulae."""
from concurrent.futures import ThreadPoolExecutor
import csv
from hashlib import sha256
import json
from pathlib import Path
import sys
import time
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen


PINS={"census":"35667e77aa68fc200b9d67d7e5bf875bf70385c39f1d48d0b9a8d6bfc70a44a2"}
TARGETS={"LMC-SMP-18","LMC-SMP-19","LMC-SMP-27","LMC-SMP-30"}
FILTERS={"F656N","F657N","F658N","F659N","FR656N","FR647M","FR680N"}
MAST="https://mast.stsci.edu/vo-tap/api/v0.1/caom/sync"
ESO="https://archive.eso.org/tap_obs/sync"


def decimal(value,ra):
    a,b,c=map(float,value.lstrip("+-").split(":"))
    return (a+b/60+c/3600)*(15 if ra else (-1 if value.startswith("-") else 1))


def request(url, data=None):
    for attempt in range(3):
        try:
            with urlopen(Request(url,data),timeout=25) as f:
                assert urlsplit(f.geturl()).hostname==urlsplit(url).hostname
                raw=f.read(8*1024**2+1)
                assert 0<len(raw)<=8*1024**2
                return raw
        except OSError:
            if attempt==2:
                raise
            time.sleep(attempt+1)


def census(folder, target, archive, mode):
    name=target["target"]
    ra,dec=(decimal(v,i==0) for i,v in enumerate(target["positionJ2000"]))
    prefix=f"{name}-{archive}"
    if archive=="MAST":
        adql=("SELECT TOP 2500 obs_id, target_name, instrument_name,obs_collection,dataproduct_type,"
              "s_ra,s_dec,s_region,em_min,em_max,obs_publisher_did FROM ivoa.ObsCore "
              "WHERE dataproduct_type='image' AND obs_collection='HST' "
              f"AND s_ra>{ra-.25:.9f} AND s_ra<{ra+.25:.9f} AND s_dec>{dec-.085:.9f} AND s_dec<{dec+.085:.9f}")
        query=MAST+"?"+urlencode(dict(REQUEST="doQuery",LANG="ADQL",FORMAT="csv",MAXREC=2500,QUERY=adql))
        path=folder/(prefix+"-tap.csv")
        if mode=="acquire" and not path.exists():
            raw=request(query)
            assert raw.lstrip().startswith(b"obs_id")
            path.write_bytes(raw)
        raw=path.read_bytes()
        rows=list(csv.DictReader(raw.decode("utf-8-sig").splitlines()))
        assert len(rows)<2500
        distinct={r["obs_id"]:r for r in rows}
        missing=[r["obs_id"] for r in distinct.values() if not (r["em_min"] and r["em_max"])]
        selected=[]
        for r in distinct.values():
            if r["obs_id"] in missing:
                continue
            lo,hi=float(r["em_min"]),float(r["em_max"])
            if lo<6.59e-7 and hi>6.545e-7 and hi-lo<=2.0e-8:
                selected.append(r)
        return dict(target=name,source=archive,query=query,responseSha256=sha256(raw).hexdigest(),
                    catalogRows=len(rows),distinctObservations=len(distinct),spectralLimitsMissing=missing,
                    candidates=selected)
    adql=("SELECT obs_publisher_did, target_name, instrument_name,s_region,s_resolution,t_exptime,t_min,t_max,"
          "em_min,em_max,obs_release_date FROM ivoa.ObsCore WHERE dataproduct_type='cube' "
          "AND em_min<6.56e-7 AND em_max>6.59e-7 AND 1=CONTAINS("
          f"POINT('ICRS',{ra:.9f},{dec:.9f}),s_region) ORDER BY s_resolution,obs_publisher_did")
    query=ESO+"?"+urlencode(dict(REQUEST="doQuery",LANG="ADQL",FORMAT="csv",MAXREC=1000,QUERY=adql))
    path=folder/(prefix+".csv")
    if mode=="acquire" and not path.exists():
        raw=request(query)
        assert raw.lstrip().startswith(b"obs_publisher_did")
        path.write_bytes(raw)
    raw=path.read_bytes()
    rows=list(csv.DictReader(raw.decode("utf-8-sig").splitlines()))
    assert len(rows)<1000 and all(r.get("obs_publisher_did","").startswith("ivo://eso.org/") for r in rows)
    return dict(target=name,source=archive,query=query,responseSha256=sha256(raw).hexdigest(),
                catalogRows=len(rows),candidates=rows)


def main(root,output,mode):
    assert mode in ("acquire","replay")
    raw=(root/"riscontro.json").read_bytes()
    assert sha256(raw).hexdigest()==PINS["census"]
    selected=[r for r in json.loads(raw)["rows"] if r["target"] in TARGETS]
    assert len(selected)==4
    folder=root/"inventario-2d"
    if mode=="acquire":
        folder.mkdir(exist_ok=True)
    jobs=[(v,arc) for v in selected for arc in ("MAST","ESO")]
    with ThreadPoolExecutor(max_workers=4 if mode=="acquire" else 1) as pool:
        rows=list(pool.map(lambda job:census(folder,*job,mode),jobs))
    missing=sorted({key for row in rows if row["source"]=="MAST" for key in row["spectralLimitsMissing"]})
    resolution_query=dict(service="Mast.Caom.Filtered",format="json",pagesize=1000,page=1,
        params=dict(columns="obs_id,obs_collection,filters,instrument_name,proposal_id,s_region",
                    filters=[dict(paramName="obs_collection",values=["HST"]),dict(paramName="obs_id",values=missing)]))
    recovery=folder/"MAST-filters-missing-response.json"
    if mode=="acquire" and not recovery.exists():
        url="https://mast.stsci.edu/api/v0/invoke"
        response=request(url,urlencode({"request":json.dumps(resolution_query)}).encode())
        assert json.loads(response)["status"]=="COMPLETE"
        recovery.write_bytes(response)
    raw=recovery.read_bytes()
    restored=json.loads(raw)
    assert restored["status"]=="COMPLETE" and restored["paging"]["rowsFiltered"]==len(restored["data"])
    assert sorted(row["obs_id"] for row in restored["data"])==missing
    resolution=dict(query=resolution_query,responseSha256=sha256(raw).hexdigest(),
                    mirvisObservationIds=sorted(row["obs_id"] for row in restored["data"] if row["filters"]=="MIRVIS"),
                    compositeDetectionIds=sorted(row["obs_id"] for row in restored["data"] if row["filters"]=="detection"),
                    narrowBandLabels=sorted({row["filters"] for row in restored["data"] if row["filters"] in FILTERS}))
    report=dict(schema="BKL046_DEMCELS_INDEPENDENT_2D_REFERENCE_CENSUS_V2",pins=PINS,
                hstFilters=sorted(FILTERS),hubbleFootprintGeometricallyVerified=False,
                cubeDetectorVerified=False, referenceQualified=False,
                missingSpectralMetadataResolution=resolution, rows=rows)
    with output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(report,f,indent=2,allow_nan=False)
        f.write("\n")
    for row in rows:
        print(row["target"],row["source"],row["catalogRows"],len(row["candidates"]))


if __name__=="__main__":
    main(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3])
