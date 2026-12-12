from collections import Counter
import csv
from hashlib import sha256
from io import StringIO
import json
from math import isfinite
from pathlib import Path
import sys
from urllib.parse import urlencode
from urllib.request import Request, urlopen


HERE = Path(__file__).parent
BANDS = ("g", "r")
METRICS = (*BANDS, "pairedColor")


def checked(path, expected):
    value = path.read_bytes()
    if sha256(value).hexdigest() != expected:
        raise ValueError(f"Pin differs: {path.name}")
    return value


def library(path, pin):
    context = {"__file__": str(path), "__name__": "pinned_dependency"}
    exec(compile(checked(path, pin), str(path), "exec"), context)
    return context


def write_json(path, record):
    with path.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(record, out, sort_keys=True, indent=2, allow_nan=False)
        out.write("\n")


def catalog(plan, ids, mode):
    source_ids = sorted(ids, key=int)
    assert len(source_ids) == plan["nExpected"] and all(str(int(s)) == s and int(s) > 0 for s in source_ids)
    columns = ("source_id", "coadd_object_id", "distance", "g", "eg", "r", "er", "class", "fg", "fr")
    sql = ("SELECT x.id2 AS source_id, m.coadd_object_id, x.distance, m.wavg_mag_psf_g AS g, "
           "m.wavg_magerr_psf_g AS eg, m.wavg_mag_psf_r AS r, m.wavg_magerr_psf_r AS er, "
           "m.extended_class_coadd AS class, m.flags_g AS fg, m.flags_r AS fr "
           "FROM des_dr2.x1p5__main__gaia_dr3__gaia_source x JOIN des_dr2.main m "
           "ON x.id1=m.coadd_object_id WHERE x.id2 IN (" + ",".join(source_ids) +
           ") ORDER BY x.id2, m.coadd_object_id")
    query_hash = sha256(sql.encode()).hexdigest()
    receipt_path = HERE / "acquisizione.json"
    catalogue_path = HERE / "catalogo.csv"
    if mode == "capture":
        query = urlencode({"ofmt": "csv", "async": "False", "sql": sql})
        request = Request(plan["endpoint"]+"?"+query, headers={"X-DL-AuthToken": "anonymous.0.0.anon_access"})
        with urlopen(request, timeout=30) as reply:
            assert reply.status == 200 and reply.headers.get_content_type() in ("text/csv", "text/plain", "application/octet-stream", "text/html")
            value = reply.read(1_000_001)
        assert len(value) <= 1_000_000
        table = csv.DictReader(StringIO(value.decode("utf-8-sig"), newline=""))
        assert tuple(table.fieldnames) == columns
        with catalogue_path.open("xb") as file:
            file.write(value)
        write_json(receipt_path, {"querySha256": query_hash, "replySha256": sha256(value).hexdigest(),
                                  "requested": len(ids), "bytes": len(value)})
    assert mode in ("capture", "replay")
    receipt = json.loads(receipt_path.read_bytes())
    value = checked(catalogue_path, receipt["replySha256"])
    assert receipt["querySha256"] == query_hash and len(value) == receipt["bytes"]
    table = csv.DictReader(StringIO(value.decode("utf-8-sig"), newline=""))
    assert tuple(table.fieldnames) == columns
    candidates = list(table)
    assert all(row["source_id"] in ids for row in candidates)
    by_gaia = Counter(row["source_id"] for row in candidates)
    by_des = Counter(row["coadd_object_id"] for row in candidates)
    cuts = plan["cuts"]
    matched = {}
    rejected = Counter()
    for row in candidates:
        sid = row["source_id"]
        if by_gaia[sid] != 1 or by_des[row["coadd_object_id"]] != 1:
            rejected["non_unique"] += 1
            continue
        phot = {band: float(row[band]) for band in BANDS}
        errs = {band: float(row["e"+band]) for band in BANDS}
        if not 0 <= float(row["distance"]) <= cuts["separationArcsec"]:
            rejected["separation"] += 1
        elif int(row["class"]) not in cuts["pointClasses"] or any(
                not 0 <= int(row["f"+band]) <= cuts["maxFlags"] for band in BANDS):
            rejected["morphology_or_flags"] += 1
        elif any(not (isfinite(phot[b]) and cuts["mag"][0] < phot[b] < cuts["mag"][1]
                      and 0 < errs[b] <= cuts["maxMagError"]) for b in BANDS):
            rejected["photometry"] += 1
        else:
            matched[sid] = phot
    return matched, dict(receipt, catalogueRows=len(candidates), rejectedRows=dict(rejected))


