"""Run a paired three-region bit-4096 ablation on the frozen NGC 288 sample."""
from collections import Counter
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from types import SimpleNamespace
import json
import runpy
import sys

PAIR_SHA = "43bd1fc6fc8abc49d12163bb4d2525bdb6dda463058ec3d7ad00ad7c067b1d74"
BASE_PINS = {
    "protocollo.json": "8d8a972dc04031f60ff720b13320184ed494f2182433f99cf9561ffba04f1823",
    "manifest.json": "ecc76844d429afd960ec909556694a6774aee52efa5b2edd9eb3008b6c151e4a",
    "verifica.py": "63dae9108be8f1a7bc81623b1f4602fe678a504275042e222c84832ebb867717",
}
REGIONS = ("core", "apertureOutsideCore", "skyAnnuliUnion")


def checked(path, expected, size=None):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected or (size is not None and len(raw) != size):
        raise ValueError(f"Unverified input: {path}")
    return raw


class ApertureMask:
    def __init__(self, pixel, dq, remove, cap, np):
        self.pixel = pixel
        self.dq = dq
        self.remove = remove
        self.cap = cap
        self.np = np

    def __getitem__(self, key):
        x, y = self.pixel
        cap = self.cap
        expected = (slice(y-cap, y+cap+1), slice(x-cap, x+cap+1))
        if key != expected:
            raise ValueError("Unexpected photometry cutout")
        return self.np.where(self.remove, self.dq[key] & 61439, self.dq[key])


def run(base, originals, pair, dependencies):
    sys.path.insert(0, str(dependencies))
    from astropy.io import fits
    import numpy as np

    pinned = {name: checked(base / name, digest) for name, digest in BASE_PINS.items()}
    manifest = json.loads(pinned["manifest.json"])
    cfg = json.loads(pinned["protocollo.json"])
    pair = json.loads(checked(pair, PAIR_SHA))
    photometry = runpy.run_path(str(base / "verifica.py"))
    checked(base / "fotometria.json", cfg["pins"]["fotometria.json"])
    truth = photometry["references"](cfg)
    pam = {}
    for chip in (1, 2):
        name = f"wfc{chip}_newpam.fits"
        pam[chip] = fits.getdata(BytesIO(checked(base / name, cfg["pins"][name])))
    cap = cfg["stampRadius"]
    distance = np.hypot(*np.mgrid[-cap:cap+1, -cap:cap+1])
    core = distance <= cfg["coreRadius"]
    aperture = distance <= cfg["radius"]
    sky = np.logical_or.reduce([(distance >= lo) & (distance <= hi) for lo, hi in cfg["skyAnnuli"]])
    if np.any(sky & aperture) or not np.all(~core | aperture):
        raise ValueError("Unexpected overlap between controlled zones")
    region_masks = (core, aperture & ~core, sky)
    choices = {bitset: np.logical_or.reduce(
        [mask if bitset & 1 << idx else np.zeros_like(core)
         for idx, mask in enumerate(region_masks)])
        for bitset in range(8)}

    samples = []
    for exposure in manifest:
        root = exposure["root"]
        rows = [r for r in pair["records"] if r["exposure"] == root]
        if len(rows) != len(truth):
            raise ValueError(f"Incomplete source sample: {root}")
        data = checked(originals / exposure["name"], exposure["sha256"], exposure["size"])
        with fits.open(BytesIO(data), memmap=False) as hdus:
            for chip in (1, 2):
                science, = (h for h in hdus if h.name == "SCI" and h.header["CCDCHIP"] == chip)
                dq = np.asarray(hdus["DQ", science.ver].data, dtype=np.uint16)
                for row in (r for r in rows if r["chip"] == chip):
                    prior = row["original"]
                    xy = prior["projectedXY"]
                    center = tuple(int(round(v)) for v in xy)
                    args = xy, prior["nearestBrightNeighborPx"], truth[row["source"]], cfg
                    results = {}
                    for bits, mask in choices.items():
                        section = ApertureMask(center, dq, mask, cap, np)
                        result = photometry["measure"](science, SimpleNamespace(section=section), pam[chip], *args)
                        if bits in (0, 7) and result != (prior if bits == 0 else row["without4096"]):
                            raise ValueError(f"Pinned photometry differs at {root}/{row['source']}/{bits}")
                        results[bits] = dict(status=result["status"],
                            withinTolerance=result.get("withinFivePctBothBackgrounds", False),
                            rates=[m["rate"] for m in result.get("measurements", [])])
                    samples.append(dict(exposure=root, source=row["source"], chip=chip, results=results))
    if len(samples) != 64:
        raise ValueError("Incomplete paired sample")
    baseline = [i for i, row in enumerate(samples) if row["results"][0]["status"] == "MEASURED"]
    totals = []
    for bits in choices:
        states = [s["results"][bits] for s in samples]
        differences = [
            100 * abs(new / old - 1)
            for i in baseline
            for new, old in zip(states[i]["rates"], samples[i]["results"][0]["rates"])
        ]
        totals.append(dict(bitset=bits, zones=[k for i, k in enumerate(REGIONS) if bits & 1 << i],
            status=Counter(x["status"] for x in states),
            withinTolerance=sum(x["withinTolerance"] for x in states),
            recovered=sum(s["results"][0]["status"] != "MEASURED" and x["status"] == "MEASURED"
                          for s, x in zip(samples, states, strict=True)),
            pairedMaxAbsFluxPct=max(differences, default=None), pairedFluxComparisons=len(differences)))
    return dict(schema="BKL046_NGC288_DQ4096_REGIONAL_ABLATION_V1", pairSha256=PAIR_SHA,
        basePins=BASE_PINS, observations=samples, variants=totals,
        nativePixInsightRuns=0, scientificClosures=0)


if __name__ == "__main__":
    report = run(*(Path(x) for x in sys.argv[1:5]))
    with Path(sys.argv[5]).open("x", encoding="utf-8", newline="\n") as out:
        print(json.dumps(report, indent=2, sort_keys=True, allow_nan=False), file=out)
    print(json.dumps(report["variants"], sort_keys=True))
