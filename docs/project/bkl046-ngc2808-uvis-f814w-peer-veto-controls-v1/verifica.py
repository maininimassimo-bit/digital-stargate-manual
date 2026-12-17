from collections import Counter
from contextlib import ExitStack
from hashlib import file_digest
from itertools import product
import json
from pathlib import Path
from runpy import run_path
import sys

base = Path(__file__).resolve().parent
data = Path(r"O:\BKL046-NGC2808-F814W-UVIS-dq256-v1")
source = Path(r"O:\BKL046-NGC2808-F814W-UVIS-v1")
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
        path = pinned(source / "flc" / row["file"], row["sha256"])
        assert path.stat().st_size == row["bytes"]
        image = stack.enter_context(fits.open(path, memmap=False))
        for extension in (1, 2):
            leaf = f"{name}_sci{extension}_crmask.fits"
            path = pinned(data / "export" / leaf, manifest[leaf])
            mask = stack.enter_context(fits.open(path, memmap=False))[0].data
            sci = image["SCI", extension]
            dq = np.asarray(image["DQ", extension].data, dtype=np.uint16)
            assert dq.shape == mask.shape == sci.shape
            frames[name, extension] = (dq, mask, WCS(sci.header, fobj=image))
    assert len(frames) == 4
    return frames

def count_group(frames, name, group):
    root, extension = name.split("/SCI")
    dq, mask, mapping = frames[root, int(extension)]
    events = group["events"]
    world = mapping.all_pix2world([[event["x"], event["y"]] for event in events], 0)
    peer = group["peerRoot"]
    projected = {ext: frames[peer, ext][2].all_world2pix(world, 0, quiet=True) for ext in (1, 2)}
    counts = Counter(total=len(events))
    details = []
    for index, event in enumerate(events):
        x, y = event["x"], event["y"]
        current_flag = int(dq[y, x])
        assert int(mask[y, x]) == 0
        peer_ext = event["peer"]["ext"]
        pdq, pmask, _ = frames[peer, peer_ext]
        xy = projected[peer_ext][index]
        assert np.isfinite(xy).all() and np.max(np.abs(xy - event["peer"]["continuousXY"])) < 1e-3
        nx, ny = map(int, np.rint(xy))
        assert [nx, ny] == [event["peer"]["x"], event["peer"]["y"]]
        x0, y0 = map(int, np.floor(event["peer"]["continuousXY"]))
        assert (x0, y0) == tuple(map(int, np.floor(xy)))
        h, w = pmask.shape
        assert 4 <= x0 < w - 5 and 4 <= y0 < h - 5
        samples = [(px, py, int(pdq[py, px]), int(pmask[py, px]))
                   for px, py in product(range(x0, x0 + 2), range(y0, y0 + 2))]
        nearest, = [sample for sample in samples if sample[:2] == (nx, ny)]
        def usable(sample):
            assert sample[3] in (0, 1)
            return sample[2] & 0xEFFF in (0, 64) and sample[3] == 1
        eligible = current_flag in (0, 64)
        near = eligible and usable(nearest)
        four = eligible and all(map(usable, samples))
        counts.update(eligible=int(eligible), nearest=int(near), allFour=int(four))
        details.append(dict(xy=[x, y], currentArchivedDQ=current_flag, peerExt=peer_ext,
                            peerSamples=samples, nearestXY=[nx, ny],
                            nearestReadmitted=near, allFourReadmitted=four))
    assert counts["allFour"] <= counts["nearest"] <= counts["eligible"] <= counts["total"]
    return dict(counts=counts, events=details)

def main():
    assert sys.argv[1:] in ([], ["--verify"])
    path = pinned(base / "protocollo.json", "c0c6c4e1ddf7f1f781059d7af0a24f51fa3b744a0d561ba69ea426571ebee239")
    protocol = read(path)
    selection = read(pinned(data / "controlli-indipendenti.json", protocol["selectionSha256"]))
    inputs = read(pinned(data / "inputs.json", protocol["inputsSha256"]))
    manifest = read(pinned(data / "esito-guest.json", protocol["maskReceiptSha256"]))["manifest"]
    baseline = read(pinned(data / "riscontro-controlli-indipendenti.json", protocol["contingencySha256"]))
    assert selection["classificationUsesMasks"] is False and baseline["labelledGroundTruth"] is False
    assert baseline["selectionSha256"] == protocol["selectionSha256"]
    assert baseline["contingency"] == dict(rejectToReject=1024)
    assert len(selection["selected"]) == 4
    with ExitStack() as stack:
        frames = load_frames(stack, inputs, manifest)
        groups = {name: count_group(frames, name, group) for name, group in selection["selected"].items()}
    total = sum((Counter(group["counts"]) for group in groups.values()), Counter())
    assert total["total"] == 1024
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
