"""Frozen Gaia-cone query and independent-image DELVE DR2 comparison."""
from hashlib import sha256
import json
from pathlib import Path
import math
import sys
import csv
from hashlib import file_digest

ROOT = Path(__file__).parent
sys.path.insert(0, "O:/BKL046-ACS-WFC-runtime-7.2.0")
import numpy as np
from astropy.coordinates import SkyCoord
from astropy import units as u
sys.path.insert(0, str(ROOT / "runtime"))
from astropy_healpix import HEALPix
import pyarrow.parquet as pq
import pyarrow.compute as pc

COLS = ["quick_object_id","ra","dec"] + [
    p+"_"+b for p in ("mag_psf","magerr_psf","expnum","flags","extended_class") for b in "gr"
]


def load(path, expected=None):
    raw = Path(path).read_bytes()
    if expected and sha256(raw).hexdigest() != expected:
        raise ValueError(f"Pin differs: {path}")
    return json.loads(raw)


def acquire(field, positions, transport):
    partition_map = ROOT / "partition_info.csv"
    map_raw = partition_map.read_bytes()
    if sha256(map_raw).hexdigest() != transport["partitionMapSha256"]:
        raise ValueError("Partition map digest differs")
    index = {}
    for row in csv.DictReader(map_raw.decode().splitlines()):
        index.setdefault(int(row["Norder"]),set()).add(int(row["Npix"]))
    sky = SkyCoord(*np.asarray(positions).T, unit="deg")
    covered = set()
    for order, cells in index.items():
        grid = HEALPix(nside=2**order, order="nested")
        for a,b in positions:
            pixels = grid.cone_search_lonlat(a*u.deg,b*u.deg,2.5*u.arcsec)
            covered.update((order,int(i)) for i in pixels if i in cells)
    ticket = transport["fields"][field]
    if covered != {(ticket["order"],ticket["pixel"])}:
        raise ValueError(f"Unexpected partitions: {covered}")
    path = ROOT / ticket["file"]
    with path.open("rb") as f:
        if file_digest(f,"sha256").hexdigest() != ticket["sha256"]:
            raise ValueError("Partition digest differs")
    file = pq.ParquetFile(path)
    colmap = {k.lower():k for k in file.schema_arrow.names}
    physical = [colmap[k] for k in COLS]
    rows = []
    for batch in file.iter_batches(batch_size=65536, columns=physical, use_threads=True):
        ra = batch.column(batch.schema.get_field_index(colmap["ra"]))
        dec = batch.column(batch.schema.get_field_index(colmap["dec"]))
        # Wide rectangular prefilter, then exact angular comparison.
        mask = None
        for a,b in positions:
            rectangle = pc.and_(pc.less_equal(pc.abs(pc.subtract(ra,a)),.002),
                                pc.less_equal(pc.abs(pc.subtract(dec,b)),.001))
            mask = rectangle if mask is None else pc.or_(mask,rectangle)
        for record in batch.filter(mask).to_pylist():
            candidate = SkyCoord(record[colmap["ra"]],record[colmap["dec"]],unit="deg")
            if float(candidate.separation(sky).arcsec.min()) <= 2.5:
                values = {k:record[n] for k,n in zip(COLS,physical,strict=True)}
                rows.append({k:None if isinstance(v,float) and not math.isfinite(v) else v
                             for k,v in values.items()})
    rows.sort(key=lambda r:r["quick_object_id"])
    if len({r["quick_object_id"] for r in rows}) != len(rows):
        raise ValueError("Duplicate catalogue IDs")
    print(field, len(rows), flush=True)
    return rows, {"partitionSha256":ticket["sha256"],"partitionUrl":ticket["url"],
                  "partitionFile":ticket["file"],"partitionMapSha256":transport["partitionMapSha256"]}


def good(row, band):
    def val(name):
        return row[f"{name}_{band}"]
    mag, err, exp, flags, kind = (val(k) for k in ("mag_psf","magerr_psf","expnum","flags","extended_class"))
    return (mag is not None and 10 < mag < 25 and err is not None and 0 < err <= .05
            and exp is not None and exp > 0 and flags == 0 and kind in (0,1))


