"""Measure exact dark-choice sensitivity for September's disjoint flat pairs."""
import ast
from fractions import Fraction
from hashlib import sha256
from itertools import permutations
import json
from pathlib import Path
import sys

work, output = map(Path, sys.argv[1:])
prior = work / "BKL051-F06-profilo-luce-settembre-M51-20261205"
setup_pin = "44378ad55e7c22c5cf7a5ca92818bb441f0e1e455b7400fc807dcf2cfccad736"
receipt_pin = "bac66344db64c4415bcf3234ad4d1fb5b3607e786b8a3c37063711c84c351b72"


def checked(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"{path.name}: digest differs")
    return raw


module = ast.parse(checked(prior / "verifica.py", setup_pin))
setup = []
for node in module.body:
    if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "dark_groups" for t in node.targets):
        break
    setup.append(node)
else:
    raise ValueError("Frozen helper setup boundary missing")
scope = {"__file__": str(prior / "verifica.py")}
exec(compile(ast.Module(setup, type_ignores=[]), "pinned-M51-setup", "exec"), scope)
np, dark, reader = (scope[name] for name in ("np", "dark", "reader"))
previous = json.loads(checked(prior / "riscontro-a.json", receipt_pin))
priors = {tuple(p["flatPair"]):p for p in previous["flatPairs"]}


def sums(frame):
    if frame.shape != (2160,2752):
        raise ValueError("Unexpected frame shape")
    return tuple(int(frame[i:i+540,j:j+688].sum(dtype=np.uint64))
                 for i in range(0,2160,540) for j in range(0,2752,688))


def deviations(flat_a, flat_b, dark_a, dark_b):
    a = [f-d for f,d in zip(flat_a,dark_a,strict=True)]
    b = [f-d for f,d in zip(flat_b,dark_b,strict=True)]
    if min(*a,*b) <= 0:
        raise ValueError("Nonpositive net tile")
    sa, sb = sum(a), sum(b)
    return [Fraction(x*sb-y*sa, y*sa) for x,y in zip(a,b,strict=True)]


groups = {row["filter"]: row for row in scope["dark_evidence"]["byFilter"]}
rows = []
all_darks = set()
all_flats = set()
for group in scope["flat_evidence"]["byFilter"]:
    label = group["filter"]
    selected = sorted((r for r in scope["pool"] if scope["Decimal"](r["keywords"]["EXPTIME"][0])
                       == scope["Decimal"](str(group["septemberExposureSeconds"]))),
                      key=lambda r:r["keywords"]["DATE-OBS"][0])
    if len(selected) != 5:
        raise ValueError("Dark pool mismatch")
    darks = []
    for row, receipt in zip(selected, groups[label]["sourceFrames"], strict=True):
        image, digest = dark["decode"](row,np)
        if digest != receipt["sha256"] or digest in all_darks:
            raise ValueError("Dark content identity mismatch")
        all_darks.add(digest)
        darks.append(sums(image))
    for j,item in enumerate(group["septemberPairs"]):
        keys = tuple(item["pair"])
        flat = []
        for key in keys:
            record = scope["refs"][key]
            if key in all_flats or record["sha256"] != previous["flatSha256"][key]:
                raise ValueError("Flat content identity mismatch")
            all_flats.add(key)
            loc = work.joinpath(*scope["PureWindowsPath"](record["path"]).relative_to(scope["source_prefix"]).parts)
            flat.append(sums(reader["pixels"](np,record,{**record,"path":loc})))
        controls = {(a,b):deviations(*flat,darks[a],darks[b]) for a,b in permutations(range(5), 2)}
        primary = controls[j*2,j*2+1]
        stored = priors[keys]["tilePpm"]
        if max(abs(float(value)*1e6 - old) for value,old in zip(primary, stored,strict=True)) > 1e-8:
            raise ValueError("Primary projection differs from previous report")
        lower = [min(x) for x in zip(*controls.values(),strict=True)]
        upper = [max(x) for x in zip(*controls.values(),strict=True)]
        widths = [hi-lo for lo,hi in zip(lower,upper,strict=True)]
        extreme, assignment, tile = max((abs(value), assignment, tile)
                                       for assignment, points in controls.items()
                                       for tile,value in enumerate(points))
        rows.append({"filter":label,"flatPair":list(keys),"assignments":len(controls),
                     "tileLowerPpm":[float(x*1e6) for x in lower],"tileUpperPpm":[float(x*1e6) for x in upper],
                     "largestEnvelopeWidthPpm":float(max(widths)*1e6),
                     "largestAbsoluteObservedPpm":float(extreme*1e6),
                     "largestAbsoluteAssignment":[x+1 for x in assignment],
                     "largestAbsoluteTileZeroBased":[tile//4,tile%4],
                     "tilesSignStable":sum(lo>0 or hi<0 for lo,hi in zip(lower,upper,strict=True))})
if len(rows)!=8 or len(all_darks)!=20 or len(all_flats)!=16:
    raise ValueError("Unexpected coverage")
report = {"schema":"BKL051_F06_M51_DARK_ORDER_ENVELOPE_V1",
          "priorSHA256":receipt_pin,"analysisSHA256":setup_pin,
          "flatPairs":rows,"darkFramesVerified":len(all_darks),"flatFramesVerified":len(all_flats),
          "scope":"Eight historical pairs; twenty ordered distinct same-duration dark assignments per pair. Shared dark controls, no statistical interval.",
          "productionQualified":False}
with output.open("x", encoding="utf-8", newline="\n") as f:
    json.dump(report,f,indent=2,sort_keys=True)
    f.write("\n")
