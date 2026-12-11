"""Build independent VPHAS+ protection ranks for the existing M20 sky test."""
from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path
import json
import sys


def verified(path,digest):
    data = path.read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError(f"Hash mismatch: {path}")
    return data


root = Path(__file__).parent
authority = "3b29d3e1675ac2326421c2584dfe068cf120ee7a8d266d93c9ce93dde93caa1f"
plan = json.loads(verified(root/"protocollo.json",authority))
archive, transfer, cygnus, wide, masks, prediction, protection, shassa, runtime, output = map(Path,sys.argv[1:])
driver = shassa/"misura.py"
source = verified(driver,plan["shassaEngineSha256"]).decode("utf-8")
outer = {"__file__":str(driver)}
saved = sys.argv
try:
    sys.argv = [str(driver),*map(str,(archive,transfer,cygnus,wide,masks,prediction,protection,runtime,Path("unused"),output))]
    exec(compile(source[:source.index("\nraw = verified(reference,")],str(driver),"exec"),outer)
finally:
    sys.argv = saved

evaluate_source = source[source.index("\ndef evaluate("):source.index("\nobservations = ")]
exec(compile(evaluate_source,str(driver),"exec"),outer)
pred,sky,np = (outer[k] for k in ("pred","sky","np"))
fits,WCS = pred["fits"],sky["WCS"]
centres = outer["centres"]
tiles = np.array(sky["tiles"],dtype=int)+sky["step"]//2
index = {tuple(tile):i for i,tile in enumerate(tiles)}
selected = np.array([index[tuple(c)] for c in centres])
grid_x,grid_y = (a.reshape(-1) for a in np.meshgrid(np.array([-24,-12,0,12,24]),np.array([-24,-12,0,12,24])))
ox,oy = sky["images"][0][:2]
positions = sky["celestial"][0].pixel_to_world(tiles[:,0,None]+grid_x-ox,tiles[:,1,None]+grid_y-oy)
ref_reader = Path("O:/BKL046-ZTF-M20-VPHAS-Pixel-20261207/verifica.py")
pinned_reader = {}
exec(compile(verified(ref_reader,plan["pixelReferenceEngineSha256"]),str(ref_reader),"exec"),pinned_reader)


def read_band(tag,name):
    folder = archive/"BKL046-ZTF-M20-VPHAS-FITS-20261207"
    pinned = pinned_reader["pinned"]
    values = np.full((len(tiles),25),np.nan)
    quality = np.full(values.shape,-1,dtype=int)
    chips = np.full(values.shape,-1,dtype=int)
    with ExitStack() as stack:
        image = stack.enter_context(fits.open(pinned(folder,tag+"-full.fz")))
        weight = stack.enter_context(fits.open(pinned(folder,tag+"-weight.fz")))
        if image[0].header["FILTER"] != name or len(image) != 33 or len(weight) != 33 or {
                x.name for x in image} != {x.name for x in weight}:
            raise ValueError("Reference filter or confidence roster changed")
        for chip in image[1:]:
            p,q = WCS(chip.header).celestial.world_to_pixel(positions)
            finite = np.isfinite(p)&np.isfinite(q)
            x,y = np.rint(np.where(finite,p,0)).astype(int),np.rint(np.where(finite,q,0)).astype(int)
            inside = finite&(x>=0)&(y>=0)&(x<chip.shape[1])&(y<chip.shape[0])
            if not np.any(inside):
                continue
            if np.any(inside&(chips>=0)) or chip.shape != weight[chip.name].shape:
                raise ValueError("Overlapping samples or confidence shape mismatch")
            values[inside] = chip.data[y[inside],x[inside]]
            quality[inside] = weight[chip.name].data[y[inside],x[inside]]
            chips[inside] = int(chip.name.split("#")[1])
    return values,quality,chips


ha,hq,hc = read_band("ha","NB_659")
red,rq,rc = read_band("r","r_SDSS")
paired = np.isfinite(ha)&np.isfinite(red)&(hq>=90)&(rq>=90)&(hc==rc)&(hc>=0)
ha_score, residual_score = np.full(ha.shape,np.nan),np.full(ha.shape,np.nan)
chip_fit = {}


def robust(values):
    centre = float(np.median(values))
    sigma = float(1.4826*np.median(abs(values-centre)))
    if not np.isfinite(sigma) or sigma<=0:
        raise ValueError("Reference score has no robust scale")
    return centre,sigma


for chip in np.unique(hc[paired]):
    use = paired&(hc==chip)
    if np.count_nonzero(use)<100:
        continue
    h,r = ha[use],red[use]
    design = np.column_stack((np.ones(len(r)),r-r.mean()))
    initial,_,rank,_ = np.linalg.lstsq(design,h,rcond=None)
    if rank != 2:
        raise ValueError("Reference continuum design lost rank")
    d = h-design@initial
    centre,sigma = robust(d)
    keep = abs(d-centre)<=3*sigma
    if np.count_nonzero(keep)<100:
        continue
    fitted,_,rank,_ = np.linalg.lstsq(design[keep],h[keep],rcond=None)
    if rank != 2:
        raise ValueError("Clipped reference continuum design lost rank")
    residual = h-design@fitted
    loc,scale = robust(residual[keep])
    ha_loc,ha_scale = robust(h)
    residual_score[use] = (residual-loc)/scale
    ha_score[use] = (h-ha_loc)/ha_scale
    chip_fit[str(int(chip))] = {"samples":len(h),"clippedFitSamples":int(keep.sum()),
                               "continuumSlope":float(fitted[1]),"referenceResidualMADScale":scale}

valid = np.isfinite(ha_score)&np.isfinite(residual_score)
qualified = (valid.sum(axis=1)>=20)[selected]
sectors = np.bincount(pred["sector"][qualified],minlength=4).tolist()
qualifies = int(qualified.sum()) >= .8*len(centres) and min(sectors)>=24
rules = []
if qualifies:
    observations = {name:[outer["env"]["contrast"](*pair,centre) for pair in outer["pairs"]]
                    for name,centre in pred["injections"].items()}
    for kind,scores in (("ha",ha_score),("continuumResidual",residual_score)):
        eligible = np.flatnonzero(qualified)
        ranking = sorted(eligible,key=lambda i:(float(np.nanmedian(scores[selected[i]])),*centres[i].tolist()))
        for fraction in (.2,1./3.,.5):
            n = int(len(ranking)*fraction)
            for mode,group in (("bright",ranking[-n:]),("faint",ranking[:n])):
                mask = np.zeros(len(centres),dtype=bool)
                mask[group] = True
                cases = [outer["evaluate"](model,design,location,centre,mask,observations[location])
                         for location,centre in pred["injections"].items() for model,design in pred["models_design"].items()]
                rules.append({"referenceRank":kind,"fraction":fraction,"maskEnd":mode,"maskedTiles":n,"cases":cases})
report = {"schema":plan["schema"],"protocolSha256":authority,"cells":len(centres),"rankableCells":int(qualified.sum()),
          "rankableSectorCounts":sectors,"referenceSupportQualified":qualifies,"chipFits":chip_fit,"masks":rules,
          "rankUsesOnlyVphasSamples":True,"absoluteContinuumQualified":False,"nativeExecutions":0,"scientificClosures":0}
with output.open("x", encoding="utf-8", newline="\n") as writer:
    writer.write(json.dumps(report,sort_keys=True,indent=2,allow_nan=False)+"\n")