def crossmatch(cohort, rows):
    sky = SkyCoord([r["ra"] for r in rows], [r["dec"] for r in rows], unit="deg")
    matched = {}
    reserved = set()
    for sid, (ra, dec) in cohort.items():
        d = SkyCoord(ra,dec,unit="deg").separation(sky).arcsec
        near = [(float(dist),row) for row,dist in zip(rows,d,strict=True) if dist <= 2.5]
        if len(near) != 1:
            matched[sid] = dict(status="empty" if not near else "ambiguous", nearby=len(near))
            continue
        dist, row = near[0]
        if dist > 1:
            matched[sid] = dict(status="separation", arcsec=dist)
        elif not all(good(row,b) for b in "gr"):
            matched[sid] = dict(status="quality", arcsec=dist, row=row)
        else:
            ident = row["quick_object_id"]
            if ident in reserved:
                raise ValueError("One DELVE source matched more than once")
            reserved.add(ident)
            matched[sid] = dict(status="accepted", arcsec=dist, row=row)
    return matched


def metrics(values):
    if not values:
        return None
    return dict(n=len(values), median=float(np.median(values)),
                rmse=float(np.sqrt(np.mean(np.square(values)))),
                maxAbs=float(np.max(np.abs(values))))


def main():
    pin, transport_pin, outfile = sys.argv[1:]
    transport = load(ROOT/"trasporto-hats.json",transport_pin)
    plan = load(ROOT/"protocollo.json", pin)
    gaia = load("O:/BKL046-DECam-Gaia-astrometria-v1/riscontro.json",plan["gaia"])
    v325 = load("O:/BKL046-DECam-cromatico-g-r-v325/riscontro.json",plan["v325"])
    xp = load("O:/BKL046-DECam-XP-g-r-v327/riscontro.json",plan["v327"])
    headers = {p["ccd"]:p["header"] for p in xp["pairs"]}
    fields, stats = {}, []
    for field in sorted({p["field"] for p in v325["pairs"]}):
        pairs = [p for p in v325["pairs"] if p["field"]==field]
        ids = {s["sourceId"] for pair in pairs for s in pair["stars"]}
        cohort = {s["sourceId"]:s["worldDeg"] for f in gaia["fields"] if f["field"]==field
                  for s in f["matches"] if s.get("strictSubset") and s["sourceId"] in ids}
        if set(cohort) != ids:
            raise ValueError("Frozen cohort differs")
        rows,pins = acquire(field,list(cohort.values()),transport)
        matches = crossmatch(cohort,rows)
        exclude = {b:{headers[p["ccd"]][b]["EXPNUM"] for p in pairs} for b in "gr"}
        fields[field] = dict(matches=matches,returnedRows=len(rows),artifactHashes=pins,
                             excludedExpnum={b: sorted(s) for b,s in exclude.items()})
        for pair in pairs:
            results = {}
            for s in pair["stars"]:
                sid = s["sourceId"]
                if matches[sid]["status"] != "accepted":
                    continue
                q = matches[sid]["row"]
                overlap = [b for b in "gr" if q[f"expnum_{b}"] in exclude[b]]
                residual = {b:s["estimators"][b]["fixed-0"]["instrumentalMag5"] + headers[pair["ccd"]][b]["MAGZERO"]
                              - q[f"mag_psf_{b}"] for b in "gr"}
                syn = xp["synthetic"].get(sid)
                xp_vs_delve = {b:syn["reference"]["ab"][b]-q[f"mag_psf_{b}"] for b in "gr"} if syn else None
                if xp_vs_delve is not None:
                    xp_vs_delve["color"] = xp_vs_delve["g"]-xp_vs_delve["r"]
                residual["color"] = residual["g"]-residual["r"]
                results[sid] = dict(overlapBands=overlap, residual=residual, xpVersusDelve=xp_vs_delve)
            independent = [s for s in results.values() if not s["overlapBands"]]
            stats.append(dict(field=field,ccd=pair["ccd"],starResults=results,
                independentCount=len(independent), matchedCount=len(results),
                residual={k:metrics([s["residual"][k] for s in independent]) for k in ("g","r","color")},
                xpVersusDelve={k:metrics([s["xpVersusDelve"][k] for s in independent if s["xpVersusDelve"]])
                              for k in ("g","r","color")}))
    out = dict(schema="BKL046_DELVE_DR2_GR_CROSSCHECK_RESULT_V1",planSha256=pin,transportSha256=transport_pin,fields=fields,pairs=stats,
               scientificClosures=0,pixInsightStarted=False)
    raw = (json.dumps(out,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
    with Path(outfile).open("xb") as f:
        f.write(raw)
    print(sha256(raw).hexdigest())


if __name__ == "__main__":
    main()

