"""Measure paired star and spatial-sector omission sensitivity of the Gaia XP color comparison."""
from hashlib import sha256
import json
from pathlib import Path
import sys

DRIVER = "ca51583d20258e0799e7735e4a891b162b46ed6899e2e267a96cbbaf73fc298f"
REFERENCE = "541914afb7771171355ae9751f8f62cf123fee74a79acb4f6ed965d34002dc1e"
TILES = "eb36f255976fbef04ea8dd3acc20201153f20bec4dff1b3fe80c723e8d7768ae"

def read(path, pin):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != pin:
        raise ValueError(f"{path.name}: pin differs")
    return raw

base, packages, dll, output = map(Path,sys.argv[1:])
study = base/"BKL046-CFA-GaiaXP-Debayer-Colori-20261207"
driver = study/"confronta-gaia.py"
text = read(driver,DRIVER).decode("utf-8-sig")
reference = json.loads(read(study/"riscontro.json",REFERENCE))
regions_ic = json.loads(read(base/"BKL046-CFA-IC1805-stelle-v1"/"riscontro.json",TILES))["referenceTiles"]
env = {}
saved = sys.argv
try:
    sys.argv = [str(driver),*map(str,(base,packages,dll,output))]
    exec(compile(text[:text.index("\nevidence = {}")],str(driver),"exec"),env)
finally:
    sys.argv = saved

np = env["np"]

def sector(field, row):
    key = row["rawId"]
    if field == "M8M20":
        return key.split("-")[0]
    return "/".join(map(str,regions_ic[key]))

def subset_score(training, test):
    if len(training)<5 or len(test)<5:
        return None
    offsets = np.median(training,axis=0)
    shared = np.full(2,offsets[0])
    outcome = {}
    for key,zero in (("sharedCfaOffset",shared),("routeSpecificOffsets",offsets)):
        differences = np.quantile(np.abs(test-zero),.9,axis=0)
        outcome[key] = {"p90ByRoute":differences.tolist(),"debayerMinusDirect":float(differences[1]-differences[0])}
    return outcome

def describe(outcomes):
    usable = [row for row in outcomes if row["scores"] is not None]
    answer = {}
    for policy in ("sharedCfaOffset","routeSpecificOffsets"):
        values = [row["scores"][policy]["debayerMinusDirect"] for row in usable]
        answer[policy] = {"improves":sum(v<0 for v in values),"degrades":sum(v>0 for v in values),
                          "unchanged":sum(v==0 for v in values),"insufficient":len(outcomes)-len(usable),
                          "minMaxMag":[min(values),max(values)] if values else None}
    return answer

def field_report(field, build):
    cohort = env["join"][field]["rows"]
    data = build({row["rawId"] for row in cohort})
    complete = env["compare"](field,cohort,data)
    if complete != reference["fields"][field]:
        raise ValueError("Original Gaia comparison did not replay")
    training = [r for r in cohort if r["fit"] and data[r["rawId"]]["A"]["state"]=="MEASURED"]
    testing = [r for r in cohort if not r["fit"] and all(v["state"]=="MEASURED" for v in data[r["rawId"]].values())]
    train_regions = [sector(field,row) for row in training]
    test_regions = [sector(field,row) for row in testing]
    predictions = {r["sourceId"]:r for r in env["prediction"]["fields"][field]["perStar"]}
    summary = {}
    for model in env["RESPONSES"][field]:
        def errors(rows,cal):
            return np.asarray([np.mean(data[r["rawId"]][cal]["magnitudesByRouteHalf"],axis=1)-
                               predictions[r["sourceId"]]["colors"][model] for r in rows])
        train_set = errors(training,"A")
        by_cal = {}
        for cal in "AB":
            test_set = errors(testing,cal)
            unomitted = subset_score(train_set,test_set)
            for k,entry in unomitted.items():
                np.testing.assert_array_equal(entry["p90ByRoute"],
                    complete["models"][model]["heldout"][cal][k]["p90AbsoluteResidualMagByRoute"])
            test_star = [{"fitCount":len(training),"testCount":len(testing)-1,
                          "scores":subset_score(train_set,np.delete(test_set,i,axis=0))} for i in range(len(testing))]
            train_star = [{"fitCount":len(training)-1,"testCount":len(testing),
                           "scores":subset_score(np.delete(train_set,i,axis=0),test_set)} for i in range(len(training))]
            spatial = []
            for name in sorted(set(train_regions+test_regions)):
                a = train_set[np.array(train_regions)!=name]
                b = test_set[np.array(test_regions)!=name]
                spatial.append({"region":name,"fitCount":len(a),"testCount":len(b),"scores":subset_score(a,b)})
            domains = {"omitTestStar":test_star,"omitFitStar":train_star,"omitSectorFromBoth":spatial}
            by_cal[cal] = {"unomitted":unomitted,"summary":{n:describe(v) for n,v in domains.items()},"outcomes":domains}
        summary[model] = by_cal
    return {"fitUsed":len(training),"heldoutUsed":len(testing),"models":summary}

report = {"schema":"BKL046_RGGB_GAIA_XP_COLOR_OMISSION_SENSITIVITY_V1",
          "pins":{"driver":DRIVER,"prior":REFERENCE,"ic1805Tiles":TILES,"gaiaJoin":env["JOIN"],
                  "gaiaPassband":env["PASSBAND"]},
          "frozenColorMatchAndPopulationReplayed":True,
          "minimumFitAndTestStars":5,"omissionsAreSensitivityNotConfidenceIntervals":True,
          "fields":{f:field_report(f,b) for f,b in (("M8M20",env["m8_data"]),("IC1805",env["ic_data"]))},
          "nativeExecutions":0,"scientificClosures":0}
with output.open("x", encoding="utf-8",newline="\n") as writer:
    writer.write(json.dumps(report,sort_keys=True,indent=2,allow_nan=False)+"\n")
