from collections import defaultdict, Counter
from contextlib import ExitStack
from hashlib import file_digest
from itertools import product
import json
from pathlib import Path, PurePosixPath
from runpy import run_path
from shutil import copyfileobj
import sys
import tarfile

base = Path(__file__).resolve().parent
reference = Path(r"O:\BKL046-NGC2808-F814W-UVIS-dq256-v1")
registered = Path(r"O:\BKL046-NGC2808-F814W-UVIS-v1\flc")
runtime = Path(r"O:\BKL046-NGC288-drizzle-replay-v1")
lib = run_path(str(reference / "controlli-indipendenti.py"))
fits, np, WCS = (lib[k] for k in ("fits", "np", "WCS"))

def digest(path):
    with path.open("rb") as handle:
        return file_digest(handle, "sha256").hexdigest()

def json_read(path):
    return json.loads(path.read_bytes())

def recover(out, expected, verify):
    out.mkdir(exist_ok=True)
    found = set()
    with tarfile.open(base / "uvis-mask-result.raw", "r:") as source:
        for member in source:
            parts = PurePosixPath(member.name).parts
            if member.isdir() and parts == ("result",):
                continue
            assert member.isfile() and len(parts) == 2 and parts[0] == "result"
            leaf = parts[1]
            assert leaf in expected and leaf not in found and 0 < member.size < 24*1024*1024
            found.add(leaf)
            path = out / leaf
            with source.extractfile(member) as handle:
                if verify:
                    assert handle.read() == path.read_bytes()
                else:
                    with path.open("xb") as target:
                        copyfileobj(handle, target)
            assert path.stat().st_size == member.size
    assert found == expected

def patch(frame, xy):
    x, y = xy
    current = np.array(frame["scene"][y-1:y+2, x-1:x+2], dtype=float)
    assert current.shape == (3,3) and np.isfinite(current).all()
    return current

def peak(scene):
    neighbors = np.delete(scene.ravel(), 4)
    return float(scene[1,1] - np.median(neighbors)), bool(scene[1,1] >= neighbors.max())

def baseline_and_injected(stack, out, inputs, guest, baseline):
    frames = {}
    for root, row in inputs["frames"].items():
        if row["durationClass"]!="long":
            continue
        path = registered / row["file"]
        assert digest(path) == row["sha256"]
        assert all(value["otherBitsChanged"] == 0 for value in guest["dq"][path.name].values())
        image = stack.enter_context(fits.open(path, memmap=False))
        for ext in (1,2):
            sci = image["SCI", ext]
            leaf = f"{root}_sci{ext}_crmask.fits"
            old, new = reference / "export" / leaf, out / ("injected-" + leaf)
            assert digest(old) == baseline["maskSha256"][leaf] and digest(new) == guest["maskSha256"][leaf]
            masks = [stack.enter_context(fits.open(p, memmap=False))[0].data for p in (old,new)]
            assert all(mask.shape == sci.shape and set(np.unique(mask)) == {0,1} for mask in masks)
            frames[root,ext] = dict(scene=sci.data,dq=image["DQ",ext].data,
                                    old=masks[0],new=masks[1],wcs=WCS(sci.header,fobj=image))
    return frames

def insert_checked(scene, row, applied, root, ext, xy):
    assert (applied["root"], applied["ext"], applied["xy"]) == (root, ext, xy)
    assert len(applied["patch"]) == len(row["samples"])
    for sample, check in zip(row["samples"], applied["patch"], strict=True):
        dx, dy, factor = sample
        dx, dy = int(dx), int(dy)
        assert check[:2] == [dx,dy]
        before = scene[dy+1, dx+1]
        assert check[2] == before
        after = check[3]
        assert np.isclose(after - before, row["sigma"]*row["amplitude"]*factor*(row["peerScale"] if root==row["peer"] else 1), rtol=1e-4,atol=0.01)
        scene[dy+1, dx+1] = after

def assess(row, frames, applied):
    root, ext, xy = row["frame"], row["extension"], row["xy"]
    peer, peer_ext, peer_xy = row["peer"], row["peerExtension"], row["peerXY"]
    detector, twin = frames[root,ext], frames[peer,peer_ext]
    signal, comparison = patch(detector, xy), patch(twin, peer_xy)
    insert_checked(signal,row,applied[row["id"],root],root,ext,xy)
    if row["label"] == "persistent":
        insert_checked(comparison,row,applied[row["id"],peer],peer,peer_ext,peer_xy)
    else:
        assert (row["id"],peer) not in applied
    x,y=xy
    assert (int(detector["dq"][y,x]) in (0,64)) and detector["old"][y,x] == 1
    generated = bool(detector["new"][y,x] == 0)
    pos = twin["wcs"].all_world2pix(detector["wcs"].all_pix2world([xy],0),0,quiet=True)[0]
    assert np.isfinite(pos).all() and list(map(int,np.rint(pos))) == peer_xy
    x0,y0=map(int,np.floor(pos))
    four_grid = list(product(range(x0,x0+2),range(y0,y0+2)))
    def good(px,py, mask):
        return (int(twin["dq"][py,px]) & 0xEFFF) in (0,64) and twin[mask][py,px] == 1
    assert good(*peer_xy,"old") and row["four"] == all(good(px,py,"old") for px,py in four_grid)
    nearest = bool(good(*peer_xy,"new"))
    four = all(good(px,py,"new") for px,py in four_grid)
    central, local = peak(signal)
    peer_excess,_ = peak(comparison)
    veto = local and central >= 20 * row["sigma"] and peer_excess / row["peerScale"] < central/4
    covered = int(np.count_nonzero(detector["new"][y-1:y+2,x-1:x+2]==0))
    return dict(generated=generated, neighborVetoCount=covered-int(generated), retainedByLocalRule=veto,
                nearestPeerAccepts=nearest, fourPeerAccepts=four,
                nearestReadmitted=generated and nearest and not veto,
                fourReadmitted=generated and four and not veto)

