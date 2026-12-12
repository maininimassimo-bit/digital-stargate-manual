from hashlib import sha256
from io import BytesIO
import json
import math
from pathlib import Path
import statistics
import sys
from zipfile import ZipFile

ROOT = Path(__file__).parent
sys.path.insert(0, "O:/BKL046-ACS-WFC-runtime-7.2.0")
import numpy as np
from astropy.io.votable import parse_single_table

def verified(path, pin):
    raw = Path(path).read_bytes()
    if sha256(raw).hexdigest() != pin:
        raise ValueError(f"Pin differs: {path}")
    return raw

def parse(path, pin):
    return json.loads(verified(path, pin))

def index(rows):
    return {(tuple(row["referencePixel"]), tuple(row["worldDeg"])): row for row in rows}

plan = parse(ROOT/"protocollo.json", "0de74d9d332b4d130fc6b0ff18918b14202f788fe7a5f47e4d9af4787d9b9077")
prior = Path("O:/BKL046-DECam-XP-esterno-v294")
coverage = parse(prior/"riscontro.json", plan["coverageSha256"])
source = parse("O:/BKL046-DECam-Gaia-astrometria-v1/riscontro.json", plan["gaiaSha256"])
aperture = parse("O:/BKL046-DECam-aperture-pilota-v1/riscontro.json", plan["apertureSha256"])
payload = verified(prior/"coefficienti.vot", coverage["queryAndResponseSha256"]["coefficienti.vot"])
rows = parse_single_table(BytesIO(payload)).to_table(use_names_over_ids=True)
require_ids = set(coverage["fields"]["NGC1291"]["continuousIds"])
if len(rows) != len(require_ids) or {str(int(row["source_id"])) for row in rows} != require_ids or len(rows) < 5:
    raise ValueError("Coefficient cohort differs")
runner_path = Path("O:/BKL046-GaiaXP-ACS-covarianza-standard-v1/verifica.py")
runner_bytes = verified(runner_path, plan["reusedRunnerSha256"])
runner = {"__name__": "pinned_photometric_helpers"}
exec(compile(runner_bytes, str(runner_path), "exec"), runner)
grid = np.arange(336., 1021., 2.)
model_id, model = runner["basis_model"](Path("O:/BKL046-v571-ripristino-da-staging-v1/v571-reconstructed.zip"),
    {"archiveSha256": plan["capsuleSha256"], "modelSha256": plan["modelSha256"]}, len(grid))
path = "O:/BKL046-MARS-DECam-banda-r-v1/BKL046-MARS-DECam-banda-r-v1.zip"
with ZipFile(BytesIO(verified(path, plan["passbandSha256"]))) as archive:
    band = np.loadtxt(BytesIO(archive.read("scidoc0434.txt")))
wave = band[:,0]/10
throughput = band[:,2]
atmosphere = band[:,6]
if not (np.all(np.diff(wave)>0) and np.all(throughput>=0) and np.all(atmosphere>0)):
    raise ValueError("Unexpected DES response")
methods = {"referenceAtmosphere": throughput, "instrumentOnly": throughput/atmosphere}
weights = {}
for name, response in methods.items():
    if np.any(response[(wave<grid[0]) | (wave>grid[-1])] != 0):
        raise ValueError("DECam response extends outside XP grid")
    first, second = [runner["design_weights"]([(wave,response)],grid,order) for order in (4,8)]
    np.testing.assert_allclose(first,second,rtol=1e-10,atol=1e-12)
    weights[name] = second * (1e-9 /(6.62607015e-34 * 299792458.))
results = {}
for row in rows:
    record = {}
    for band_name,(design,merge) in model.items():
        n = int(row[f"{band_name}_n_parameters"])
        if n != 55 or int(row[f"{band_name}_basis_function_id"]) != plan["basisIds"][band_name]:
            raise ValueError("Incompatible catalogue basis")
        coeff, errors, packed = (np.array(row[f"{band_name}_{col}"],dtype=float)
            for col in ("coefficients","coefficient_errors","coefficient_correlations"))
        corr = np.eye(n)
        i,j = np.tril_indices(n,-1)
        corr[i,j] = corr[j,i] = packed
        if np.linalg.eigvalsh(corr)[0] <= 0:
            raise ValueError("Nonpositive coefficient correlation")
        record[band_name] = ((merge[:,None]*design),coeff,corr*np.outer(errors,errors))
    star = {}
    for name,w in weights.items():
        means, std = [], []
        for design,coeff,cov in record.values():
            projection = w @ design
            means.append(float(projection@coeff))
            std.append(math.sqrt(float(projection@cov@projection)))
        mean = sum(means)
        if not math.isfinite(mean) or mean <= 0:
            raise ValueError("Synthetic flux not positive")
        mag_factor = 2.5 / math.log(10) / mean
        star[name] = {
            "syntheticPhotonFlux":mean,
            "formalMagSigmaBpRpIndependent":mag_factor*math.hypot(*std),
            "formalMagSigmaUpperWithUnknownBpRpCross":mag_factor*sum(std)
        }
    results[str(int(row["source_id"]))] = star

association, = (f for f in source["fields"] if f["field"]=="NGC1291")
observations, = (f for f in aperture["fields"] if f["field"]=="NGC1291")
pixels = index(observations["measurements"])
ap = {row["sourceId"]: pixels[(tuple(row["referencePixel"]),tuple(row["worldDeg"]))]["measurements"]
      for row in association["matches"] if row.get("sourceId") in require_ids and row.get("strictSubset")}
if ap.keys() != require_ids:
    raise ValueError("Aperture IDs differ")
visits = []
ordered_ids = sorted(require_ids)
for i,visit in enumerate(observations["visits"]):
    methods = {}
    for name in weights:
        delta = [-2.5*math.log10(ap[s][i]["largeFluxDetectorUnits"]/results[s][name]["syntheticPhotonFlux"]) for s in ordered_ids]
        residual = [x-statistics.median(delta[:j]+delta[j+1:]) for j,x in enumerate(delta)]
        methods[name] = {"medianAbsoluteResidualMag":statistics.median(map(abs,residual)),
                         "maxAbsoluteResidualMag":max(map(abs,residual)),
                         "residualsMag":dict(zip(ordered_ids,residual,strict=True))}
    visits.append({"visit":visit["visit"],"detector":visit["detector"],"methods":methods})
report = {"schema":plan["schema"], "field":"NGC1291", "modelSolutionId":model_id, "sources":results, "visits":visits,
          "absoluteZeroPoint":False,"scientificClosures":0}
with Path(sys.argv[1]).open("x",encoding="utf-8",newline="\n") as out:
    out.write(json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n")
