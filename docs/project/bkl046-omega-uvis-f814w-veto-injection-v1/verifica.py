from collections import Counter, defaultdict
from contextlib import ExitStack
from hashlib import file_digest
from itertools import product
import json
from pathlib import Path
from runpy import run_path
import sys

base = Path(__file__).resolve().parent
replay = Path(r"O:\BKL046-UVIS-F814W-omega-dq256-wcs-v2")
storage = Path(r"O:\BKL046-UVIS-F814W-omega-WCS-FITS-v1\registered")
lib = run_path(str(replay / "controlli-indipendenti.py"))
np, fits, WCS = (lib[key] for key in ("np", "fits", "WCS"))

def digest(path):
    with path.open("rb") as handle:
        return file_digest(handle, "sha256").hexdigest()

def pinned(path, pin):
    assert digest(path) == pin, path
    return path

def load(stack, inputs, manifest):
    frames = {}
    for root, row in inputs["frames"].items():
        assert row["seconds"] == 697
        image = stack.enter_context(fits.open(pinned(storage / row["file"], row["sha256"]), memmap=False))
        for ext in (1, 2):
            sci = image["SCI", ext]
            leaf = f"candidate-{root}_sci{ext}_crmask.fits"
            mask = stack.enter_context(fits.open(pinned(replay / "export" / leaf, manifest[leaf]), memmap=False))[0].data
            dq = np.asarray(image["DQ", ext].data, dtype=np.uint16)
            assert sci.shape == mask.shape == dq.shape
            frames[root, ext] = dict(sci=sci.data, err=image["ERR", ext].data, dq=dq, mask=mask,
                                     wcs=WCS(sci.header, fobj=image))
    assert len(frames) == 4
    return frames

def patch(scene, x, y):
    return np.asarray(scene[y-1:y+2, x-1:x+2], dtype=float)

def clean(frame, x, y):
    flag = int(frame["dq"][y, x])
    mask = int(frame["mask"][y, x])
    assert mask in (0, 1)
    return (flag & 0xEFFF) in (0, 64) and mask == 1

def safe_patch(frame, x, y):
    flags = patch(frame["dq"], x, y).astype(np.uint16)
    return not np.any(flags & (256 | 2048)) and np.isfinite(patch(frame["sci"], x, y)).all()

def bases(frames, key, counts):
    root, ext = key
    current = frames[key]
    peer, = {item[0] for item in frames if item[0] != root}
    h, w = current["sci"].shape
    coordinates = list(product(np.linspace(64, w - 65, 8, dtype=int), np.linspace(64, h - 65, 8, dtype=int)))
    sky = current["wcs"].all_pix2world(coordinates, 0)
    projections = {i: frames[peer, i]["wcs"].all_world2pix(sky, 0, quiet=True) for i in (1, 2)}
    for index, (x, y) in enumerate(coordinates):
        x, y = int(x), int(y)
        counts["grid"] += 1
        sigma = float(current["err"][y, x])
        if not clean(current, x, y) or (int(current["dq"][y, x]) & 4096) or not safe_patch(current, x, y) or not np.isfinite(sigma) or sigma <= 0:
            counts["originalIneligible"] += 1
            continue
        matched = []
        for i, projection in projections.items():
            position = projection[index]
            h1, w1 = frames[peer, i]["sci"].shape
            if np.isfinite(position).all() and 4 <= position[0] < w1 - 5 and 4 <= position[1] < h1 - 5:
                matched.append((i, position))
        if len(matched) != 1:
            counts["nonUniquePeer"] += 1
            continue
        peer_ext, position = matched[0]
        other = frames[peer, peer_ext]
        nx, ny = map(int, np.rint(position))
        x0, y0 = map(int, np.floor(position))
        if not clean(other, nx, ny) or not safe_patch(other, nx, ny):
            counts["peerIneligible"] += 1
            continue
        four = all(clean(other, px, py) for px, py in product(range(x0, x0+2), range(y0, y0+2)))
        counts.update(nearest=1, four=int(four))
        yield dict(frame=root, extension=ext, xy=[x, y], peer=peer, peerExtension=peer_ext,
                   peerXY=[nx, ny], four=four, sigma=sigma), patch(current["sci"], x, y), patch(other["sci"], nx, ny)

def excess(samples):
    adjacent = np.delete(samples.ravel(), 4)
    center = samples[1, 1]
    return float(center - np.median(adjacent)), bool(center >= adjacent.max())

def run(protocol, frames):
    records, summary, grid = [], defaultdict(Counter), {}
    for key in sorted(frames):
        coverage = Counter()
        grid[f"{key[0]}/SCI{key[1]}"] = coverage
        for identity, original, peer in bases(frames, key, coverage):
            baseline_peer, _ = excess(peer)
            cases = []
            for name, footprint in protocol["footprints"].items():
                for amplitude in protocol["amplitudesInOriginalCentralERR"]:
                    injection = np.zeros((3, 3))
                    for dx, dy, factor in footprint:
                        injection[dy+1, dx+1] = identity["sigma"] * amplitude * factor
                    central, peak = excess(original + injection)
                    for label in ("transient", "persistent"):
                        peer_excess = baseline_peer if label == "transient" else excess(peer + injection)[0]
                        excursion = central >= 20 * identity["sigma"]
                        quarter = peer_excess < central / 4
                        keep = peak and excursion and quarter
                        group = summary[f"{label}/{name}/{amplitude}"]
                        group.update(nearestNominated=1, fourNominated=int(identity["four"]),
                                     nearestReadmitted=int(not keep), fourReadmitted=int(identity["four"] and not keep),
                                     retained=int(keep))
                        cases.append(dict(label=label, footprint=name, amplitude=amplitude, peak=peak,
                                          aboveThreshold=excursion, quarter=quarter, keptVeto=keep))
            records.append(dict(identity, cases=cases))
        assert coverage["grid"] == sum(coverage[k] for k in ("originalIneligible", "nonUniquePeer", "peerIneligible", "nearest"))
    return dict(grid=grid, summary=summary, positions=records, calibratedEndToEnd=False,
                updatedImages=False, scientificClosures=0)

def emit(path, content):
    raw = (json.dumps(content, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode()
    if sys.argv[1:]:
        assert path.read_bytes() == raw, path
    else:
        with path.open("xb") as handle:
            handle.write(raw)

def main():
    assert sys.argv[1:] in ([], ["--verify"])
    pin = (base / "protocollo.sha256").read_text().strip()
    protocol = json.loads(pinned(base / "protocollo.json", pin).read_bytes().decode("utf-8-sig"))
    inputs = json.loads(pinned(replay / "inputs.json", protocol["inputsSha256"]).read_bytes())
    receipt = json.loads(pinned(replay / "esito-guest.json", protocol["maskReceiptSha256"]).read_bytes())
    assert receipt["linuxGuestVerifiedRegisteredWcs"]
    with ExitStack() as stack:
        result = run(protocol, load(stack, inputs, receipt["manifest"]))
    assert len(result["summary"]) == 32
    result["protocolSha256"] = pin
    emit(base / "riscontro.json", result)
    summary = {key: value for key, value in result.items() if key != "positions"}
    summary["fullResultSha256"] = digest(base / "riscontro.json")
    emit(base / "sintesi.json", summary)
    print(json.dumps(result["grid"]))

if __name__ == "__main__":
    main()
