"""Evaluate held-sector sky background prediction and injected diffuse response in M20."""
from hashlib import sha256
from pathlib import Path
import json
import sys


def verified(path, digest):
    data = path.read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError(f"Hash mismatch: {path}")
    return data


root = Path(__file__).parent
authority = "44703f4610fabb2e3eeb0c86a14fcc7633538a25f605b25d2c0ae6a9e8167edd"
plan = json.loads(verified(root / "protocollo.json", authority))
archive, transfer, cygnus, wide, masks, runtime, output = map(Path, sys.argv[1:])
driver = masks / "diagnostica.py"
source = verified(driver, plan["supportEngineSha256"]).decode("utf-8")
baseline = json.loads(verified(masks / "riscontro.json",plan["supportReceiptSha256"]))
env = {"__file__":str(driver)}
saved = sys.argv
try:
    sys.argv = [str(driver),*map(str,(archive,transfer,cygnus,wide,runtime,output))]
    exec(compile(source[:source.index("\nstats = {frame:")],str(driver),"exec"),env)
finally:
    sys.argv = saved

np,fits = env["np"],env["fits"]
images,nights,step,threshold = (env[key] for key in ("images","nights","step","threshold"))
tiles,models,dx,dy = (env[key] for key in ("tiles","celestial","dx","dy"))
ref_x,ref_y = images[0][:2]
zero_points = []
for night in nights:
    record = env["records"][night]
    raw = verified(env["env"]["wide_root"]/"ritagli"/record["path"],record["sha256"])
    zero_points.append(float(fits.getheader(env["BytesIO"](raw))["MAGZP"]))
if not np.isfinite(zero_points).all():
    raise ValueError("Invalid photometric zero points")
scales = 10**((zero_points[0]-np.array(zero_points))/2.5)


def samples():
    regions = []
    geometry_count = 0
    for start in range(0,len(tiles),24):
        chunk = np.array(tiles[start:start+24])
        x = chunk[:,0,None,None]+dx
        y = chunk[:,1,None,None]+dy
        world = models[0].pixel_to_world_values(x-ref_x,y-ref_y)
        usable = np.ones(x.shape,dtype=bool)
        geometry = np.ones(x.shape,dtype=bool)
        values = []
        for model,(_,_,_,_,sci,dq) in zip(models,images,strict=True):
            p,q = model.world_to_pixel_values(*world)
            if not np.all(np.isfinite(p)&np.isfinite(q)):
                raise ValueError("Invalid WCS sampling")
            u,v = np.rint(p).astype(int), np.rint(q).astype(int)
            geometry &= (u>=0)&(v>=0)&(u<dq.shape[1])&(v<dq.shape[0])
            u,v = np.clip(u,0,dq.shape[1]-1),np.clip(v,0,dq.shape[0]-1)
            values.append(sci[v,u].astype(float))
            usable &= (dq[v,u]==0)&np.isfinite(values[-1])
        valid = geometry.all(axis=(1,2))
        geometry_count += int(valid.sum())
        for i in np.flatnonzero(valid & (usable.mean(axis=(1,2))>=threshold)):
            support = usable[i]
            regions.append({"centre":chunk[i]+step/2,"x":x[i][support],"y":y[i][support],
                            "values":np.stack([v[i][support] for v in values])})
    if geometry_count != baseline["detectorAndSkyCommon"]["sky"]["cells"]:
        raise ValueError("Sky geometry differs from the frozen support")
    return regions


regions = samples()
centres = np.array([r["centre"] for r in regions])
if len(centres) != baseline["detectorAndSkyCommon"]["sky"]["rules"][0]["cellsPassing"]:
    raise ValueError("Sky DQ cohort differs")
anchor = np.median(centres,axis=0)
x,y = ((centres-anchor)/512).T
sector = (x>=0).astype(int)+2*(y>=0).astype(int)
counts = np.bincount(sector,minlength=4).tolist()
if counts != baseline["skyStrictSectorCounts"]:
    raise ValueError("Sky sector assignment differs")
models_design = {"constant":np.ones((len(x),1)),"affine":np.column_stack((np.ones(len(x)),x,y)),
                 "quadratic":np.column_stack((np.ones(len(x)),x,y,x*x,x*y,y*y))}
settings = plan["injection"]
injections = {"center":anchor,"offset":anchor+np.array([256,-256])}
ca,sa = np.cos(np.deg2rad(settings["angleDeg"])), np.sin(np.deg2rad(settings["angleDeg"]))


def ellipse(x,y,center):
    dx,dy = x-center[0],y-center[1]
    a,b = settings["sigmaPx"]
    return ((ca*dx+sa*dy)/a)**2+((-sa*dx+ca*dy)/b)**2


def measurements(first,second,factors):
    values = [r["values"][second]*factors[second]-r["values"][first]*factors[first] for r in regions]
    return values, np.array([np.median(v) for v in values])


def held_residual(design,values):
    residual = np.empty_like(values)
    for k in range(4):
        test = sector==k
        coef,_,rank,_ = np.linalg.lstsq(design[~test],values[~test],rcond=None)
        if rank != design.shape[1]:
            raise ValueError("Held-sector design lost rank")
        residual[test] = values[test]-design[test]@coef
    return residual


def loss(values):
    return [float(np.percentile(abs(values[sector==k]),90)) for k in range(4)]


def scientific_pair(first,second):
    _,original = measurements(first,second,np.ones(len(scales)))
    pixels,normalized = measurements(first,second,scales)
    changed = {}
    for name,center in injections.items():
        aperture = ellipse(centres[:,0],centres[:,1],center)<=4
        revised = np.array([np.median(v+settings["peakDN"]*np.exp(-.5*ellipse(reg["x"],reg["y"],center)))
                            for reg,v in zip(regions,pixels,strict=True)])
        if aperture.sum()<6:
            raise ValueError(f"Injection aperture has insufficient tiles: {name}")
        changed[name] = (aperture,revised)
    output = {}
    for model,design in models_design.items():
        raw = held_residual(design,original)
        nominal = held_residual(design,normalized)
        response = {}
        for name,(aperture,revised) in changed.items():
            injected = revised-normalized
            remaining = held_residual(design,revised)-nominal
            np.testing.assert_allclose(remaining,held_residual(design,injected),rtol=0,atol=1e-10)
            before,after = float(injected[aperture].sum()),float(remaining[aperture].sum())
            if before <= 0:
                raise ValueError("Nonpositive pre-fit injection response")
            response[name] = {"apertureCells":int(aperture.sum()),"beforeDNCell":before,
                              "afterDNCell":after,"retainedFraction":after/before,
                              "withinTenPercent":abs(after/before-1)<=.1}
        output[model] = {"p90HeldRawDN":loss(raw),"p90HeldNormalizedDN":loss(nominal),
                         "injectionResponse":response}
    return {"visits":[nights[first],nights[second]],"models":output}


receipt = {"schema":plan["schema"],"protocolSha256":authority,"cells":len(regions),"sectorCounts":counts,
           "magnitudesZp":zero_points,"scales":scales.tolist(),"skyTilesReproduced":True,
           "injectionCentresXY":{name:center.tolist() for name,center in injections.items()},
           "pairs":[scientific_pair(*pair) for pair in plan["pairOrder"]],
           "detectorGainQualified":False,"nativeExecutions":0,"scientificClosures":0}
with output.open("x", encoding="utf-8", newline="\n") as writer:
    writer.write(json.dumps(receipt,sort_keys=True,indent=2,allow_nan=False)+"\n")

