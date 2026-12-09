"""Verify the new VPHAS+ pair on M20 and use it only where the original pair fails."""
from hashlib import file_digest,sha256
from pathlib import Path
import json
import sys


def verified(path,digest):
    data = path.read_bytes()
    if sha256(data).hexdigest()!=digest:
        raise ValueError(f"Hash mismatch: {path}")
    return data


root = Path(__file__).parent
authority = "23fd6b64b52e9e6db7c5f740f9c69565f8605103eb41295396abe97f717e02c4"
plan = json.loads(verified(root/"protocollo.json",authority))
archive, transfer, cygnus, wide, masks, prediction, protection, shassa, vphas, complement, runtime, output = map(Path,sys.argv[1:])
driver = vphas/"misura.py"
source = verified(driver,plan["vphasEngineSha256"]).decode("utf-8")
baseline = json.loads(verified(vphas/"riscontro.json",plan["vphasResultSha256"]))
screen = json.loads(verified(complement/"riscontro.json",plan["complementResultSha256"]))
acq = json.loads(verified(complement/"acquisizione.json",plan["acquisitionSha256"]))
chosen = screen["selectedCandidate"]
if chosen["ha"] != acq["science"].rsplit("/",1)[1] or chosen["r"] != "ADP.2015-05-11T10:20:45.120" or (
        acq["weightSharedWithOriginal"].rsplit("/",1)[1] != "ADP.2015-05-11T10:20:33.357"):
    raise ValueError("Selected pair differs from acquired source")
asset = archive/"BKL046-ZTF-M20-VPHAS-Complemento-20261209"/acq["file"]
with asset.open("rb") as stream:
    if file_digest(stream,"sha256").hexdigest() != acq["sha256"] or asset.stat().st_size != acq["bytes"]:
        raise ValueError("Acquired reference changed")

env = {"__file__":str(driver)}
saved = sys.argv
try:
    sys.argv = [str(driver),*map(str,(archive,transfer,cygnus,wide,masks,prediction,protection,shassa,runtime,output))]
    exec(compile(source[:source.index("\nrules = []")],str(driver),"exec"),env)
finally:
    sys.argv = saved

np, primary, pred, selected, centres = (env[k] for k in ("np","qualified","pred","selected","centres"))
if int(primary.sum())!=baseline["rankableCells"] or env["sectors"]!=baseline["rankableSectorCounts"]:
    raise ValueError("Measured reference baseline differs")
pinned_reader = env["pinned_reader"]
pinned = pinned_reader["pinned"]
try:
    pinned_reader["pinned"] = lambda folder,leaf: asset if leaf=="ha-full.fz" else pinned(folder,leaf)
    ha,hq,hc = env["read_band"]("ha","NB_659")
finally:
    pinned_reader["pinned"] = pinned

alternate = dict(env,ha=ha,hq=hq,hc=hc)
exec(compile(source[source.index("\npaired = "):source.index("\nrules = []")],str(driver),"exec"),alternate)
new = alternate["qualified"]
union = primary|new
added = new&~primary
sectors = np.bincount(pred["sector"][union],minlength=4).tolist()
qualifies = int(union.sum())>=124 and min(sectors)>=24
mask_results = []
if qualifies:
    outer = env["outer"]
    observations = {name:[outer["env"]["contrast"](*pair,centre) for pair in outer["pairs"]]
                    for name,centre in pred["injections"].items()}
    for kind,key in (("ha","ha_score"),("continuumResidual","residual_score")):
        scores = {i:float(np.nanmedian((env if primary[i] else alternate)[key][selected[i]]))
                  for i in np.flatnonzero(union)}
        ranking = sorted(scores,key=lambda i:(scores[i],*centres[i].tolist()))
        for fraction in (.2,1./3.,.5):
            n = int(len(ranking)*fraction)
            for mode,group in (("bright",ranking[-n:]),("faint",ranking[:n])):
                mask = np.zeros(len(centres),dtype=bool)
                mask[group] = True
                cases = [outer["evaluate"](model,design,location,centre,mask,observations[location])
                         for location,centre in pred["injections"].items() for model,design in pred["models_design"].items()]
                mask_results.append({"referenceRank":kind,"fraction":fraction,"maskEnd":mode,"maskedTiles":n,"cases":cases})
report = {"schema":plan["schema"],"protocolSha256":authority,"cells":len(centres),
          "primaryRankableCells":int(primary.sum()),"alternateRankableCells":int(new.sum()),
          "addedRankableCells":int(added.sum()),"unionRankableCells":int(union.sum()),"unionRankableSectors":sectors,
          "addedTilesXY":centres[added].astype(int).tolist(),
          "predictedGeometricUpperBound":chosen["unionCellsUpperBound"],
          "referenceSupportQualified":qualifies,"alternateChipFits":alternate["chip_fit"],"masks":mask_results,
          "rankUsesOnlyVphasSamples":True,"absoluteContinuumQualified":False,"nativeExecutions":0,"scientificClosures":0}
with output.open("x", encoding="utf-8", newline="\n") as writer:
    writer.write(json.dumps(report,sort_keys=True,indent=2,allow_nan=False)+"\n")

