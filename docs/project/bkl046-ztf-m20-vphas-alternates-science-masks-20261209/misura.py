"""Qualify VPHAS+ pixels on the nine prespecified new cells and test both mask rankings."""
from hashlib import sha256
from pathlib import Path
import json
import sys


def verified(path,digest):
    data = path.read_bytes()
    if sha256(data).hexdigest()!=digest:
        raise ValueError(f"Hash mismatch: {path}")
    return data


root = Path(__file__).parent
authority = "4260c3b916748a6edc80319426b060ed5d5da1d70ea16b7e83c6673a2048fc0e"
plan = json.loads(verified(root/"protocollo.json",authority))
archive, transfer, cygnus, wide, masks, prediction, protection, shassa, vphas, preceding, runtime, output = map(Path,sys.argv[1:13])
acq_pin = sys.argv[13]
acq = json.loads(verified(root/"acquisizione.json",acq_pin))
confidence = json.loads(verified(preceding/"confidenza.json",plan["confidenceReportSha256"]))
if acq["protocolSha256"]!=authority or acq["selectedScienceProducts"] != [confidence["candidate"][k] for k in ("ha","r")]:
    raise ValueError("Reference acquisition is outside the frozen scope")
driver = vphas/"misura.py"
source = verified(driver,plan["vphasEngineSha256"]).decode("utf-8")
baseline = json.loads(verified(vphas/"riscontro.json",plan["originalReportSha256"]))
env = {"__file__":str(driver)}
saved = sys.argv
try:
    sys.argv = [str(driver),*map(str,(archive,transfer,cygnus,wide,masks,prediction,protection,shassa,runtime,output))]
    exec(compile(source[:source.index("\nrules = []")],str(driver),"exec"),env)
finally:
    sys.argv = saved

np,fits,WCS = (env[k] for k in ("np","fits","WCS"))
primary,pred,selected,centres = (env[k] for k in ("qualified","pred","selected","centres"))
if int(primary.sum())!=baseline["rankableCells"] or env["sectors"]!=baseline["rankableSectorCounts"]:
    raise ValueError("Measured reference baseline differs")
files = {(item["id"],item["chip"]):item for item in acq["files"]}
weights = ("ADP.2015-05-11T10:20:21.893","ADP.2015-05-11T10:20:30.090")
chips = sorted({item["chip"] for item in confidence["rawRanges"]})
if set(files)!={(ref,chip) for ref in acq["selectedScienceProducts"]+list(weights) for chip in chips}:
    raise ValueError("FITS extension roster differs")


def read_band(ref, weight, filter_name):
    shape = env["ha"].shape
    values = np.full(shape,np.nan)
    quality = np.full(shape,-1,dtype=int)
    chips_out = np.full(shape,-1,dtype=int)
    for chip in chips:
        record,confidence_record = (files[name,chip] for name in (ref,weight))
        path,conf = (root/"ccd"/row["member"] for row in (record,confidence_record))
        for p,row in ((path,record),(conf,confidence_record)):
            if len(verified(p,row["sha256"]))!=row["bytes"]:
                raise ValueError("Native extension length changed")
        with fits.open(path,memmap=False) as image, fits.open(conf,memmap=False) as mask:
            data,dq = image[1],mask[1]
            if image[0].header["FILTER"]!=filter_name or data.name!=mask[1].name or data.shape!=dq.shape:
                raise ValueError("Native science-confidence mismatch")
            p,q = WCS(data.header).celestial.world_to_pixel(env["positions"])
            good = np.isfinite(p)&np.isfinite(q)
            x,y = np.rint(np.where(good,p,0)).astype(int),np.rint(np.where(good,q,0)).astype(int)
            inside = good&(x>=0)&(y>=0)&(x<data.shape[1])&(y<data.shape[0])
            if np.any(inside&(chips_out>=0)):
                raise ValueError("Overlapping paired CCDs")
            values[inside] = data.data[y[inside],x[inside]]
            quality[inside] = dq.data[y[inside],x[inside]]
            chips_out[inside] = chip
    return values,quality,chips_out


ha,hq,hc = read_band(acq["selectedScienceProducts"][0],weights[0],"NB_659")
red,rq,rc = read_band(acq["selectedScienceProducts"][1],weights[1],"r_SDSS")
alternate = dict(env,ha=ha,hq=hq,hc=hc,red=red,rq=rq,rc=rc)
exec(compile(source[source.index("\npaired = "):source.index("\nrules = []")],str(driver),"exec"),alternate)
targets = {tuple(row["centerXY"]) for row in confidence["candidateRows"] if row["qualifiesByConfidence"]}
prespecified = np.array([tuple(c) in targets for c in centres])
if len(targets)!=9 or int(prespecified.sum())!=9 or np.any(prespecified&primary):
    raise ValueError("Predeclared acquisition additions differ from the frozen cohort")
new = alternate["qualified"]&prespecified
union = primary|new
sectors = np.bincount(pred["sector"][union],minlength=4).tolist()
qualifies = int(union.sum())>=124 and min(sectors)>=24
rule_results = []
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
                rule_results.append({"referenceRank":kind,"fraction":fraction,"maskEnd":mode,"maskedTiles":n,"cases":cases})
report = {"schema":plan["schema"],"protocolSha256":authority,"acquisitionSha256":acq_pin,"cells":len(centres),
          "primaryRankableCells":int(primary.sum()),"prespecifiedNewCells":int(prespecified.sum()),
          "addedRankableCells":int(new.sum()),"unionRankableCells":int(union.sum()),"unionRankableSectors":sectors,
          "addedTilesXY":centres[new].astype(int).tolist(),
          "referenceSupportQualified":qualifies,"alternateChipFits":alternate["chip_fit"],"masks":rule_results,
          "rankUsesOnlyVphasSamples":True,"absoluteContinuumQualified":False,"nativeExecutions":0,"scientificClosures":0}
with output.open("x", encoding="utf-8", newline="\n") as writer:
    writer.write(json.dumps(report,sort_keys=True,indent=2,allow_nan=False)+"\n")

