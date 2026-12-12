from hashlib import sha256
import json
from math import isclose, isfinite
from pathlib import Path
from statistics import median
import sys

here = Path(__file__).parent
plan_pin = "cc09f5873f8e2be28bc5c8e18aa2843ac81d6eb0f4fa66929a62d7a13b7ff7c3"
bands = ("g", "r")


def read(path, pin):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != pin:
        raise ValueError(f"Sorgente difforme: {path.name}")
    return json.loads(raw)


def index(rows):
    by_ccd = {(row["field"], row["ccd"]): row for row in rows}
    assert len(by_ccd) == len(rows)
    return by_ccd


plan = read(here / "protocollo.json", plan_pin)
data = {name: read(here.parent / path, pin) for name, (path, pin) in plan["inputs"].items()}
photometry, headers, reference = (index(data[name]["pairs"]) for name in ("photometry","headers","reference"))
assert photometry.keys() == headers.keys() == reference.keys()
prior = data["prior"]
assert prior["crossFieldSourceAndExposureDisjoint"] is True
incumbent = {"NGC1291": prior["train"], "NGC253": prior["test"]}
observed = {field: {band: {row["header"][band]["EXPNUM"] for key, row in headers.items() if key[0]==field}
                    for band in bands} for field in incumbent}
assert all(observed["NGC1291"][band].isdisjoint(observed["NGC253"][band]) for band in bands)
visits = {}
common_sources = {field: set() for field in incumbent}
pairs = {field: set() for field in incumbent}
method_set = None
for (field, ccd), pair in sorted(photometry.items()):
    head = headers[field,ccd]["header"]
    visit_g, visit_r = (head[band]["EXPNUM"] for band in bands)
    old = {row["gaiaId"]: row for row in incumbent[field] if row["testExp"]==visit_g}
    stars = {star["sourceId"]: star for star in pair["stars"]}
    assert len(old)==9 and len(stars)==len(pair["stars"])
    records = []
    rejected = {}
    for sid, baseline in sorted(old.items()):
        prev = reference[field,ccd]["starResults"].get(sid)
        ref = data["reference"]["fields"][field]["matches"][sid]["row"]
        assert prev is not None and ref["quick_object_id"]==baseline["sourceId"]
        overlap={band:ref[f"expnum_{band}"] for band in bands
                 if band in prev["overlapBands"] or ref[f"expnum_{band}"] in observed[field][band]}
        if overlap:
            rejected[sid]=dict(reason="catalogue-exposure-overlap",bands=overlap)
            continue
        if any(band not in prev["residual"] for band in bands):
            rejected[sid]="paired-residual-missing"
            continue
        star=stars[sid]
        by_band={band:{name: values["instrumentalMag5"]+head[band]["MAGZERO"]-ref[f"mag_psf_{band}"]
                    for name,values in star["estimators"][band].items()} for band in bands}
        methods = tuple(sorted(by_band["g"]))
        if method_set is None:
            method_set=methods
        assert methods==method_set and len(methods)==6 and set(methods)==by_band["r"].keys()
        assert all(isclose(by_band[band]["fixed-0"],prev["residual"][band],abs_tol=1e-12) for band in bands)
        assert all(isclose(by_band["g"][name],baseline["raw"][name],abs_tol=1e-12) for name in methods)
        assert all(isfinite(value) for values in by_band.values() for value in values.values())
        common_sources[field].add(sid)
        pairs[field].add(ref["quick_object_id"])
        records.append(dict(source=sid,residual=by_band))
    assert len(records)+len(rejected)==len(old)
    medians={method:{"g":median(row["residual"]["g"][method] for row in records),
                     "r":median(row["residual"]["r"][method] for row in records),
                     "pairedColor":median(row["residual"]["g"][method]-row["residual"]["r"][method]
                                          for row in records)}
             for method in method_set} if records else {}
    visits[field,ccd]=dict(field=field,ccd=ccd,gExposure=visit_g,rExposure=visit_r,
                          matched=len(records),rejected=rejected,medians=medians,
                          included=[r["source"] for r in records])
assert common_sources["NGC1291"].isdisjoint(common_sources["NGC253"])
assert pairs["NGC1291"].isdisjoint(pairs["NGC253"])
[target] = [row for row in visits.values() if row["field"]=="NGC253"]
comparisons=[]
for reference_visit in (row for row in visits.values() if row["field"]=="NGC1291"):
    if min(reference_visit["matched"],target["matched"])<3:
        comparisons.append(dict(ngc1291Ccd=reference_visit["ccd"],ngc253Ccd=target["ccd"],
                                status="INSUFFICIENT_INDEPENDENT_PAIRED_STARS"))
        continue
    gaps={method:{metric:target["medians"][method][metric]-value
                  for metric,value in reference_visit["medians"][method].items()}
          for method in method_set}
    comparisons.append(dict(ngc1291Ccd=reference_visit["ccd"],ngc253Ccd=target["ccd"],gaps=gaps))
result=dict(schema="BKL046_DECAM_PAIRED_G_R_FIELD_CONTRAST_RESULT_V1",planSha256=plan_pin,
            visits=list(visits.values()),comparisons=comparisons,usedIndependentReferenceExposures=True,
            fieldsDisjoint=True,referenceFitPerformed=False,nativeStarted=False,scientificClosures=0)
with Path(sys.argv[1]).open("x",encoding="utf-8",newline="\n") as out:
    json.dump(result,out,sort_keys=True,indent=2,allow_nan=False)
    out.write("\n")