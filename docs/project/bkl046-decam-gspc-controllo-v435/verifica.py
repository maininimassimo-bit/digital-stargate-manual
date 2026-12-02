from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import csv
from hashlib import sha256
import io
import json
from math import isfinite
from pathlib import Path
import sys
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET


HERE = Path(__file__).parent
PLAN = "cf9c107393f6968dfc5d23ae81045ceee1cb1cce20c3439280caaae581101d26"
CCDS = ("N4", "N12", "S4", "S12")
BANDS = ("g", "r")
COLUMNS = ("source_id", "g_sdss_mag", "r_sdss_mag", "g_sdss_flag", "r_sdss_flag")


def checked(path, expected):
    data = path.read_bytes()
    if sha256(data).hexdigest() != expected:
        raise ValueError(f"Pin differs: {path.name}")
    return data


def library(path, pin):
    lib = {"__file__": str(path), "__name__": "pinned_calibration"}
    exec(compile(checked(path, pin), str(path), "exec"), lib)
    return lib


def write_json(path, value):
    with path.open("x", encoding="utf-8", newline="\n") as file:
        json.dump(value, file, indent=2, sort_keys=True, allow_nan=False)
        file.write("\n")


def catalogue_mags(raw, ccd, stars):
    ns = {"v": "http://www.ivoa.net/xml/VOTable/v1.3"}
    root = ET.fromstring(raw)
    status = root.findall(".//v:INFO[@name='QUERY_STATUS']", ns)
    assert len(status) == 1 and status[0].get("value") == "OK"
    table, = root.findall(".//v:TABLE", ns)
    columns = {cell.get("name"): index for index, cell in enumerate(table.findall("v:FIELD", ns))}
    expected = {(sid, star["objectId"]): None for sid, star in stars.items() if star["ccd"] == ccd}
    for row in table.findall("v:DATA/v:TABLEDATA/v:TR", ns):
        keys = [cell.text for cell in row.findall("v:TD", ns)]
        pair = tuple(str(int(keys[columns[key]])) for key in ("gaia_dr3_id1", "object_id"))
        if pair in expected:
            assert expected[pair] is None
            expected[pair] = {band: float(keys[columns[band+"_psf"]]) for band in BANDS}
    assert all(value is not None and all(isfinite(x) and 15.8 < x < 22 for x in value.values())
               for value in expected.values())
    return {sid: value for (sid, _), value in expected.items()}


def queries(plan, ids):
    for start in range(0, len(ids), 1000):
        batch = ids[start:start+1000]
        assert all(str(int(sid)) == sid and int(sid) > 0 for sid in batch)
        query = (f"SELECT {','.join(COLUMNS)} FROM {plan['catalogue']} WHERE source_id IN "
                 f"({','.join(batch)}) ORDER BY source_id")
        yield f"gaia-{start//1000:02d}", batch, query


def parse(raw, batch):
    reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig"), newline=""))
    assert tuple(reader.fieldnames) == COLUMNS, reader.fieldnames
    result = {}
    for row in reader:
        sid = row["source_id"]
        assert sid in batch and sid not in result
        usable = row["g_sdss_flag"] == row["r_sdss_flag"] == "1"
        mags = None
        if usable and all(row[b+"_sdss_mag"] for b in BANDS):
            mags = {band: float(row[band+"_sdss_mag"]) for band in BANDS}
            if not all(isfinite(value) for value in mags.values()):
                mags = None
        result[sid] = mags
    return result


def acquire(plan, tasks):
    def one(task):
        name, batch, query = task
        params = dict(REQUEST="doQuery", LANG="ADQL", FORMAT="csv", MAXREC=len(batch)+1, QUERY=query)
        request = Request(plan["endpoint"], data=urlencode(params).encode())
        with urlopen(request, timeout=55) as response:
            location = urlsplit(response.url)
            assert response.status == 200 and location.scheme == "https" and location.hostname == "gaia.ari.uni-heidelberg.de"
            raw = response.read(500001)
            if len(raw) > 500000:
                raise ValueError(f"{response.headers.get('Content-Type')}: {raw[:160]!r}")
        assert len(raw) <= 500000
        assert len(parse(raw, batch)) <= len(batch)
        with (HERE / (name+".csv")).open("xb") as file:
            file.write(raw)
        return name, {"sha256": sha256(raw).hexdigest(), "bytes": len(raw), "querySha256": sha256(query.encode()).hexdigest()}
    with ThreadPoolExecutor(max_workers=2) as pool:
        return dict(pool.map(one, tasks))


