"""Full-factorial sensitivity of the archived MUSE narrow-band extraction."""
from hashlib import sha256
from itertools import combinations, product
import json
from pathlib import Path
import sys

archive, work, runtime, support = map(Path, sys.argv[1:])
def read(path, pin=None):
    raw = path.read_bytes()
    if pin is not None and sha256(raw).hexdigest() != pin:
        raise ValueError(f"Different pinned source: {path.name}")
    return raw

protocol_sha = "4f30a0e32299e4f05e7f394b2430ab2eb09e13293f231e63db662e3f367f5415"
p = json.loads(read(work / "protocollo.json", protocol_sha))
ext = archive / "BKL046-NGC1850-MUSE-visite-estese-20261203"
previous = json.loads(read(ext / "riscontro-spettri.json", p["latestReportSha256"]))
recipe = ext / "misura-spettri.py"
code = read(recipe, p["extractionScriptSha256"]).decode()
head, boundary, _ = code.partition('results = api["measure"]')
if not boundary:
    raise ValueError("Pinned handoff changed")
scope = {"__file__":str(recipe)}
saved = sys.argv
try:
    sys.argv = [str(recipe),str(archive),str(ext),str(runtime),str(support)]
    exec(compile(head, str(recipe), "exec"), scope)
finally:
    sys.argv = saved

np, api, model, base, bands = (scope[name] for name in ("np","api","model","base","bands"))
factors = ("radiusArcsec","moffatBeta","backgroundDegree")
levels = [p[f] for f in factors]
grid = list(product(*levels))
label = lambda config: "/".join(str(v) for v in config)
model["extract"].__globals__["MODELS"] = tuple(grid)

baseline = scope["historic"]
ref = baseline["pairVisit"]
v686 = archive / "BKL046-SPCC-NGC1850-MUSE-epoche-v686"
ref_registry = json.loads(read(v686 / "riscontro.json", api["EPOCH_PIN"]))
ref_visit, = [v for v in ref_registry["products"] if v["product"] == ref]
old_cuts = json.loads(read(v686 / "ritagli.json", api["CUT_PIN"]))
old_cuts = [r for r in old_cuts if r["product"] == ref]
reference = api["measure"](old_cuts,{ref:ref_visit},model,base,bands,v686)
trials = api["measure"](scope["cuts"],scope["visits"],model,base,bands,ext) | reference
a,b = base["A"],base["B"]
prior_reports = previous["models"] | {ref:baseline["models"][ref]}
max_drift = {"new":0., "reference":0.}
for visit, stars in prior_reports.items():
    group = "reference" if visit == ref else "new"
    for sid, old in stars.items():
        new = trials[visit][sid]
        for k, expected in old.items():
            if expected["eligible"] != new[k]["eligible"]:
                raise ValueError("Original model eligibility changed")
            for band, row in expected["filters"].items():
                actual = new[k]["filters"][band]["counts"]
                drift = abs(actual / row["counts"] - 1)
                max_drift[group] = max(drift,max_drift[group])
                np.testing.assert_allclose(actual,row["counts"],rtol=1e-6 if visit == ref else 1e-12,atol=0)

def ratio(stars, config):
    first, second = [stars[sid][label(config)] for sid in (a,b)]
    if not first["eligible"] or not second["eligible"]:
        return None
    return (second["ratios"]["F673N"]/second["ratios"]["F502N"]) / (
             first["ratios"]["F673N"]/first["ratios"]["F502N"])

def contrast(records, index):
    items = []
    level_pairs = list(zip(levels[index],levels[index][1:]))
    for conf in grid:
        for lo,hi in level_pairs:
            if conf[index] != lo:
                continue
            alt = conf[:index] + (hi,) + conf[index+1:]
            if conf not in records or alt not in records:
                continue
            items.append(dict(fromModel=label(conf),toModel=label(alt),logEffect=records[alt]-records[conf]))
    return items

def interactions(records, i, j):
    items = []
    for conf in grid:
        for lo_i,hi_i in zip(levels[i],levels[i][1:]):
            for lo_j,hi_j in zip(levels[j],levels[j][1:]):
                if conf[i] != lo_i or conf[j] != lo_j:
                    continue
                via_i = conf[:i] + (hi_i,) + conf[i+1:]
                via_j = conf[:j] + (hi_j,) + conf[j+1:]
                both = via_i[:j] + (hi_j,) + via_i[j+1:]
                if all(k in records for k in (conf,via_i,via_j,both)):
                    log = records[both]-records[via_i]-records[via_j]+records[conf]
                    items.append(dict(lowerModel=label(conf),upperModel=label(both),logInteraction=log))
    return items

rows = []
all_eligible = set(grid)
for visit, stars in trials.items():
    supported = {cfg:ratio(stars,cfg) for cfg in grid}
    all_eligible &= {cfg for cfg,value in supported.items() if value is not None}
    if visit == ref:
        continue
    anchored = {}
    not_qualified = []
    for cfg,value in supported.items():
        old = ratio(reference[ref],cfg)
        if value is None or old is None:
            not_qualified.append(label(cfg))
        else:
            anchored[cfg] = float(np.log(value/old))
    rows.append(dict(product=visit, midUtc=scope["visits"][visit]["midUtc"],
                     relativePairByModel={label(k):float(np.expm1(v)) for k,v in anchored.items()},
                     excluded=not_qualified,
                     conditionalFactors={name:contrast(anchored,i) for i,name in enumerate(factors)},
                     interactions={factors[i]+"/"+factors[j]:interactions(anchored,i,j)
                                   for i,j in combinations(range(len(factors)),2)}))

print(json.dumps(dict(schema="BKL046_NGC1850_MUSE_PAIRED_EXTRACTION_FACTORS_RESULT_V1",
                      protocolSha256=protocol_sha,maxRelativeCountDrift=max_drift,reference=ref,
                      commonModels=[label(cfg) for cfg in grid if cfg in all_eligible], rows=rows,
                      fittedModels=trials, nativeExecutions=0, scientificClosures=0),
                 indent=2, allow_nan=False))