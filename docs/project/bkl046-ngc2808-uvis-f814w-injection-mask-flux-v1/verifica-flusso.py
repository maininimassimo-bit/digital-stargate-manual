from collections import Counter, defaultdict
from contextlib import ExitStack
from hashlib import file_digest
import json
import math
from pathlib import Path
from runpy import run_path
import sys

base = Path(__file__).resolve().parent
source = Path(r"O:\BKL046-NGC2808-veto-iniezioni-drizzle-v1")
original = Path(r"O:\BKL046-NGC2808-F814W-UVIS-dq256-v1")
registered = Path(r"O:\BKL046-NGC2808-F814W-UVIS-v1\flc")
fits = run_path(str(original / "controlli-indipendenti.py"))["fits"]
modes = ("original", "recomputed", "nearest", "four")

def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()

def checked(path, pin):
    assert digest(path) == pin, path
    return path

def read(path):
    return json.loads(path.read_bytes().decode("utf-8-sig"))

def load_frames(stack, pins, replay):
    frames = {}
    for root, row in pins["frames"].items():
        if row["durationClass"]!="long":
            continue
        hdu = stack.enter_context(fits.open(checked(registered / row["file"], row["sha256"]), memmap=False))
        for ext in (1, 2):
            leaf = f"{root}_sci{ext}_crmask.fits"
            a = checked(original/"export"/leaf, replay["baselineMaskSha256"][leaf])
            b = checked(source/"export"/f"injected-{leaf}", replay["injectedMaskSha256"][leaf])
            baseline, computed = [stack.enter_context(fits.open(path, memmap=False))[0].data for path in (a,b)]
            frames[root, ext] = (hdu["SCI",ext].data, hdu["DQ",ext].data, baseline, computed)
    return frames

def integrate(row, record, frames):
    role = "primary" if record["root"] == row["frame"] else "peer"
    x, y = row["xy"] if role == "primary" else row["peerXY"]
    ext = row["extension"] if role == "primary" else row["peerExtension"]
    assert (ext, [x,y]) == (record["ext"], record["xy"])
    scene, dq, baseline, computed = frames[record["root"],ext]
    truth = []
    retained = defaultdict(list)
    samples = []
    outcome = row["result"]
    for expected, observed in zip(row["samples"], record["patch"], strict=True):
        dx, dy = map(int,expected[:2])
        assert observed[:2] == [dx,dy]
        xx, yy = x+dx,y+dy
        assert float(scene[yy,xx]) == observed[2]
        ideal = expected[2] * row["amplitude"] * row["sigma"] * (row["peerScale"] if role=="peer" else 1)
        realized = observed[3] - observed[2]
        assert realized > 0 and math.isclose(realized,ideal,rel_tol=1e-4,abs_tol=0.01)
        quality = int(dq[yy,xx])
        other_flags_ok = (quality & 0xEFFF) in (0,64)
        old, new = int(baseline[yy,xx]),int(computed[yy,xx])
        assert old in (0,1) and new in (0,1)
        allow = dict(original=bool(old),recomputed=bool(new),nearest=bool(new),four=bool(new))
        if role == "primary" and dx == dy == 0:
            assert old == 1 and outcome["generated"] == (new == 0)
            for name in ("nearest","four"):
                allow[name] |= outcome[name+"Readmitted"]
        truth.append(ideal)
        for name, accept in allow.items():
            retained[name].append(realized if other_flags_ok and accept else 0.0)
        samples.append(dict(offset=[dx,dy], dq=quality, original=old, recomputed=new, planned=ideal, realized=realized))
    total = math.fsum(truth)
    electrons = {name:math.fsum(retained[name]) for name in modes}
    return dict(role=role, frame=record["root"], truth=total, retained=electrons,
                fraction={name:value/total for name,value in electrons.items()}, samples=samples)

def main():
    assert sys.argv[1:] in ([],["--verify"])
    verify=bool(sys.argv[1:])
    p=base/"protocollo.json"
    replay_path=base/"riscontro.json"
    replay=read(replay_path)
    assert replay["guestExit"]==0 and replay["scientificClosures"]==0
    assert digest(base/"iniezioni.json")==replay["injectionPlanSha256"]
    launch=read(base/"avvio.json")
    checked(p,launch["seedMemberSha256"]["protocollo.json"])
    inputs=read(checked(base/"inputs.json",launch["seedMemberSha256"]["inputs.json"]))
    applications=read(base/"export/applied.json")
    lookup={(record["id"],record["root"]):record for record in applications}
    assert len(lookup)==len(applications)==177
    rows=[]
    with ExitStack() as stack:
        frames=load_frames(stack,inputs,replay)
        for row in replay["outcomes"]:
            names=[row["frame"]]
            if row["label"]=="persistent":
                names.append(row["peer"])
            measurements=[integrate(row,lookup[row["id"],name],frames) for name in names]
            rows.append(dict(id=row["id"],label=row["label"],footprint=row["footprint"],
                             amplitude=row["amplitude"],measurements=measurements))
    labels=Counter(row["label"] for row in rows)
    assert labels==dict(persistent=59,transient=59)
    summary={}
    persistent=[row for row in rows if row["label"]=="persistent"]
    transient=[row["measurements"][0] for row in rows if row["label"]=="transient"]
    transient_truth=math.fsum(item["truth"] for item in transient)
    for mode in modes:
        changed = math.fsum(item["retained"][mode] - item["retained"]["recomputed"] for item in transient)
        leaked=math.fsum(item["retained"][mode] for item in transient)
        summary[mode]=dict(persistentPairsWithinFivePct=sum(
            all(abs(item["fraction"][mode]-1)<=0.05 for item in row["measurements"]) for row in persistent),
            transientWithPositiveResidual=sum(item["retained"][mode]>0 for item in transient),
            transientLeakedElectrons=leaked,transientLeakedFraction=leaked/transient_truth,
            transientAdditionalElectronsVsRecomputed=changed)
    result=dict(protocolSha256=digest(p), originalMaskReplaySha256=digest(replay_path),
                counts=labels, summary=summary, trials=rows, scientificClosures=0,
                nativePixInsight=False, calibratedPhotometry=False)
    raw=(json.dumps(result,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()
    output=base/"riscontro-flusso.json"
    if verify:
        assert output.read_bytes()==raw
    else:
        with output.open("xb") as handle:
            handle.write(raw)
    print(json.dumps(summary))

if __name__=="__main__":
    main()
