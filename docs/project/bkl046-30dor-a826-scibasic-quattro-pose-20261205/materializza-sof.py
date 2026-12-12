"""Materialize the four science SOFs from verified inputs and the chosen evidence."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re

parser=argparse.ArgumentParser()
parser.add_argument("static_bundle",type=Path)
parser.add_argument("output",type=Path)
group=parser.add_mutually_exclusive_group(required=True)
group.add_argument("--control",type=Path)
group.add_argument("--sky-result",type=Path)
args=parser.parse_args()

static_bytes=(args.static_bundle/"ingressi-statici.json").read_bytes()
static=json.loads(static_bytes)
receipt=json.loads((args.static_bundle/"riscontro.json").read_bytes())
if not (len(static["orderedBranches"])==4 and static["staticCount"]==receipt["fileCount"]==17
        and static["tarBytes"]==receipt["tarBytes"]
        and static["tarSha256"]==receipt["tarSha256"]):
    raise ValueError("Static calibration bundle not verified")
proofpath=args.control or args.sky_result
proofbytes=proofpath.read_bytes()
proof=json.loads(proofbytes)
if args.control:
    if not (proof.get("recipesCompleted") and proof.get("controlPayloadsIdentical")
            and proof.get("scientificMetadataIdentical") and not proof.get("scipostExecuted")
            and proof.get("testModelStatus")=="NONCONVERGED_MODEL_TEST_ONLY"):
        raise ValueError("The paired scibasic test does not qualify independent base calibration")
    mode="WITHOUT_SKY_CANDIDATE_BASE_CALIBRATION_ONLY"
else:
    if not (proof.get("readyForControlledDownstreamComparison")
            and proof.get("fitState")=="CONVERGED_IN_RECIPE_LOG"
            and proof.get("usedIfus")==list(range(1,25))):
        raise ValueError("A converged full-band, 24-IFU sky result is required")
    mode="WITH_VERIFIED_SKY_CANDIDATE"

assets={r["name"]:r["source"] for r in static["assets"].values()}
if len(assets)!=17 or not all(re.fullmatch(r"asset-\d\d\.fits(?:\.fz)?",name) for name in assets):
    raise ValueError("Static asset names differ")
sof_files={}
seq=[]
for branch in static["orderedBranches"]:
    if branch["recipe"]!="muse_scibasic" or len(branch["orderedSof"])!=16:
        raise ValueError("Historical science branch differs")
    rows=[]
    for entry in branch["orderedSof"]:
        role=entry["role"]
        if re.fullmatch(r"[A-Z_]+",role) is None:
            raise ValueError("Unexpected SOF role")
        if "asset" in entry:
            leaf=entry["asset"]
            if leaf not in assets:
                raise ValueError("Historical branch refers to an absent static input")
        elif args.control:
            if role not in {"SKY_LINES","SKY_CONTINUUM"}:
                raise ValueError("Only the sky products are optional for this candidate")
            continue
        else:
            leaf=entry["generated"]
            if leaf not in {"SKY_LINES.fits","SKY_CONTINUUM.fits"}:
                raise ValueError("Unknown generated input")
            if sha256((proofpath.parent/leaf).read_bytes()).hexdigest()!=proof["metrics"][leaf]["sha256"]:
                raise ValueError("Sky product differs from its verified result")
        rows.append(f"/mnt/dsg-science/input/{leaf} {role}\n")
    if len(rows)!=(14 if args.control else 16):
        raise ValueError("Unexpected generated SOF length")
    name=f"exposure-{branch['index']:02d}.sof"
    if name in sof_files:
        raise ValueError("Duplicate exposure index")
    sof_files[name]="".join(rows)
    seq.append(dict(id=branch["identifier"],sof=name,rows=len(rows)))
args.output.mkdir()
for name,rows in sof_files.items():
    (args.output/name).write_bytes(rows.encode())
result=dict(mode=mode,independenceOrModelSha256=sha256(proofbytes).hexdigest(),
            staticBundleSha256=sha256(static_bytes).hexdigest(),exposures=seq,
            skySubtractionExecuted=False,scientificEquivalenceVerified=False)
with (args.output/"materializzazione.json").open("x",encoding="utf-8") as file:
    json.dump(result,file,indent=2,sort_keys=True)
