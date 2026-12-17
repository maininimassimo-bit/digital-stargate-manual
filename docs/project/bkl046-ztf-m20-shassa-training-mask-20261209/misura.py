"""Test a SHASSA-derived training mask on the frozen M20 sky cohort."""
import gzip
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile
import json
import sys


def verified(path, digest):
    data = path.read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError(f"Hash mismatch: {path}")
    return data


root = Path(__file__).parent
authority = "0049eaa3c2ef8ce87e3247a6f9931221cf29b9e6ebb8da2180a179e81956c488"
plan = json.loads(verified(root / "protocollo.json", authority))
archive, transfer, cygnus, wide, masks, prediction, protection, runtime, reference, output = map(Path, sys.argv[1:])
driver = protection / "proteggi.py"
source = verified(driver, plan["protectionEngineSha256"]).decode("utf-8")
baseline = json.loads(verified(protection / "riscontro.json",plan["protectionReceiptSha256"]))
env = {"__file__":str(driver)}
saved = sys.argv
try:
    sys.argv = [str(driver),*map(str,(archive,transfer,cygnus,wide,masks,prediction,runtime,output))]
    exec(compile(source[:source.index("\ncases = []")],str(driver),"exec"),env)
finally:
    sys.argv = saved

np,centres,pairs = (env[k] for k in ("np","centres","pairs"))
pred = env["env"]
sky = pred["env"]
if len(centres) != baseline["cells"] or not baseline["unmaskedBaselineExact"] or not baseline["testCellsNeverRemoved"]:
    raise ValueError("Frozen cohort or baseline qualification differs")
raw = verified(reference,plan["referenceSha256"])
archived = archive / "DSG-Shared-BKL046-M8-M20-SHASSA-e3af80f18f9d" / "BKL046-M8-M20-SHASSA-riferimento-v1.zip"
with ZipFile(archived) as package:
    if package.read(reference.name) != raw:
        raise ValueError("Archived and local maps differ")

fits,WCS = pred["fits"],sky["WCS"]
with fits.open(BytesIO(gzip.decompress(raw)),memmap=False) as image:
    data,header = image[0].data,image[0].header
    if header["BUNIT"] != "dR" or tuple(header[k] for k in ("CTYPE1","CTYPE2")) != ("RA---TAN","DEC--TAN"):
        raise ValueError("Unexpected SHASSA units or WCS")
    model = WCS(header,fix=False).celestial
    a,b = sky["images"][0][:2]
    world = sky["celestial"][0].pixel_to_world(centres[:,0]-a,centres[:,1]-b)
    u,v = model.world_to_pixel(world)
    if not np.all(np.isfinite(u)&np.isfinite(v)):
        raise ValueError("Unprojectable SHASSA centres")
    x,y = np.rint(u).astype(int),np.rint(v).astype(int)
    if np.any((x<0)|(x>=data.shape[1])|(y<0)|(y>=data.shape[0])):
        raise ValueError("Incomplete SHASSA coverage")
    values = data[y,x].astype(float)/10
    if not np.isfinite(values).all():
        raise ValueError("SHASSA BLANK inside frozen evaluation cohort")

yx = list(zip(y.tolist(),x.tolist(),strict=True))
distinct = {pixel:float(value) for pixel,value in zip(yx,values,strict=True)}
ranking = sorted(distinct,key=lambda id:(distinct[id],*id))
if len(ranking)<20:
    raise ValueError("Insufficient independent reference sampling")
masks_by_rule = []
for fraction in (.2,1./3.,.5):
    count = int(len(ranking)*fraction)
    for mode,pixels in (("bright",ranking[-count:]),("faint",ranking[:count])):
        selected = frozenset(pixels)
        mask = np.array([i in selected for i in yx])
        if len(selected) != count:
            raise ValueError("Reference budget differs")
        masks_by_rule.append((fraction,mode,count,mask,sorted(selected)))


def evaluate(model, design, location, centre, mask, comparisons):
    rows = []
    aperture = pred["ellipse"](centres[:,0],centres[:,1],centre)<=4
    for i,(before,with_source) in enumerate(comparisons):
        original,sizes = env["residual"](design,before,mask)
        injected,_ = env["residual"](design,with_source,mask)
        flux = float((injected-original)[aperture].sum()/(with_source-before)[aperture].sum())
        p90 = pred["loss"](original)
        unmasked = env["baseline"]["pairs"][i]["models"][model]["p90HeldNormalizedDN"]
        ratios = [a/b for a,b in zip(p90,unmasked,strict=True)]
        rows.append({"pair":i,"retainedFraction":flux,"p90RatioToUnmasked":ratios,"trainingCellsBySector":sizes,
                     "passesFlux":.9<=flux<=1.1,"passesPrediction":max(ratios)<=1.1})
    return {"model":model,"position":location,"maskedEvaluationTiles":int(mask.sum()),
            "maskedApertureTiles":int(np.count_nonzero(mask&aperture)),"apertureTiles":int(aperture.sum()),
            "passesBothPairsFlux":all(x["passesFlux"] for x in rows),
            "passesBothPairsPrediction":all(x["passesPrediction"] for x in rows),
            "passesBothCriteria":all(x["passesFlux"] and x["passesPrediction"] for x in rows),"pairs":rows}


observations = {name:[env["contrast"](*pair,centre) for pair in pairs] for name,centre in pred["injections"].items()}
reports = []
for fraction,mode,count,mask,selected in masks_by_rule:
    cases = [evaluate(model,design,location,centre,mask,observations[location])
             for location,centre in pred["injections"].items() for model,design in pred["models_design"].items()]
    reports.append({"rankFraction":fraction,"maskEnd":mode,"referencePixels":count,"selectedReferenceYX":selected,
                    "cases":cases})
report = {"schema":plan["schema"],"protocolSha256":authority,"cells":len(centres),
          "distinctShassaReferencePixels":len(distinct),"rounding":"nearest native reference pixel",
          "limitsRayleigh":[float(values.min()),float(values.max())],"archiveReferenceBytesExact":True,
          "referenceBandUsedForMaskOnly":True,"masks":reports,
          "nativeExecutions":0,"scientificClosures":0}
with output.open("x", encoding="utf-8", newline="\n") as writer:
    writer.write(json.dumps(report,sort_keys=True,indent=2,allow_nan=False)+"\n")

