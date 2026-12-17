"""Replay v746 selection over the three new pair visits and the reference."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
import warnings

archive, work, runtime, support = map(Path, sys.argv[1:])
sys.path[:0] = [str(runtime), str(support)]
import numpy as np
from astropy.io import fits
from astropy.time import Time
from astropy.wcs import FITSFixedWarning, WCS
from scipy.ndimage import maximum_filter, median_filter, minimum_filter

warnings.filterwarnings("ignore", category=FITSFixedWarning)

def checked(path, pin):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != pin:
        raise ValueError(f"Different pinned source: {path.name}")
    return raw

protocol = work / "protocollo.json"
pin = "f9ce2cabb2c0fa96c6ac4d6f89d448c326e55313b654e211ec98cacb5294cd1c"
p = json.loads(checked(protocol, pin))
pins = p["coveragePins"]
historical_dir = archive / "BKL046-SPCC-NGC1850-MUSE-epoche-v686"
historical_rel = "BKL046-SPCC-NGC1850-MUSE-epoche-v686/riscontro.json"
prior = json.loads(checked(archive / historical_rel, p["inputs"][historical_rel]))
engine = historical_dir / "verifica-epoche.py"
checked(engine, pins["originalRegistration"])
run = runpy.run_path(str(engine))["run"]
run.__globals__.update(np=np, fits=fits, WCS=WCS, Time=Time, maximum_filter=maximum_filter,
                       median_filter=median_filter, minimum_filter=minimum_filter)

ext = archive / "BKL046-NGC1850-MUSE-visite-estese-20261203"
coverage = json.loads(checked(ext / "riscontro.json", pins["newRegisteredReport"]))
manifest = json.loads(checked(ext / "acquisizione.json", pins["newAcquisition"]))
files = {entry["product"]:entry for entry in manifest}
visits, fields = [], []
for row in coverage["rows"]:
    if not row.get("pairCoveredAndMatched"):
        continue
    info = files[row["product"]]
    index = info["index"]
    run.__globals__["PRODUCTS"] = [(None,None)] * (index-1) + [
        (row["product"].removeprefix("ivo://eso.org/ID?ADP."), info["sha256"])
    ]
    visit = run(archive, ext, index)
    stars = {star["sourceId"]:star for star in visit["diagnostic"]["targetDiagnostic"]}
    if (visit["mjd"] != row["mjd"] or stars != row["targets"]
            or visit["holdoutMedianArcsec"] != row["holdoutMedianArcsec"]):
        raise ValueError("New registration replay differs")
    visits.append(visit)
    fields.append(ext / info["file"])
visits.append(prior["products"][3])
fields.append(historical_dir / "campo-4.fits")
if len(visits) != 4 or p["visitIndices"] != list(range(len(visits))):
    raise ValueError("Frozen visit sequence differs")

original = archive / "bkl046-ngc1850-controlli-luminosita-muse-v746" / "seleziona-controlli.py"
code = checked(original, pins["originalSelection"]).decode("utf-8-sig")
before = 'passes=finite==25 and near<=freeze["maximumPeakOffsetArcsec"])'
after = ('passes=finite==25 and near<=freeze["maximumPeakOffsetArcsec"],\n'
         '                                       spectralCutoutCenterWorld=wcs.all_pix2world([xy],0)[0].tolist())')
if code.count(before) != 1:
    raise ValueError("Original selector output boundary differs")
namespace = {"__file__":str(original), "__name__":"archived_control_selection"}
exec(compile(code.replace(before, after), str(original), "exec"), namespace)
old_read = namespace["read"]
virtual_fields = {f"BKL046-SPCC-NGC1850-MUSE-epoche-v686/campo-{i}.fits": field
                  for i, field in enumerate(fields, 1)}

def selected_read(root, rel, pin=None):
    if rel == historical_rel:
        return json.dumps({"products":visits}).encode("utf-8")
    if rel in virtual_fields:
        return checked(virtual_fields[rel], pin)
    return old_read(root, rel, pin)

namespace.update(VISITS=tuple(p["visitIndices"]), read=selected_read)
result = namespace["main"](archive, runtime, protocol)
result["visitProducts"] = [dict(product=v["product"], midUtc=v["midUtc"], fieldSha256=v["fieldPin"]) for v in visits]
result["partialSupportByVisitCount"] = Counter(
    sum(visit.get("passes",False) for visit in row["visits"].values())
    for row in result["rows"] if row["visits"]
)
result["continuumOnly"] = True
print(json.dumps(result, indent=2, allow_nan=False))