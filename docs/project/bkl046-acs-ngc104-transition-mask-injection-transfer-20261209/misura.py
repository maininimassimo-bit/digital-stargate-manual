"""Transfer the frozen NGC288 injection design to the four NGC104 recompositions."""
import ast
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys
from tempfile import TemporaryDirectory

transfer, post, pre, inputs, detector, runtime, scipy, output = map(Path, sys.argv[1:])
pins = {
    "transferCode": "02154b132099edd60fe94ce0e2d1ee0dadff059acb564d3b6603a02ed056578f",
    "transferReport": "0a31c901e4cbe3200bd6ef4daa1675045155e7cfac68e26f5cf48a5dcf5fecae",
    "postCode": "9f5d4775a768448ffb82a8a6d766549246ca2530c320b073adb13bf270a2d237",
    "postPlan": "0ac33cf930b599041e1645e1ef4a445bc8f58ab9c38f570dec6ce9499cb8c37f",
    "preCode": "1669236cb1b5a97d1a9d6ac87a10f8f074f35367cb7dfaf66fa1a424c75b9860",
    "prePlan": "c76c1a23b273304a1fcf01149bf00c73df27aa869fdfea2bb8ac4ce7bc49ddfe",
}


def pinned(path, key):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != pins[key]:
        raise ValueError(f"Pin differs: {key}")
    return raw


def exact_replace(source, old, new):
    if source.count(old) != 1:
        raise ValueError(f"Frozen boundary differs: {old}")
    return source.replace(old, new)


post_plan = json.loads(pinned(post/"protocollo.json", "postPlan"))
pre_plan = json.loads(pinned(pre/"protocollo.json", "prePlan"))
post_tree = ast.parse(pinned(post/"misura.py", "postCode"))
post_funcs = [node for node in post_tree.body
              if isinstance(node, ast.FunctionDef) and node.name in {"check_site","inject"}]
symbols = {}
exec(compile(ast.Module(body=post_funcs, type_ignores=[]), str(post/"misura.py"), "exec"), symbols)

# NGC104 has the wing approximation and no Gaia arm; use the same fixed-mask metric.
pre_source = pinned(pre/"misura.py", "preCode").decode()
pre_source = exact_replace(pre_source, "components.update(gaia=cross,wing=cross)", 'components["wing"]=cross')
pre_source = exact_replace(pre_source, '("gaia","wing","reference")', '("wing","reference")')
pre_source = exact_replace(pre_source, 'site["recovered"]["16"]', 'site["recovered"][16]')
pre_tree = ast.parse(pre_source)
metric, = [node for node in pre_tree.body if isinstance(node, ast.FunctionDef) and node.name=="metric"]
exec(compile(ast.Module(body=[metric],type_ignores=[]), str(pre/"misura.py"), "exec"), symbols)

records = []


def collect(np, args, detection):
    distance, valid, truth, composites, trail, weight = args
    if detection["status"]!="MEASURED":
        raise ValueError("Frozen outside scale is unavailable")
    scale=detection["scale"]
    spots=symbols["inject"](np,distance,valid,truth,composites,scale,post_plan)
    propagated=symbols["metric"](np,valid,truth,composites,trail,weight,scale,spots,
                                  pre_plan,post_plan,symbols["check_site"])
    records.append(dict(calibrationScale=scale, post=spots, pre=propagated))


source = pinned(transfer/"misura.py","transferCode").decode()
source = exact_replace(source, 'dict(direct=long_rate,wing=composite))',
                       'dict(direct=long_rate,wing=composite),trail,weight)')
source = exact_replace(source, 'witness.append(symbols["metric"](args,np,csr_matrix,maximum_bipartite_matching,plan))',
                       'witness.append(symbols["metric"](args[:4],np,csr_matrix,maximum_bipartite_matching,plan))\n'
                       '        collect(np,args,witness[-1])')
scope = {"__file__": str(output.parent/"misura.py"), "__name__": "ngc104_injection", "collect": collect}
exec(compile(source,str(transfer/"misura.py"),"exec"), scope)
expected = pinned(transfer/"riscontro.json","transferReport")
with TemporaryDirectory(dir=output.parent) as tmp:
    replay=Path(tmp)/"prior.json"
    scope["main"](inputs,detector,runtime,scipy,replay)
    if replay.read_bytes()!=expected:
        raise ValueError("Published NGC104 control differs on replay")
original=json.loads(expected)
if len(records)!=len(original["rows"]) or len(records)!=4:
    raise ValueError("Frozen case roster differs")
for row, prior in zip(records,original["rows"],strict=True):
    row["case"]=prior["case"]
    if row["calibrationScale"]!=prior["scale"]:
        raise ValueError("Frozen outside scale differs")

summary={}
for band in post_plan["locationBands"]:
    points=[p for row in records for p in row["pre"] if p["band"]==band]
    clean=[p for p in points if p["baselineClean"]]
    overlap=[p for p in clean if p["maskedFraction"]>.01]
    arms={}
    for offset in pre_plan["donorOffsets"]:
        recoveries={str(level):{key:sum(p["results"][offset]["recovery"][level][key] for p in clean)
                              for key in ("direct","wing","reference")}
                    for level in pre_plan["contrastLevels"]}
        fractions={key:median(p["results"][offset]["fluxFraction"][key] for p in overlap)
                   for key in ("direct","wing","reference")} if overlap else None
        arms[offset]=dict(recovered=recoveries,medianFluxFractionOverlapped=fractions)
    summary[band]=dict(total=len(points),clean=len(clean),maskOverlapOver1Pct=len(overlap),
                       uniquePixelPositions=len({(p["x"],p["y"]) for p in clean}), arms=arms)

result=dict(schema="BKL046_ACS_NGC104_MASK_ALIGNMENT_INJECTION_TRANSFER_V1",pins=pins,
            records=records,summary=summary,priorByteReproduced=True,matchedTrials=4,
            longExposures=original["longExposureCount"],sources=original["sourceCount"],
            appliedToAlreadyAlignedPlanes=True,physicalDetectorModel=False,nativeExecutions=0,
            scientificClosures=0)
with output.open("x", encoding="utf-8", newline="\n") as writer:
    json.dump(result,writer,sort_keys=True,indent=2,allow_nan=False)
    writer.write("\n")