def main(mode, output):
    raw = (HERE / "protocollo.json").read_bytes()
    plan = json.loads(raw)
    base = HERE.parent
    p405 = base / "BKL046-DECam-NGC1365-SkyMapper-v405"
    original = json.loads(checked(p405 / "riscontro.json", plan["v405Result"]))
    des, receipt = catalog(plan, set(original["stars"]), mode)
    p404 = base / "BKL046-DECam-NGC1365-FITS-v404"
    archive = json.loads(checked(p404 / "riscontro.json", plan["v404Result"]))
    origins = {row[b]["sci"]["identity"]["EXPNUM"]: row[b]["sci"]["identity"]["DATE-OBS"]
               for row in archive["rows"] for b in BANDS}
    assert len(origins) == 6 and all(date > plan["releaseBefore"] for date in origins.values())
    p453 = base / "BKL046-DECam-campi-distinti-v453"
    relay = library(p453 / "verifica.py", plan["v453Code"])
    rec = json.loads(checked(p453 / "protocollo.json", plan["v453Plan"]))
    p452 = base / "BKL046-DECam-NGC2207-stesso-sistema-v452"
    compare = library(p452 / "verifica.py", rec["v452Code"])
    plan452 = json.loads(checked(p452 / "protocollo.json", rec["v452Plan"]))
    p436 = base / "BKL046-DECam-XP-controllo-v436"
    previous = json.loads(checked(p436 / "riscontro.json", rec["v436Result"]))
    spectra, captured = relay["replay"](rec, previous, compare, plan452)
    variants = [v for v in next(iter(spectra.values())) if v.startswith("DR4-figure")]
    cases = {}
    for idx, (field, exposures, observed, sky) in enumerate(captured):
        if field != plan["field"]:
            continue
        old = previous["visits"][idx]
        assert old["field"] == field and old["exposures"] == exposures
        assert set(exposures.values()) <= origins.keys()
        groups = {ccd: {sid: value for sid, value in stars.items()
                        if sid in observed[ccd] and sid in spectra} for ccd, stars in sky.items()}
        original_shifts = {item["detector"]: item["models"]["reference"]["shiftG"] for item in old["folds"]}
        visit = {"exposure": exposures, "ccd": {}}
        for ccd in groups:
            visit["ccd"][ccd] = {"xp": len(groups[ccd]), "des": len(des.keys() & groups[ccd].keys())}
        visit["cases"] = {}
        for variant in variants:
            refs = compare["matched"](groups, spectra, variant, "reference")
            values = compare["residuals"](observed, sky, refs)
            visit["cases"][variant] = {}
            for ccd, sample in values.items():
                hold = {sid: row for sid, row in sample.items() if sid in des}
                if len(hold) < plan["cuts"]["minStarsPerCcd"]:
                    continue
                shift = compare["offsets"](values, refs, ccd, "transported")
                methods = {"raw": {}, "historicalG": {"g": original_shifts[ccd]},
                           "transportedG": {"g": shift["g"]}, "transportedBoth": shift}
                target = {sid: {"DES": des[sid]} for sid in hold}
                visit["cases"][variant][ccd] = {
                    method: compare["rms"](hold, target, "DES", offset)
                    for method, offset in methods.items()}
        cases[str(idx+1)] = visit
    assert len(cases) == 3 and {i for visit in cases.values() for i in visit["exposure"].values()} == set(origins)
    results = {}
    for name in variants:
        cells = [record for visit in cases.values() for record in visit["cases"][name].values()]
        results[name] = {"evaluated": len(cells)}
        for baseline in ("raw", "historicalG"):
            pass_counts = {b: sum(row["transportedBoth"][b] < row[baseline][b] for row in cells) for b in METRICS}
            pair_pass = sum(all(row["transportedBoth"][b] < row[baseline][b] for b in METRICS) for row in cells)
            results[name][baseline] = {"allThreeImproved": pair_pass, "improvedByMetric": pass_counts}
    write_json(Path(output), {"schema": "BKL046_DECAM_DES_NGC1365_RESULT_V1",
                  "protocolSha256": sha256(raw).hexdigest(), "coverage": dict(receipt, qualified=len(des)),
                  "exposureDates": origins, "visits": cases, "summary": results,
                  "desUsedOnlyForScoring": True, "sharedTelescope": True,
                  "scientificClosures": 0, "nativeStarted": False})


if __name__ == "__main__":
    main(*sys.argv[1:])

