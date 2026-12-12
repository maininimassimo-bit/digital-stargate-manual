"""Acquire bounded ESO SODA cutouts for the three frozen continuum controls."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import sys
from urllib.parse import urlencode
from urllib.request import urlopen


def main():
    source, work = map(Path, sys.argv[1:])
    raw = source.read_bytes()
    pin = "585ebe94cade82d5b3cbb85cd1e3962e8c38131e053968d3d74fd6522822d410"
    if sha256(raw).hexdigest() != pin:
        raise ValueError("Frozen continuum controls changed")
    catalogue = json.loads(raw)
    inputs = catalogue["overlap"][-1]
    controls = inputs["nearest"]
    if len(controls) != 3 or len(inputs["products"]) != 4:
        raise ValueError("Unexpected control selection")
    band = "4.90e-7 6.95e-7"
    radius = 0.0008333333333333
    endpoint = "https://dataportal.eso.org/dataPortal/soda/sync"

    def acquire(task):
        ordinal, control, visit, product = task
        sid = control["sourceId"]
        center = control["candidateCutoutCentersWorldByProduct"][product]
        fields = dict(ID=product, BAND=band,
                      CIRCLE=" ".join(format(v,".15g") for v in [*center, radius]))
        with urlopen(endpoint + "?" + urlencode(fields), timeout=55) as reply:
            payload = reply.read(15_000_001)
        if not payload.startswith(b"SIMPLE  =") or len(payload) > 15_000_000 or len(payload) % 2880:
            raise ValueError(f"Expected bounded FITS: {sid}/{product}")
        name = f"controllo-{ordinal}-visita-{visit}.fits"
        with (work/name).open("xb") as file:
            file.write(payload)
        print(f"Cutout control {ordinal}, visit {visit}: {len(payload)} bytes", flush=True)
        return dict(name=name, product=product, sourceId=sid, center=center,
                    circle=fields["CIRCLE"], g=control["g"], bytes=len(payload),
                    sha256=sha256(payload).hexdigest())

    tasks = [(i, source, j, product) for i, source in enumerate(controls, 1)
             for j, product in enumerate(inputs["products"], 1)]
    with ThreadPoolExecutor(max_workers=3) as pool:
        records = list(pool.map(acquire, tasks))
    manifest = dict(schema="BKL046_NGC1850_MUSE_CONTROL_SPECTRAL_CUTOUTS_V1",
                    selectionSha256=pin, endpoint=endpoint, bandMeters=band, cutouts=records)
    with (work/"acquisizione.json").open("x", encoding="utf-8", newline="\n") as out:
        print(json.dumps(manifest, indent=2, sort_keys=True), file=out)


if __name__ == "__main__":
    main()
