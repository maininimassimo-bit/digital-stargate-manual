from collections import defaultdict
from hashlib import file_digest, sha256
from itertools import product
import json
from pathlib import Path
from runpy import run_path
import sys

base = Path(__file__).resolve().parent
source = Path(r"O:\BKL046-NGC2808-veto-iniezioni-drizzle-v1")
reference = Path(r"O:\BKL046-NGC2808-F814W-UVIS-dq256-v1")
images = Path(r"O:\BKL046-NGC2808-F814W-UVIS-v1\flc")
lib = run_path(str(reference / "controlli-indipendenti.py"))
np, fits = lib["np"], lib["fits"]
ring = tuple((dy, dx) for dy, dx in product(range(-1, 2), repeat=2) if (dy, dx) != (0, 0))
aperture = tuple((dy, dx) for dy, dx in product(range(-2, 3), repeat=2) if dx*dx + dy*dy <= 6.25)
annulus = tuple((dy, dx) for dy, dx in product(range(-7, 8), repeat=2) if 16 <= dx*dx + dy*dy <= 49)

def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()

def ensure(path, pin):
    assert digest(path) == pin, path
    return path

def read(path):
    return json.loads(path.read_bytes().decode("utf-8-sig"))

def centers(scene, error, valid):
    height, width = scene.shape
    border = 8
    for start in range(border, height-border, 96):
        stop = min(start+96, height-border)
        interior = np.s_[start:stop, border:width-border]
        center = scene[interior]
        uncertainty = error[interior]
        neighbors = np.stack([scene[start+dy:stop+dy,border+dx:width-border+dx] for dy,dx in ring])
        neighbor_valid = np.stack([valid[start+dy:stop+dy,border+dx:width-border+dx] for dy,dx in ring])
        peak = center >= np.max(np.where(neighbor_valid, neighbors, -np.inf), axis=0)
        excess = center - np.median(neighbors, axis=0)
        finite = np.isfinite(center) & np.all(np.isfinite(neighbors), axis=0) & np.isfinite(uncertainty)
        ys, xs = np.nonzero(finite & valid[interior] & (uncertainty>0) & peak & (excess>=8*uncertainty))
        yield ys+start,xs+border

def sample(image, ys, xs, offsets):
    return image[ys[:,None]+[dy for dy,_ in offsets], xs[:,None]+[dx for _,dx in offsets]]

def extract(observed, archival, error, valid):
    detections = {}
    for ys,xs in centers(observed,error,valid):
        ap_mask = sample(valid,ys,xs,aperture)
        ring_mask = sample(valid,ys,xs,annulus)
        current = sample(observed,ys,xs,aperture)
        old = sample(archival,ys,xs,aperture)
        current_bg = sample(observed,ys,xs,annulus)
        old_bg = sample(archival,ys,xs,annulus)
        ap_mask &= np.isfinite(current) & np.isfinite(old)
        ring_mask &= np.isfinite(current_bg) & np.isfinite(old_bg)
        n_ap = np.sum(ap_mask,axis=1)
        n_ring = np.sum(ring_mask,axis=1)
        ready = (n_ap >= 0.8*len(aperture)) & (n_ring >= 0.5*len(annulus))
        measured = np.zeros(len(xs),dtype=float)
        if np.any(ready):
            mask = ring_mask[ready]
            new_bg = np.nanmedian(np.where(mask,current_bg[ready],np.nan),axis=1)
            prev_bg = np.nanmedian(np.where(mask,old_bg[ready],np.nan),axis=1)
            change = current[ready].astype(float)-old[ready].astype(float)
            measured[ready] = np.where(ap_mask[ready],change,0).sum(axis=1) - n_ap[ready]*(new_bg-prev_bg)
        for index,(x,y) in enumerate(zip(xs,ys,strict=True)):
            detections[int(x),int(y)] = dict(aperture=int(n_ap[index]),annulus=int(n_ring[index]),
                flux=float(measured[index]) if ready[index] else None)
    return detections

def observed_image(archival, changes):
    image = archival.copy()
    seen = set()
    for row in changes:
        x,y = row["xy"]
        for dx,dy,before,after in row["patch"]:
            key=x+int(dx),y+int(dy)
            xx,yy=key
            assert key not in seen and float(image[yy,xx])==before
            image[yy,xx]=after
            assert float(image[yy,xx])==after
            seen.add(key)
    return image

