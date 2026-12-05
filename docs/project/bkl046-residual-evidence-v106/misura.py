"""Apply the same Gaia DR3 mask to all training and target tile panels."""
import csv
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys

PLAN = "1da0919ff7a593bfcb43b3c48f7913db8426401c83d7f5479cb767d3e79e5e60"
SOURCE = "5d2ab10382bcb767137824f4cca33c0f5c0e454ccb9ea9d9aae7571827e6df7f"
TARGET = "24d8502865c24f5cf8c23490036ca9837a323fcb7255999b77481e8cdd5d5402"
COHORT = "ad587f8382efb95a2cbb968e977a4025b7faaa9606d660f01f0253b8a2536b5d"
TRAINMETA = "d2d13578812ca6d6d629b2380dfd24a770e934d5169d08cf8fea841fe796f865"
SCORER = "5d33a02922c273c07931acc0d82e950787cf24c9dd7c90a89744c6ce51982045"
SPARSE = "72d265481615f06467ec2366f7fee5ecbf8935e9ff8935ee4dea4de4f99e7cc5"


def pin(raw):
    return sha256(raw).hexdigest()


def read(path, expected):
    raw = path.read_bytes()
    if pin(raw) != expected:
        raise ValueError("Unexpected content: " + path.name)
    return raw


def write(path, data):
    raw = (json.dumps(data, sort_keys=True, indent=2, allow_nan=False)+"\n").encode()
    with path.open("xb") as stream:
        stream.write(raw)
    assert path.read_bytes() == raw
    return pin(raw)


def load(raw, name):
    scope = {"__name__":"pinned_helper"}
    exec(compile(raw,name,"exec"),scope)
    return scope


def key(tile):
    return (tile["ccd"], *tile["center"])


def angular_mask(field, raw, utc, radius):
    import numpy as np
    from astropy.time import Time
    import io

    rows = list(csv.DictReader(io.StringIO(raw.decode())))
    times = Time(utc,format="isot",scale="utc").jyear
    coords = np.array([[float(row[k]) if row[k] else np.nan for k in
                        ("ra","dec","pmra","pmdec","ref_epoch")] for row in rows], dtype=float).T
    ra,dec,pmra,pmdec,ref = coords
    known = np.isfinite(pmra+pmdec+ref)
    ra[known] += (times-ref[known])*pmra[known]/(3.6e6*np.cos(np.deg2rad(dec[known])))
    dec[known] += (times-ref[known])*pmdec[known]/3.6e6
    if not np.all(np.isfinite(ra+dec)):
        raise ValueError("Invalid catalogue coordinates")

    def vectors(lon, lat):
        lon,lat = np.deg2rad(lon),np.deg2rad(lat)
        return np.stack([np.cos(lat)*np.cos(lon),np.cos(lat)*np.sin(lon),np.sin(lat)],axis=-1)

    points=vectors(ra,dec)
    bound=np.cos(np.deg2rad(radius/3600))
    keep=[]
    dropped=[]
    for tile in field["tiles"]:
        if np.any(points @ vectors(*tile["sky"]) >= bound):
            dropped.append(key(tile))
        else:
            keep.append(tile)
    return keep,{"eligible":len(field["tiles"]),"retained":len(keep),"masked":len(dropped),
                "gaiaSources":len(rows),"propagated":int(known.sum()),"referenceUtc":utc,"maskedTileKeys":dropped}


def main(root, base, catalogue_pin, deps):
    sys.path.insert(0,str(deps))
    plan=json.loads(read(root/"protocollo.json",PLAN))
    survey=base/"BKL046-IGAPS-verifica-prospettica-v1"
    fields=json.loads(read(survey/"riscontro-input.json",TARGET))["fieldMeasurements"]
    orig=json.loads(read(base/"BKL046-IGAPS-varianza-trasferimento-campi-v1"/"riscontro.json",SOURCE))
    fields["0834"]=orig["fieldMeasurements"]["0834-2013"]
    epochs={}
    for field in json.loads(read(survey/"coorte-2013.json",COHORT))["fields"]:
        dates={r["utc"] for r in field["files"] if r["run"]==field["runs"][0]}
        epochs[field["family"]], = dates
    meta=json.loads(read(base/"BKL046-IC1805-IGAPS-trasferimento-v1"/"acquisizione.json",TRAINMETA))
    epochs["0834"], = {r["utc"] for r in meta if r["run"]==1027135}
    receipt=json.loads(read(root/"cataloghi.json",catalogue_pin))
    clean, masking={},{}
    for spec in receipt:
        field=spec["field"]
        raw=read(root/(field+".csv"), spec["sha256"])
        read(root/(field+".vot"), spec["votableSha256"])
        read(root/(field+".adql"), spec["querySha256"])
        keep, audit=angular_mask(fields[field],raw,epochs[field],plan["radiusArcsec"])
        clean[field]={**fields[field],"tiles":keep}
        masking[field]=audit
    fit=load(read(base/"BKL046-IC1805-IGAPS-varianza-indipendente-v1"/"misura.py",SCORER),"gaia_fitted")
    train=clean.pop("0834")["tiles"]
    prior={size:fit["models"]([row["apertures"][str(size)] for row in train])
           for size in plan["apertures"]}
    tests=[]
    for field in plan["fields"]:
        for side in plan["apertures"]:
            tests.append({"field":field,"side":side,"rows":[
                {"ccd":tile["ccd"],"center":tile["center"],"sky":tile["sky"],
                 "prediction":{"source-normalized_cross":prior[side]["normalized_cross"]},
                 "truth":tile["apertures"][str(side)]["difference"]}
                for tile in clean[field]["tiles"]]})
    source=root/"misure-mascherate.json"
    source_pin=write(source,{"fieldMeasurements":clean,"validation":tests})
    script=read(base/"BKL046-IGAPS-calibrazione-locale-sparsa-v1"/"misura.py",SPARSE).decode()
    old='report = pinned(source, plan["sourceSha256"])'
    assert script.count(old)==1
    patched=script.replace(old,f'report = pinned(source, "{source_pin}")')
    patched=patched.replace("15c520c895a9938de0f5614c839406d02e3c639b6ab7eb7c0884687a63365c69",PLAN)
    load(patched.encode(),"sparse_gaia")["main"](root,source,root)
    write(root/"maschera.json",{"cataloguesSha256":catalogue_pin,"fields":masking})


if __name__=="__main__":
    main(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3],Path(sys.argv[4]))