def main():
    assert sys.argv[1:] in ([],["--verify"])
    verify = bool(sys.argv[1:])
    serial = (base / "uvis-mask-serial.log").read_text(encoding="utf8",errors="replace")
    assert all(marker in serial for marker in ("UVIS_MASK_GROUP_END injected","UVIS_MASK_REPLAY_END","Power down"))
    launch = json_read(base / "avvio.json")
    assert digest(base / "uvis-mask-seed.iso") == launch["isoSha256"]
    assert digest(runtime / "drizzle-offline.qcow2") == launch["parentQcowSha256"]
    for filename in ("inputs.json","protocollo.json","iniezioni.json","replay.py","run.sh"):
        assert digest(base / filename) == launch["seedMemberSha256"][filename]
    baseline_path = reference / "export" / "replay-long.json"
    assert digest(baseline_path) == "bcc1c50595c12ae3b151864eff80b1005980a730696513bea2c40e6192a761d7"
    original = json_read(baseline_path)
    inputs = json_read(base / "inputs.json")
    expected = {"exit.txt","run.log","runtime.json","applied.json","replay-injected.json"}
    expected.update("injected-" + leaf for leaf in original["maskSha256"])
    out=base / "export"
    recover(out,expected,verify)
    assert (out/"exit.txt").read_text().strip() == "0"
    assert (out/"runtime.json").read_bytes() == (runtime/"export/result/runtime.json").read_bytes()
    guest=json_read(out/"replay-injected.json")
    assert guest["group"] == "injected" and guest["inputFiles"] == original["inputFiles"] == inputs
    assert guest["settings"] == original["settings"]
    assert len(guest["linuxGuestActiveWcs"])==2
    assert all(len(entries)==2 and all("GAIAeDR3" in item["name"] for item in entries.values()) for entries in guest["linuxGuestActiveWcs"].values())
    receipts=json_read(out/"applied.json")
    applied={(r["id"],r["root"]):r for r in receipts}
    plan=json_read(base/"iniezioni.json")
    expected_keys={(r["id"],r["frame"]) for r in plan}
    expected_keys.update((r["id"],r["peer"]) for r in plan if r["label"]=="persistent")
    assert len(applied)==len(receipts) and set(applied)==expected_keys
    assert len(plan)==118 and len({row["id"] for row in plan})==118
    outcomes=[]
    counts=defaultdict(Counter)
    with ExitStack() as stack:
        frames=baseline_and_injected(stack,out,inputs,guest,original)
        footprint_changes={}
        for (root, ext), frame in frames.items():
            old, new=frame["old"], frame["new"]
            footprint_changes[f"{root}/SCI{ext}"]=dict(
                newlyVetoed=int(np.count_nonzero((old==1)&(new==0))),
                newlyAccepted=int(np.count_nonzero((old==0)&(new==1))))
        for row in plan:
            result=assess(row,frames,applied)
            cohort=counts[row["label"]]
            cohort.update(injected=1,generated=int(result["generated"]),
                          nearestReadmitted=int(result["nearestReadmitted"]),fourReadmitted=int(result["fourReadmitted"]),
                          anyNeighborVeto=int(result["neighborVetoCount"]>0))
            outcomes.append(dict(row,result=result))
    assert sum(group["injected"] for group in counts.values()) == 118
    result=dict(guestExit=0,counts=counts,outcomes=outcomes,fullDetectorMaskChanges=footprint_changes,baselineMaskSha256=original["maskSha256"],
                injectedMaskSha256=guest["maskSha256"],injectionPlanSha256=digest(base/"iniezioni.json"),
                archiveFramesUnmodified=True,photometryMeasured=False,scientificClosures=0,nativePixInsight=False)
    raw=(json.dumps(result,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
    path=base/"riscontro.json"
    if verify:
        assert path.read_bytes() == raw
    else:
        with path.open("xb") as handle:
            handle.write(raw)
    print(json.dumps(counts,sort_keys=True))

if __name__=="__main__":
    main()
