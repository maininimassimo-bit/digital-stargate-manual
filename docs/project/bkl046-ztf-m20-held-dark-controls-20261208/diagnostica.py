"""Read image quality diagnostics for all ten control exposures."""
import gzip
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys

sys.path.insert(0,"O:/BKL046-ACS-WFC-runtime-7.2.0")
from astropy.io import fits


def main(root, output):
    selected = {}
    manifest_hashes = {}
    for name in ("acquisizione.json","recupero.json","recupero-2.json"):
        raw = (root/name).read_bytes()
        manifest_hashes[name] = sha256(raw).hexdigest()
        rows = json.loads(raw)
        if isinstance(rows,dict):
            rows=[rows]
        for row in rows:
            if row["kind"] == "sciimg":
                selected[row["ref"]] = row
    if len(selected) != 10 or any(item.get("unavailable") for item in selected.values()):
        raise ValueError("SCIENCE_SCOPE")
    controls = []
    for ref,item in sorted(selected.items()):
        raw=(root/item["file"]).read_bytes()
        if sha256(raw).hexdigest() != item["sha256"]:
            raise ValueError(f"SCIENCE_HASH {ref}")
        body=gzip.decompress(raw) if raw[:2]==bytes((31,139)) else raw
        h=fits.getheader(BytesIO(body))
        controls.append(dict(ref=ref, **{key:h[key] for key in
            ("INFOBITS","MAGZP","MAGZPRMS","MAGLIM","CLOUDS","MOONALT","MOONESB","AIRMASS")}))
    result=dict(manifests=manifest_hashes,diagnosticOnly=True,controls=controls)
    with output.open("x", encoding="utf-8", newline="\n") as writer:
        writer.write(json.dumps(result, indent=2, sort_keys=True, allow_nan=False)+"\n")

if __name__ == "__main__":
    main(*(Path(x) for x in sys.argv[1:]))