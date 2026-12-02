import csv
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import sys
from urllib.parse import urlencode
from urllib.request import Request, urlopen


HERE = Path(__file__).parent
PREV = HERE.parent / "BKL046-DELVE-provenienza-selettore-v474"
SCORES = HERE.parent / "BKL046-DECam-NGC2207-notte-holdout-v473"
OLD = Path("O:/BKL046-DECam-NGC2207-DELVE-v455")
BANDS = ("g", "r")


def checked(path, expected):
    value = path.read_bytes()
    if sha256(value).hexdigest() != expected:
        raise ValueError(f"Pin differs: {path.name}")
    return value


def library(path, pin):
    context = {"__file__": str(path), "__name__": "pinned_dependency"}
    exec(compile(checked(path, pin), str(path), "exec"), context)
    return context


def csv_rows(raw):
    return list(csv.DictReader(StringIO(raw.decode("utf-8-sig"), newline="")))


def catalogue(plan, mode, tested):
    module = library(PREV / "verifica.py", plan["provenanceCode"])
    previous_plan = json.loads(checked(PREV / "protocollo.json", plan["provenanceProtocol"]))
    selected = module["cohort"](previous_plan)
    expected = {row["quick_object_id"]: row for row in
                csv_rows(checked(PREV / "risposta.csv", plan["bestExposureIds"]))}
    if set(expected) != selected:
        raise ValueError("Reference cohort changed")
    columns = ["quick_object_id"] + [f"{col}_{b}" for b in BANDS for col in
                                     ("expnum", "mag_psf", "magerr_psf", "flags")]
    spec = ("SELECT " + ", ".join(columns) + " FROM delve_dr2.objects WHERE quick_object_id IN (" +
            ",".join(sorted(selected, key=int)) + ") ORDER BY quick_object_id").encode()
    file = HERE / "migliore.csv"
    request_file = HERE / "consulta.sql"
    if mode == "capture":
        params = urlencode({"ofmt": "csv", "async": "False", "sql": spec.decode()})
        request = Request(previous_plan["endpoint"]+"?"+params,
                          headers={"X-DL-AuthToken": "anonymous.0.0.anon_access"})
        with urlopen(request, timeout=40) as response:
            if response.status != 200:
                raise ValueError("Catalogue HTTP status")
            raw = response.read(500001)
    else:
        if request_file.read_bytes() != spec:
            raise ValueError("Request differs")
        raw = file.read_bytes()
    if len(raw) > 500000:
        raise ValueError("Oversize catalogue")
    data = csv_rows(raw)
    if len(data) != len(selected) or set(data[0]) != set(columns) or {r["quick_object_id"] for r in data} != selected:
        raise ValueError("Catalogue response shape differs")
    values = {}
    for row in data:
        oid = row["quick_object_id"]
        for b in BANDS:
            exposure = int(row["expnum_"+b])
            if exposure != int(expected[oid]["expnum_"+b]) or exposure in tested:
                raise ValueError("Best exposure changed or overlaps the tested images")
        mags = {b: float(row["mag_psf_"+b]) for b in BANDS}
        if all(10 < mags[b] < 25 and 0 < float(row["magerr_psf_"+b]) <= .05
               and 0 <= int(row["flags_"+b]) <= 3 for b in BANDS):
            values[oid] = mags
    if mode == "capture":
        for path, bytes_ in ((request_file, spec), (file, raw)):
            with path.open("xb") as out:
                out.write(bytes_)
    previous = json.loads(checked(OLD / "riscontro.json", plan["cohortResult"]))
    targets = {}
    for ccd, summary in previous["countsByCCD"].items():
        rows = csv_rows(checked(OLD / ccd / "catalogo.csv", summary["replySha256"]))
        targets[ccd] = {row["source_id"]: values[row["coadd_object_id"]] for row in rows
                        if row["coadd_object_id"] in values}
    if sum(map(len, targets.values())) != len(values):
        raise ValueError("Reference mapping ambiguous")
    return targets, sha256(spec).hexdigest(), sha256(raw).hexdigest()


def main(mode, output):
    if mode not in ("capture", "replay"):
        raise ValueError("Invalid mode")
    raw = (HERE / "protocollo.json").read_bytes()
    plan = json.loads(raw)
    v473 = library(SCORES / "misura.py", plan["scoreCode"])
    scoring = json.loads(checked(SCORES / "protocollo.json", plan["scoreProtocol"]))
    report = json.loads(checked(SCORES / "acquisizione.json", plan["acquisition"]))
    old = json.loads(checked(SCORES / "riscontro.json", plan["scoreEarlier"]))
    tested = {item["identity"]["EXPNUM"] for rows in report["filesByNight"].values()
              for item in rows.values()}
    if len(tested) != 8:
        raise ValueError("Target exposure count differs")
    single, query_pin, reply_pin = catalogue(plan, mode, tested)
    earlier = v473["library"](v473["REFERENCE"] / "misura.py", v473["MEASURE"])
    pins = json.loads(checked(v473["REFERENCE"] / "riferimenti-misura.json", v473["PINS"]))
    rule = v473["library"](v473["RULE"], scoring["sourcePins"]["rule"])
    compare, samples, spectra, weighted, coords, photo, evaluate, aperture = earlier["inputs"](
        v473["REFERENCE"].parent, pins, scoring["detectors"])
    measured = {night: earlier["measure"](report, night, coords, photo, evaluate, aperture)
                for night in old["nights"]}
    score = v473["score"]
    if score(compare, rule, scoring, measured, samples, spectra, weighted) != (old["cases"], old["summary"]):
        raise ValueError("Original result differs")
    reduced = {ccd: {sid: weighted[ccd][sid] for sid in group} for ccd, group in single.items()}
    multi_cases, multi_summary = score(compare, rule, scoring, measured, samples, spectra, reduced)
    single_cases, single_summary = score(compare, rule, scoring, measured, samples, spectra, single)
    for variant, nights in single_cases.items():
        for night, detectors in nights.items():
            for ccd, fold in detectors.items():
                reference = multi_cases[variant][night][ccd]
                if (fold["eligible"], fold["held"], fold.get("method")) != (
                        reference["eligible"], reference["held"], reference.get("method")):
                    raise ValueError("References differ in scoring cohort or selector")
    result = {"schema": plan["schema"], "protocolSha256": sha256(raw).hexdigest(),
              "requestSha256": query_pin, "replySha256": reply_pin, "weightedOriginalReplayed": True,
              "jointQualifiedByCcd": {name: len(group) for name, group in single.items()},
              "weighted": {"summary": multi_summary, "cases": multi_cases},
              "bestExposure": {"summary": single_summary, "cases": single_cases},
              "exactExposureDisjointness": True, "sharedCalibrationMayRemain": True,
              "testedExposures": sorted(tested), "nativeStarted": False, "scientificClosures": 0}
    with (HERE / output).open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result, out, sort_keys=True, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main(*sys.argv[1:])
