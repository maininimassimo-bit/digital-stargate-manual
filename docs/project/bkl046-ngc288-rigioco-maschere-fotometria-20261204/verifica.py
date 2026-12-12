"""Join the frozen short-reference photometry to exported AstroDrizzle CR masks."""
from collections import Counter
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from types import SimpleNamespace
import json
import runpy
import sys

GUEST_SHA = "9ac98d361348d8c79a38d003f7c1e9301fb2598fd02256adc6f7fbefed11eaea"
CAL_SHA = "3f77ec9027a97fb3fffb963ee4a326a2b2ee42f75d31da60ee2d77a6118c02a2"
DET_SHA = "2755fb95facf375526a5e8b820a7053d4edc9dd5d7da302841bf1c888fcda0f0"
BASE_PINS = {
    "riscontro.json": "82e488369e50dd2aa8779cea7ed613c95de5b1bbd52d63e874df044a744724e8",
    "protocollo.json": "8d8a972dc04031f60ff720b13320184ed494f2182433f99cf9561ffba04f1823",
    "manifest.json": "ecc76844d429afd960ec909556694a6774aee52efa5b2edd9eb3008b6c151e4a",
    "verifica.py": "63dae9108be8f1a7bc81623b1f4602fe678a504275042e222c84832ebb867717",
}


def checked(path, digest, size=None):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest or (size is not None and len(raw) != size):
        raise ValueError(f"Unverified input: {path}")
    return raw


def mask_data(path, pin, fits, np):
    with fits.open(BytesIO(checked(path, pin["sha256"], pin["bytes"]))) as h:
        if len(h) != 1 or h[0].shape != (2048, 4096) or h[0].data.dtype != np.uint8:
            raise ValueError(f"Unsupported replay mask: {path}")
        data = h[0].data
        if data.max() > 1:
            raise ValueError(f"Non-binary replay mask: {path}")
        return data == 0


def run(base, originals, drizzle, calacs, detector, dependencies):
    sys.path.insert(0, str(dependencies))
    from astropy.io import fits
    import numpy as np

    baselines = {name: checked(base / name, digest) for name, digest in BASE_PINS.items()}
    manifest = json.loads(baselines["manifest.json"])
    before = json.loads(baselines["riscontro.json"])
    cfg = json.loads(baselines["protocollo.json"])
    guest = json.loads(checked(drizzle / "esito-guest.json", GUEST_SHA))
    cal = json.loads(checked(calacs, CAL_SHA))
    whole = json.loads(checked(detector, DET_SHA))
    checked(base / "fotometria.json", cfg["pins"]["fotometria.json"])
    photometry = runpy.run_path(str(base / "verifica.py"))
    truth = photometry["references"](cfg)
    pam = {}
    for chip in (1, 2):
        name = f"wfc{chip}_newpam.fits"
        pam[chip] = fits.getdata(BytesIO(checked(base / name, cfg["pins"][name])))
    standalone = {(x["root"], x["source"]): x for x in cal["cases"]}
    counts_before = {(x["exposure"], x["chip"]): x["dq4096Original"] for x in whole["chips"]}
    if guest["guestExit"] != 0 or len(manifest) != 8 or len(standalone) != 64:
        raise ValueError("Unexpected source coverage")

    records, chip_records = [], []
    for metadata, source in zip(manifest, before["exposures"], strict=True):
        rid = metadata["root"]
        if rid != source["root"] or not rid.startswith(("j9l9ab", "j9l9ad")):
            raise ValueError("Unexpected exposures")
        visit = rid[:6] + "010"
        visit_dir = f"result/{visit}"
        relative = f"{visit_dir}/esito-replay.json"
        pin = guest["files"][relative]
        receipt = json.loads(checked(drizzle / "export" / relative, pin["sha256"], pin["bytes"]))
        if guest["visits"][visit]["exit"] != 0 or receipt["association"] != visit:
            raise ValueError(f"Replay failed: {visit}")
        paired = receipt["files"][f"{rid}_flc.fits"]["chips"]
        match = {row["chip"]: row["replayed"] for row in paired}
        raw = checked(originals / metadata["name"], metadata["sha256"], metadata["size"])
        with fits.open(BytesIO(raw), memmap=False) as hdus:
            chips = [hdu for hdu in hdus if hdu.name == "SCI"]
            if {q.header["CCDCHIP"] for q in chips} != {1, 2}:
                raise ValueError(f"Unsupported chips: {rid}")
            for science in chips:
                chip = science.header["CCDCHIP"]
                original = np.asarray(hdus["DQ", science.ver].data, dtype=np.uint16)
                relative = f"{visit_dir}/{rid}_sci{science.ver}_crmask.fits"
                pin = guest["files"][relative]
                flags = mask_data(drizzle / "export" / relative, pin, fits, np)
                before_mask = (original & 4096) != 0
                n_before = int(before_mask.sum())
                n_flags = int(flags.sum())
                overlap = int(np.count_nonzero(before_mask & flags))
                if n_before != counts_before[rid, chip] or n_flags != match[chip]:
                    raise ValueError(f"Mask mapping mismatch: {rid}/{chip}")
                chip_records.append(dict(exposure=rid, chip=chip, extver=science.ver,
                    maskSha256=pin["sha256"], archivedFLT=n_before, replayMask=n_flags, shared=overlap))
                cleared = original & np.uint16(65535 ^ 4096)
                replay = cleared | (flags.astype(np.uint16) * 4096)
                for target, prior in sorted(source["results"].items()):
                    if prior.get("chip") != chip:
                        continue
                    args = prior["projectedXY"], prior["nearestBrightNeighborPx"], truth[target], cfg
                    original_run, replay_run, bare = (
                        photometry["measure"](science, SimpleNamespace(section=mask), pam[chip], *args)
                        for mask in (original, replay, cleared)
                    )
                    expected_cal = standalone[rid, target]["measurement"]
                    if original_run != {k: v for k, v in prior.items() if k != "chip"} or bare != expected_cal:
                        raise ValueError(f"Unable to reproduce the pinned photometry: {rid}/{target}")
                    records.append({"exposure": rid, "source": target, "chip": chip,
                        "original": original_run, "replay": replay_run, "without4096": bare})
    if len(records) != 64 or len(chip_records) != 16:
        raise ValueError("Incomplete paired comparisons")
    scores = {}
    for variant in ("original", "replay", "without4096"):
        rows = [r[variant] for r in records]
        scores[variant] = dict(status=Counter(r["status"] for r in rows),
            withinTolerance=sum(r.get("withinFivePctBothBackgrounds", False) for r in rows))
    return dict(schema="BKL046_NGC288_DRIZZLE_MASK_APERTURES_V1",
        basePins=BASE_PINS, drizzleGuestSha256=GUEST_SHA, standaloneCalacsSha256=CAL_SHA,
        detectorComparisonSha256=DET_SHA, records=records, chips=chip_records, scores=scores,
        exactReplayPhotometry=sum(r["original"] == r["replay"] for r in records),
        nativePixInsightRuns=0, scientificClosures=0)


if __name__ == "__main__":
    report = run(*(Path(arg) for arg in sys.argv[1:7]))
    out = Path(sys.argv[7])
    with out.open("x", encoding="utf-8", newline="\n") as f:
        print(json.dumps(report, indent=2, sort_keys=True, allow_nan=False), file=f)
    aggregate = {k: sum(q[k] for q in report["chips"]) for k in ("archivedFLT", "replayMask", "shared")}
    print(json.dumps(dict(scores=report["scores"], masks=aggregate,
                          exactReplayPhotometry=report["exactReplayPhotometry"]), sort_keys=True))