def evaluate(sample, sky, gaia, shift, lib):
    raw = {}
    for sid, value in sample.items():
        if gaia.get(sid) is None:
            continue
        corrected_reference = {b: value[b]+sky[sid][b]-gaia[sid][b] for b in BANDS}
        g, r = (corrected_reference[b] for b in BANDS)
        raw[sid] = {"g": g, "r": r, "pairedColor": g-r}
    row = {"available": len(sample), "matched": len(raw), "shiftG": shift}
    if len(raw) < 3:
        return dict(row, status="INSUFFICIENT_SUPPORT")
    adjusted = {sid: {"g": value["g"]-shift, "r": value["r"], "pairedColor": value["pairedColor"]-shift}
                for sid, value in raw.items()}
    a, b = lib["metrics"](raw), lib["metrics"](adjusted)
    assert a["r"] == b["r"]
    return dict(row, status="DESCRIPTIVE", rawRms=a, adjustedRms=b,
                passes=(b["g"] < a["g"] and b["pairedColor"] < a["pairedColor"]))


def run(mode, destination):
    plan = json.loads(checked(HERE / "protocollo.json", PLAN))
    base = HERE.parent
    inputs = {field: json.loads(checked(base / row["folder"] / "riscontro.json", row["resultSha256"]))
              for field, row in plan["cohorts"].items()}
    ids = sorted(set().union(*(row["stars"] for row in inputs.values())), key=int)
    tasks = list(queries(plan, ids))
    receipt = HERE / "acquisizione.json"
    if mode == "acquire":
        write_json(receipt, acquire(plan, tasks))
    else:
        assert mode == "replay"
    snapshots = json.loads(receipt.read_bytes())
    gaia = {}
    for name, batch, query in tasks:
        pin = snapshots[name]
        raw = checked(HERE / (name+".csv"), pin["sha256"])
        assert len(raw) == pin["bytes"] and sha256(query.encode()).hexdigest() == pin["querySha256"]
        result = parse(raw, batch)
        assert not result.keys() & gaia.keys()
        gaia.update(result)
    lib = library(base / "BKL046-DECam-SkyMapper-CCD-escluso-v410/verifica.py", plan["fitterSha256"])
    prospective = library(base / "BKL046-DECam-SkyMapper-decisione-r-v412/verifica.py", plan["prospectiveReplaySha256"])
    visits = []
    for field, source in inputs.items():
        pointers = plan["cohorts"][field]
        folder = base / pointers["folder"]
        sky = {ccd: catalogue_mags(checked(folder / f"{ccd}.vot", pointers["catalogSha256"][ccd]),
                                   ccd, source["stars"]) for ccd in CCDS}
        data = (lib["read_visits"](field, source) if field in lib["INPUTS"]
                else (prospective["prepare_prospective"](source, lib),))
        for exposure, groups in data:
            folds = []
            for ccd in CCDS:
                fit = lib["evaluate_fold"](groups, ccd)
                assert fit["status"] == "DESCRIPTIVE"
                held = evaluate(groups[ccd], sky[ccd], gaia, fit["trainedOffsets"]["g"], lib)
                folds.append({"detector": ccd, **held})
            visits.append({"field": field, "exposures": exposure, "folds": folds})
    flat = [row for visit in visits for row in visit["folds"]]
    report = {"schema": "BKL046_DECAM_GSPC_COMPARISON_RESULT_V1", "protocolSha256": PLAN,
              "archiveReceiptSha256": sha256(receipt.read_bytes()).hexdigest(), "queries": len(tasks),
              "requestedIds": len(ids), "gspcRows": len(gaia), "qualifiedIds": sum(value is not None for value in gaia.values()),
              "visits": visits, "foldStatus": dict(Counter(row["status"] for row in flat)),
              "passed": sum(row.get("passes", False) for row in flat),
              "nativeStarted": False, "scientificClosures": 0}
    write_json(Path(destination), report)


if __name__ == "__main__":
    run(*sys.argv[1:])

