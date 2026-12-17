from collections import Counter
from contextlib import ExitStack
from hashlib import file_digest
from itertools import product
import json
from pathlib import Path
from runpy import run_path
import sys

base = Path(__file__).resolve().parent
data = Path(r"O:\BKL046-UVIS-F814W-omega-dq256-wcs-v2")
source = Path(r"O:\BKL046-UVIS-F814W-omega-WCS-FITS-v1")
prior = run_path(str(data / "controlli-indipendenti.py"))
np, fits, WCS = (prior[k] for k in ("np", "fits", "WCS"))

def digest(path):
    with path.open("rb") as handle:
        return file_digest(handle, "sha256").hexdigest()

def pinned(path, pin):
    assert digest(path) == pin, path
    return path

def read(path):
    return json.loads(path.read_bytes().decode("utf-8-sig"))

def load_frames(stack, inputs, manifest):
    frames = {}
    for name, row in inputs["frames"].items():
        if row["durationClass"] != "long":
            continue
        path = pinned(source / "registered" / row["file"], row["sha256"])
        assert path.stat().st_size == row["bytes"]
        image = stack.enter_context(fits.open(path, memmap=False))
        for extension in (1, 2):
            leaf = f"{name}_sci{extension}_crmask.fits"
            path = pinned(data / "export" / ("candidate-" + leaf), manifest["candidate-" + leaf])
            mask = stack.enter_context(fits.open(path, memmap=False))[0].data
            sci = image["SCI", extension]
            dq = np.asarray(image["DQ", extension].data, dtype=np.uint16)
            assert dq.shape == mask.shape == sci.shape
            old_name = "control-" + leaf
            old = stack.enter_context(fits.open(pinned(data / "export" / old_name, manifest[old_name]), memmap=False))[0].data
            assert old.shape == mask.shape and sci.header["WCSNAME"] == "BKL046-FPR-AFFINE-01"
            frames[name, extension] = (dq, mask, WCS(sci.header, fobj=image), old, sci.data)
    assert len(frames) == 4
    return frames

def count_group(frames, name, group):
    root, extension = name.split("/SCI")
    dq, mask, mapping, old, _ = frames[root, int(extension)]
    events = group["events"]
    world = mapping.all_pix2world([[event["x"], event["y"]] for event in events], 0)
    peer = group["peerRoot"]
    projected = {ext: frames[peer, ext][2].all_world2pix(world, 0, quiet=True) for ext in (1, 2)}
    counts = Counter(total=len(events))
    details = []
    for index, event in enumerate(events):
        x, y = event["x"], event["y"]
        current_flag = int(dq[y, x])
        candidate = int(mask[y, x])
        control = int(old[y, x])
        assert candidate in (0, 1) and control in (0, 1)
        counts[("retain" if control else "reject") + "To" + ("Retain" if candidate else "Reject")] += 1
        eligible = candidate == 0 and current_flag in (0, 64)
        counts["eligible"] += int(eligible)
        covered = []
        for ext, coordinates in projected.items():
            xy = coordinates[index]
            h, w = frames[peer, ext][1].shape
            if np.isfinite(xy).all() and 4 <= xy[0] < w - 5 and 4 <= xy[1] < h - 5:
                covered.append((ext, xy))
        if len(covered) != 1:
            counts["eligibleNoUniquePeer"] += int(eligible)
            details.append(dict(xy=[x, y], currentArchivedDQ=current_flag, candidateMask=candidate,
                                controlMask=control, eligible=eligible, peerCoverage=len(covered)))
            continue
        peer_ext, xy = covered[0]
        pdq, pmask, _, _, scene = frames[peer, peer_ext]
        nx, ny = map(int, np.rint(xy))
        x0, y0 = map(int, np.floor(xy))
        patch = scene[ny-1:ny+2, nx-1:nx+2].reshape(-1)
        peer_excess = float(patch[4] - np.median(np.delete(patch, 4))) if np.isfinite(patch).all() else None
        still_transient_like = peer_excess is not None and peer_excess < event["excess"] / 4
        counts["eligibleReconfirmedQuarterExcess"] += int(eligible and still_transient_like)
        samples = [(px, py, int(pdq[py, px]), int(pmask[py, px]))
                   for px, py in product(range(x0, x0 + 2), range(y0, y0 + 2))]
        nearest, = [sample for sample in samples if sample[:2] == (nx, ny)]
        def usable(sample):
            assert sample[3] in (0, 1)
            return sample[2] & 0xEFFF in (0, 64) and sample[3] == 1
        near = eligible and usable(nearest)
        four = eligible and all(map(usable, samples))
        counts.update(nearest=int(near), allFour=int(four), nearestQuarterExcess=int(near and still_transient_like), allFourQuarterExcess=int(four and still_transient_like))
        details.append(dict(xy=[x, y], currentArchivedDQ=current_flag, peerExt=peer_ext, candidateMask=candidate, controlMask=control, eligible=eligible,
                            peerSamples=samples, nearestXY=[nx, ny], peerExcess=peer_excess, quarterExcessReconfirmed=still_transient_like,
                            nearestReadmitted=near, allFourReadmitted=four))
    assert counts["allFour"] <= counts["nearest"] <= counts["eligible"] <= counts["total"]
    return dict(counts=counts, events=details)

def main():
    assert sys.argv[1:] in ([], ["--verify"])
    path = pinned(base / "protocollo.json", "230856b531e287b733627f63a913da84ebe9ad7c3dead392e98db20af832f501")
    protocol = read(path)
    selection = read(pinned(data / "controlli-indipendenti.json", protocol["selectionSha256"]))
    inputs = read(pinned(data / "inputs.json", protocol["inputsSha256"]))
    manifest = read(pinned(data / "esito-guest.json", protocol["maskReceiptSha256"]))["manifest"]
    baseline = read(pinned(data / "riscontro-controlli-indipendenti.json", protocol["contingencySha256"]))
    assert selection["classificationUsesMasks"] is False and baseline["labelledGroundTruth"] is False
    assert baseline["selectionSha256"] == protocol["selectionSha256"]
    assert sum(baseline["contingency"].values()) == 1024
    assert len(selection["selected"]) == 4
    with ExitStack() as stack:
        frames = load_frames(stack, inputs, manifest)
        groups = {name: count_group(frames, name, group) for name, group in selection["selected"].items()}
    total = sum((Counter(group["counts"]) for group in groups.values()), Counter())
    assert total["total"] == 1024
    assert all(total[key] == value for key, value in baseline["contingency"].items())
    for name, prior_group in baseline["results"].items():
        assert all(groups[name]["counts"][key] == value for key, value in prior_group["tallies"].items())
    result = dict(protocolSha256=digest(path), totals=total, groups=groups, labelledGroundTruth=False,
                  modifiedMasks=False, nativeExecutions=0, scientificClosures=0)
    raw = (json.dumps(result, sort_keys=True, separators=(",", ":")) + "\n").encode()
    destination = base / "riscontro.json"
    if sys.argv[1:]:
        assert destination.read_bytes() == raw
    else:
        with destination.open("xb") as handle:
            handle.write(raw)
    print(json.dumps(total))

if __name__ == "__main__":
    main()
