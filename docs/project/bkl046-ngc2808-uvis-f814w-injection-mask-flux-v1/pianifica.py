from collections import Counter, defaultdict
from contextlib import ExitStack
from hashlib import file_digest
from itertools import product
import json
from pathlib import Path
from runpy import run_path
import sys

base = Path(__file__).resolve().parent
replay = Path(r"O:\BKL046-NGC2808-F814W-UVIS-dq256-v1")
storage = Path(r"O:\BKL046-NGC2808-F814W-UVIS-v1\flc")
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
        if row["durationClass"] != "long":
            continue
        assert row["seconds"] == {"ib4605ghq":1210,"ib4605gnq":1195}[root]
        image = stack.enter_context(fits.open(pinned(storage / row["file"], row["sha256"]), memmap=False))
        for ext in (1, 2):
            sci = image["SCI", ext]
            leaf = f"{root}_sci{ext}_crmask.fits"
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

from hashlib import sha256

def main():
    inputs = json.loads(pinned(base/"inputs.json","86807cfb20762c833c6e4f3003ddf3d0f2a8d57d06dc99227803eda1528b768f").read_bytes())
    receipt = json.loads(pinned(replay/"esito-guest.json","4a555ffee0282bdec4cb781941117d5d2f48139afa86d6c1eb8f5db9827df239").read_bytes())
    footprints = Path(r"O:\BKL046-Omega-veto-iniezioni-v1\protocollo.json")
    previous = json.loads(pinned(footprints,"598a19a4fddad388b54fa787e06a14f02aaa9d1e9d9a3ac42dd622a23d3bd148").read_bytes().decode("utf-8-sig"))
    positions, counts = [], {}
    with ExitStack() as stack:
        frames = load(stack,inputs,receipt["manifest"])
        for ext in (1,2):
            coverage=Counter()
            positions.extend(row for row, _, _ in bases(frames,("ib4605ghq",ext),coverage))
            assert coverage["grid"]==sum(coverage[key] for key in ("originalIneligible","nonUniquePeer","peerIneligible","nearest"))
            counts[ext]=dict(coverage)
    positions.sort(key=lambda row:sha256(f"ngc2808-heldout-injection-01/{row['extension']}/{row['xy']}".encode()).digest())
    conditions=list(product(sorted(previous["footprints"]),previous["amplitudesInOriginalCentralERR"],("transient","persistent")))
    assert len(conditions)==32 and 64<=len(positions)<=128
    plan=[]
    occupied=set()
    for index,row in enumerate(positions):
        shape,amplitude,label=conditions[index%len(conditions)]
        assert row["frame"]=="ib4605ghq" and row["peer"]=="ib4605gnq"
        for root,ext,(x,y) in ((row["frame"],row["extension"],row["xy"]),(row["peer"],row["peerExtension"],row["peerXY"])):
            patch={(root,ext,x+dx,y+dy) for dx,dy in product(range(-2,3),repeat=2)}
            assert not occupied.intersection(patch)
            occupied.update(patch)
        plan.append(dict(row,id=index, label=label, footprint=shape, amplitude=amplitude,peerScale=1195/1210,samples=previous["footprints"][shape]))
    for leaf,value in (("iniezioni.json",plan),("griglia.json",counts)):
        with (base/leaf).open("x",encoding="utf8",newline="\n") as stream:
            stream.write(json.dumps(value,sort_keys=True,separators=(",",":"))+"\n")
    print(json.dumps(dict(positions=len(plan),coverage=counts)))

if __name__=="__main__":
    main()