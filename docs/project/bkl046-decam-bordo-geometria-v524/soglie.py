import hashlib
import io
import json
from contextlib import redirect_stdout
from pathlib import Path

here = Path(__file__).parent
prior = here.parent / "BKL046-DECam-dome-flat-holdout-catalogo-v521"
source = (prior / "verifica.py").read_bytes()
expected = "412da1511e48bb6d86904318f466432c185f41c96984ecbe444fe1c1fd0de5dd"
if hashlib.sha256(source).hexdigest() != expected:
    raise ValueError("Verificatore v521 difforme")
plan = (prior / "protocollo-misura.json").read_bytes()
if hashlib.sha256(plan).hexdigest() != "e865060b35fb3b760f7c1ae86308e9bd3498539f59ddade6e49fe6a88b826172":
    raise ValueError("Protocollo v521 difforme")
record = (prior / "riscontro.json").read_bytes()
if hashlib.sha256(record).hexdigest() != "20de9778ffdd57eb21e1fb70b1a9fb39d47f3c6dd4d648247dfb4961e98a9d5b":
    raise ValueError("Riscontro v521 difforme")
rows = []
scope = {"__file__": str(prior / "verifica.py")}


def count(record, amplifier, header, active, corrected):
    np = scope["np"]
    threshold = float(header[f"SATURAT{amplifier}"])
    if threshold <= 30000:
        raise ValueError("Soglia inattesa")
    candidates = np.isfinite(corrected) & (corrected > 0) & (active >= 30000)
    y, x = np.indices(active.shape, sparse=True)
    physical_x = x + (1024 if amplifier == "A" else 0)
    edge = (physical_x < 16) | (physical_x >= 2032) | (y < 16) | (y >= 4080)
    candidates &= edge
    rows.append({"archiveMd5": record["archiveMd5"], "amplifier": amplifier,
                 "headerThreshold": threshold,
                 "diagnosticallyExcludedHighPixels": int(candidates.sum()),
                 "atOrAboveHeaderNumberInRawAdu": int((candidates & (active >= threshold)).sum()),
                 "atOrAboveHeaderNumberAfterOverscan": int((candidates & (corrected >= threshold)).sum())})


scope["count"] = count
needle = "        n = valid.reshape"
decoded = source.decode()
if decoded.count(needle) != 1:
    raise ValueError("Punto di osservazione ambiguo")
observed = io.StringIO()
with redirect_stdout(observed):
    exec(compile(decoded.replace(needle, "        count(record, amplifier, h, active, corrected)\n" + needle),
                 "verified-v521-raw-threshold.py", "exec"), scope)
if len(rows) != 12 or json.loads(observed.getvalue()) != json.loads(record):
    raise ValueError("Copertura o replica v521 difforme")
print(json.dumps({"schema": "BKL046_DECAM_RAW_HEADER_THRESHOLD_DIAGNOSIS_V1",
                  "sourceCodeSha256": expected,
                  "scope": "Numeric comparison only: threshold convention and residual nonlinearity unverified",
                  "rows": rows, "scientificClosure": False}, indent=2, sort_keys=True))
