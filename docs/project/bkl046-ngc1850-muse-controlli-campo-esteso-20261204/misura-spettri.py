"""Run the pinned extraction on the two strict continuum controls."""
from hashlib import sha256
import json
from pathlib import Path
import sys

parent = Path(sys.argv[1]) / "BKL046-NGC1850-MUSE-spettri-controlli-20261204" / "misura.py"
work = Path(sys.argv[2])
raw = parent.read_bytes()
if sha256(raw).hexdigest() != "22cbdeab85a6e3862f44efd534899bac596d32a997f8786195d754a43a489f5b":
    raise ValueError("Frozen spectral evaluator differs")
manifest_pin = "ff43c17803a51ea724e39992d87676fd880fcce0f3a3d759018d00d667a35316"
manifest = (work/"acquisizione-spettri.json").read_bytes()
if sha256(manifest).hexdigest() != manifest_pin:
    raise ValueError("Frozen control spectrum roster differs")
selection = (work/"riscontro.json").read_bytes()
if sha256(selection).hexdigest() != json.loads(manifest)["selectionSha256"]:
    raise ValueError("Independent continuum selection differs")
rows = json.loads(selection)
controls = {row["sourceId"]:row for row in rows["rows"] if
            row["deltaG"] <= 0.5 and row["sourceId"] in rows["widerEligibleCommon"]}
for cut in json.loads(manifest)["cutouts"]:
    row = controls[cut["sourceId"]]
    if (row["g"] != cut["g"] or
            row["visits"][cut["product"]]["spectralCutoutCenterWorld"] != cut["center"]):
        raise ValueError("Spectral cutout identity differs")
source = raw.decode("utf-8-sig")
for old, new in [
    ('ded02ac1e4616fbe29f3c2d39f0140cb1d160e248d507e6e5189fd3cbb604b74', manifest_pin),
    ('work/"acquisizione.json"', 'work/"acquisizione-spettri.json"'),
    ('len(sample) != 3 or len(cutouts) != 12', 'len(sample) != 2 or len(cutouts) != 8'),
    ('brightnessMatched=False', 'brightnessMatched=True'),
]:
    if source.count(old) != 1:
        raise ValueError("Pinned evaluator adaptation differs")
    source = source.replace(old, new)
scope = {"__file__": str(parent), "__name__": "muse_strict_controls"}
exec(compile(source, str(parent), "exec"), scope)
scope["main"]()
