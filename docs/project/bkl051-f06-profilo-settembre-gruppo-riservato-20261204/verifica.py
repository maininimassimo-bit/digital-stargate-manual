"""Learn a first-dark row profile from three groups and test it on the fourth."""
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import sys

runtime, out = map(Path, sys.argv[1:])
sys.path.insert(0,str(runtime))
import numpy as np

work = Path(__file__).parent.parent
parent = work/"BKL051-F06-dark-struttura-righe-M51-20261204"/"verifica.py"
raw = parent.read_bytes()
pin = "a531414c2d6732d39c4b9777bf3fa30d62f53a1e83481a68d8e346d65077a28c"
if sha256(raw).hexdigest()!=pin:
    raise ValueError("Pinned original reader differs")

source = raw.decode("utf-8-sig")
for old, new in [
    ('    template=get_bias_profile(report)\n',''),
    ('        pairs=[]','''        row_profiles = []
        for i, frame in enumerate(frames):
            reference = np.median(np.stack([v for j,v in enumerate(frames) if j!=i]), axis=0)
            row_profiles.append(row_offsets(frame-reference))
        observed.append(dict(filter=group["filter"],sha256=[x["sha256"] for x in group["sourceFrames"]],
                             profiles=np.asarray(row_profiles,dtype=float)))
        continue
        pairs=[]'''),
]:
    if source.count(old)!=1:
        raise ValueError("Old dark workflow boundary differs")
    source = source.replace(old,new)
start = source.index('        continue\n        pairs=[]')
source = source[:start] + "    return\n"
observed = []
scope = {"__file__":str(parent), "__name__":"ds_group_profile_reader", "observed":observed}
sys.argv = [str(parent),str(out)]
exec(compile(source,str(parent),"exec"),scope)
scope["main"]()
data = np.stack([g["profiles"] for g in observed])
if len(observed)!=4 or data.shape[1]!=5 or data.shape[2]<256:
    raise ValueError("Expected 4 disjoint groups of 5 frames")
if len({digest for group in observed for digest in group["sha256"]})!=20:
    raise ValueError("Frame reused across groups")

def restrict(values, mode):
    if mode == "allRows":
        return values
    v = values[:,:,64:-64].copy()
    if mode == "excludeEdgesAndRemoveLocalMean":
        for low in range(0,v.shape[-1],64):
            block = v[:,:,low:low+64]
            block -= block.mean(axis=-1,keepdims=True)
    return v - v.mean(axis=-1,keepdims=True)

def evaluate(values, choice):
    trials = []
    for i, sample in enumerate(values):
        template = np.mean([values[j,v] for j,v in enumerate(choice) if i!=j],axis=0)
        norm = template@template
        if not norm>0:
            raise ValueError("Zero reference profile")
        projections = (sample@template)/norm
        actual = projections[choice[i]]
        others = np.delete(projections,choice[i])
        trials.append(dict(rank=1+int(np.sum(others>=actual)),
                           margin=float(actual-max(others)), projection=projections.tolist()))
    return trials

modes = {}
choice = (0,0,0,0)
for mode in ("allRows","exclude64RowsAtBothEnds","excludeEdgesAndRemoveLocalMean"):
    profiles = restrict(data,mode)
    trial = evaluate(profiles,choice)
    count = sum(x["rank"]==1 for x in trial)
    enumeration = [sum(x["rank"]==1 for x in evaluate(profiles,labels))
                   for labels in product(range(5),repeat=4)]
    distribution = {rank:enumeration.count(rank) for rank in range(5)}
    if sum(distribution.values())!=625:
        raise ValueError("Label enumeration incomplete")
    modes[mode] = dict(rows=int(profiles.shape[2]),groups=trial,actualFirstPlaces=count,
                       relabeledFirstPlaceCountDistribution=distribution)
result = dict(schema="BKL051_F06_SEPTEMBER_GROUP_HOLDOUT_V1",readerSha256=pin,
              groups=[dict(filter=g["filter"],frameSha256=g["sha256"]) for g in observed],
              alternatives=modes,relabelingIsDescriptiveOnly=True,causalEffectIdentified=False,
              serialAttested=False,transferQualified=False,scientificClosures=0,nativeExecutions=0)
with out.open("x",encoding="utf-8",newline="\n") as f:
    print(json.dumps(result,indent=2,sort_keys=True,allow_nan=False),file=f)