def encode(value):
    return (json.dumps(value,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()

def tally(maps):
    ordered=[(x,y,value) for (x,y),value in maps.items()]
    return dict(detections=len(ordered),supported=sum(row["flux"] is not None for row in maps.values()),
                orderedDetectionsSha256=sha256(encode(ordered)).hexdigest())

def associate(detections,xy):
    x,y=xy
    peers=[(dx*dx+dy*dy,y+dy,x+dx) for dy,dx in product(range(-1,2),repeat=2)
           if dx*dx+dy*dy<=2.25 and (x+dx,y+dy) in detections]
    if not peers:
        return dict(status="NO_DETECTION")
    distance,yy,xx=min(peers)
    value=detections[xx,yy]
    return dict(status="MEASURED" if value["flux"] is not None else "INSUFFICIENT_SUPPORT",
                xy=[xx,yy],distanceSquared=distance,**value)

def main():
    assert sys.argv[1:] in ([],["--verify"])
    path=base/"protocollo.json"
    protocol=read(ensure(path,(base/"protocollo.sha256").read_text().strip()))
    replay=read(ensure(source/"riscontro.json",protocol["maskReplaySha256"]))
    inputs=read(ensure(source/"inputs.json","86807cfb20762c833c6e4f3003ddf3d0f2a8d57d06dc99227803eda1528b768f"))
    applications=read(ensure(source/"export/applied.json",protocol["applicationSha256"]))
    grouped=defaultdict(list)
    for row in applications:
        grouped[row["root"],row["ext"]].append(row)
    maps={}
    extract_stats={}
    for root, entry in inputs["frames"].items():
        if entry["durationClass"]!="long":
            continue
        with fits.open(ensure(images/entry["file"],entry["sha256"]),memmap=False) as image:
            for extension in (1,2):
                scene=image["SCI",extension].data
                observed=observed_image(scene,grouped[root,extension])
                flags=np.asarray(image["DQ",extension].data,dtype=np.uint16)
                dq=(flags & 0xEFFF)
                acceptable=(dq==0)|(dq==64)
                leaf=f"{root}_sci{extension}_crmask.fits"
                variants=(("original",reference/"export"/leaf,replay["baselineMaskSha256"][leaf]),
                          ("recomputed",source/"export"/("injected-"+leaf),replay["injectedMaskSha256"][leaf]))
                for name,mask_path,pin in variants:
                    mask=fits.getdata(ensure(mask_path,pin))
                    assert mask.shape==scene.shape
                    key=root,extension,name
                    found=extract(observed,scene,image["ERR",extension].data,acceptable & (mask==1))
                    maps[key]=found
                    extract_stats[f"{root}/SCI{extension}/{name}"]=tally(found)
    # Truth association starts only after all whole-detector detections and apertures have been measured.
    summary={}
    results=[]
    for name in ("original","recomputed"):
        cases=[]
        for row in replay["outcomes"]:
            cells=[(row["frame"],row["extension"],row["xy"],1)]
            if row["label"]=="persistent":
                cells.append((row["peer"],row["peerExtension"],row["peerXY"],row["peerScale"]))
            poses=[]
            for root,ext,xy,scale in cells:
                value=associate(maps[root,ext,name],xy)
                truth=sum(sample[2] for sample in row["samples"])*row["amplitude"]*row["sigma"]*scale
                if value["status"]=="MEASURED":
                    value["fraction"]=value["flux"]/truth
                poses.append(dict(value,frame=root,extension=ext,truth=truth))
            cases.append(dict(id=row["id"],label=row["label"],footprint=row["footprint"],poses=poses))
        persistent=[case for case in cases if case["label"]=="persistent"]
        transient=[case["poses"][0] for case in cases if case["label"]=="transient"]
        assert len(persistent)==len(transient)==59
        summary[name]=dict(persistentPairsWithDetection=sum(all(p["status"]!="NO_DETECTION" for p in c["poses"]) for c in persistent),
            persistentPairsMeasured=sum(all(p["status"]=="MEASURED" for p in c["poses"]) for c in persistent),
            persistentPairsWithinFivePct=sum(all(p["status"]=="MEASURED" and abs(p["fraction"]-1)<=0.05 for p in c["poses"]) for c in persistent),
            transientDetections=sum(p["status"]!="NO_DETECTION" for p in transient),
            transientPositiveMeasured=sum(p["status"]=="MEASURED" and p["flux"]>0 for p in transient))
        results.append(dict(mask=name,cases=cases))
    result=dict(protocolSha256=digest(path),blindExtractionBeforeMatching=True,extractStats=extract_stats,
                summary=summary,results=results,nativePixInsight=False,calibratedPhotometry=False,scientificClosures=0)
    raw=encode(result)
    report=base/"riscontro.json"
    if sys.argv[1:]:
        assert report.read_bytes()==raw
    else:
        with report.open("xb") as out:
            out.write(raw)
    print(json.dumps(summary))

if __name__=="__main__":
    main()
