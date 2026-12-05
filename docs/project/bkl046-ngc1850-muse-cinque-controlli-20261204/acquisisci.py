"""Acquire only the three additional spectra sets for the frozen selection."""
from hashlib import sha256
import json
from pathlib import Path
import sys

work = Path(sys.argv[1])
prior = work.parent / "BKL046-NGC1850-MUSE-controlli-campo-esteso-20261204"
runner = prior / "acquisisci-spettri.py"
data = runner.read_bytes()
if sha256(data).hexdigest() != "db6ca34be20c15e9327b65230a79a3e71dab3645b061a7ad19f53c35097254b8":
    raise ValueError("Pinned downloader differs")
previous = (prior / "acquisizione-spettri.json").read_bytes()
if sha256(previous).hexdigest() != "ff43c17803a51ea724e39992d87676fd880fcce0f3a3d759018d00d667a35316":
    raise ValueError("Prior acquisition manifest differs")
source = data.decode("utf-8-sig")
for old, new in [
    ('(work/"riscontro.json")', '(prior/"riscontro.json")'),
    ('row["deltaG"] <= 0.5', '0.5 < row["deltaG"] <= 1.0'),
    ('len(controls) != 2', 'len(controls) != 3'),
    ('"spettro-{i}-{j}.fits"', '"spettro-aggiunto-{i}-{j}.fits"'),
    ('    manifest = dict', '''    old_records = json.loads(previous)["cutouts"]
    for row in old_records:
        row["name"] = f"../{prior.name}/{row['name']}"
    records = old_records + records
    manifest = dict'''),
    ('BKL046_NGC1850_MUSE_STRICT_CONTROL_SPECTRA_V1', 'BKL046_NGC1850_MUSE_FIVE_CONTROL_SPECTRA_V1'),
]:
    if source.count(old) != 1:
        raise ValueError("Downloader adaptation boundary differs")
    source = source.replace(old, new)
exec(compile(source, str(runner), "exec"), {"__file__":str(runner), "__name__":"__main__", "prior":prior, "previous":previous})
