"""Freeze and retrieve spectra for all controls within 0.5 mag in four visits."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import sys
from urllib.parse import urlencode
from urllib.request import urlopen


def main(work):
    raw = (work/"riscontro.json").read_bytes()
    pin = "d215905e9a7458b4651c4125645e9f511cce2b9d524bfa84d7fb4deeb81e73d0"
    if sha256(raw).hexdigest() != pin:
        raise ValueError("Frozen continuum report differs")
    result = json.loads(raw)
    controls = [row for row in result["rows"] if
                row["deltaG"] <= 0.5 and row["sourceId"] in result["widerEligibleCommon"]]
    if len(controls) != 2 or any(len(row["visits"]) != 4 for row in controls):
        raise ValueError("Unexpected strict selection")
    band = "4.90e-7 6.95e-7"
    radius = 3/3600
    endpoint = "https://dataportal.eso.org/dataPortal/soda/sync"

    def acquire(task):
        i, j, row, product, visit = task
        center = visit["spectralCutoutCenterWorld"]
        circle = " ".join(format(v,".15g") for v in [*center, radius])
        with urlopen(endpoint + "?" + urlencode(dict(ID=product, BAND=band, CIRCLE=circle)), timeout=70) as reply:
            payload = reply.read(15_000_001)
        if not payload.startswith(b"SIMPLE  =") or len(payload) > 15_000_000 or len(payload) % 2880:
            raise ValueError(f"Expected bounded FITS: {row['sourceId']}/{product}")
        name = f"spettro-{i}-{j}.fits"
        with (work/name).open("xb") as file:
            file.write(payload)
        return dict(name=name, product=product, sourceId=row["sourceId"], center=center,
                    circle=circle, g=row["g"], bytes=len(payload), sha256=sha256(payload).hexdigest())

    tasks = [(i, j, row, product, visit)
             for i, row in enumerate(controls, 1)
             for j, (product, visit) in enumerate(row["visits"].items(), 1)]
    with ThreadPoolExecutor(max_workers=3) as pool:
        records = list(pool.map(acquire, tasks))
    manifest = dict(schema="BKL046_NGC1850_MUSE_STRICT_CONTROL_SPECTRA_V1",
                    selectionSha256=pin, endpoint=endpoint, bandMeters=band, cutouts=records)
    with (work/"acquisizione-spettri.json").open("x", encoding="utf-8", newline="\n") as out:
        print(json.dumps(manifest, indent=2, sort_keys=True), file=out)

if __name__ == "__main__":
    main(Path(sys.argv[1]))
