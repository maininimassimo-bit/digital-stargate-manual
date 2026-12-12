"""Test whether two frozen Gaia residual estimates transfer to IC 1805 kernel comparisons."""
from hashlib import sha256
import json
from math import hypot
from pathlib import Path
import sys

PROGRAM = "b5c440a116b84fac9acaa294ba7bcd6eb250957ff5a032954e03ad29c0351814"
VECTORS = "be03d95e8577283c2f09495ec56f5ee86576a6daa08eab5226e00c757f389cfd"
REPLAY = "b0a7b9c3ffdd72d8127c6d741243791275083ccc0d811885a1711c90b96c76e4"
MIN_WINDOWS = 100


def require(ok, label):
    if not ok:
        raise ValueError(label)


def pinned(path, expected):
    raw = path.read_bytes()
    require(sha256(raw).hexdigest()==expected,"PIN:"+path.name)
    return raw


def select_groups(per_frame, records, ids, vectors, tiles):
    from statistics import median

    by_frame = {}
    for row in vectors:
        if row["selected"]:
            by_frame.setdefault(row["member"],[]).append(row)
    history, proposals = {}, {}

    def vector_median(values):
        return tuple(median(channel) for channel in zip(*values,strict=True))

    for record in records:
        frame = record["member"]
        candidates = by_frame.get(frame,[])
        for row in candidates:
            star = row["starOrdinal"]
            earlier = history.get(star,[])
            other = [r["vectorsPx"][2] for r in candidates if tiles[r["starOrdinal"]] != tiles[star]]
            if len(earlier)>=8 and len(other)>=12:
                proposals[(frame,star)] = (vector_median(earlier),vector_median(other))
        for row in candidates:
            history.setdefault(row["starOrdinal"],[]).append(row["vectorsPx"][2])
    require(len(proposals)==319,"GAIA_EVALUATION_SCOPE")
    aligned = {}
    for i, group in enumerate(per_frame):
        for j, _, q in group:
            key = records[i]["member"], ids[j]
            if key in proposals:
                aligned[q] = proposals[key]
    return aligned


def prepare_source(source):
    raw, sep, _ = source.partition('with out.open("xb") as f:')
    require(bool(sep), "WRITE_BOUNDARY")
    replacements = {
        'with ZipFile(archive) as z:':
            'selected=select_groups(per_frame,catalog["inputs"]["lights"][1:],ids,vectors,stellar["referenceTiles"])\n'
            'extra=np.zeros((3,)+stack.shape,dtype=stack.dtype)\n'
            'with ZipFile(archive) as z:',
        '                    stack[j,channel,m,half]+=deposit(a,b,v,ax,ay,cx+points,cy+points,width)':
            '                    contribution=deposit(a,b,v,ax,ay,cx+points,cy+points,width)\n'
            '                    stack[j,channel,m,half]+=contribution\n'
            '                    if q in selected:\n'
            '                        (hx,hy),(fx,fy)=selected[q]\n'
            '                        extra[0,j,channel,m,half]+=contribution\n'
            '                        extra[1,j,channel,m,half]+=deposit(a,b,v,ax-hx,ay-hy,cx+points,cy+points,width)\n'
            '                        extra[2,j,channel,m,half]+=deposit(a,b,v,ax-fx,ay-fy,cx+points,cy+points,width)',
        '                stack[j,channel,2,half]+=interpolate(a,b,v,ax,ay,cx+points,cy+points)':
            '                contribution=interpolate(a,b,v,ax,ay,cx+points,cy+points)\n'
            '                stack[j,channel,2,half]+=contribution\n'
            '                if q in selected:\n'
            '                    (hx,hy),(fx,fy)=selected[q]\n'
            '                    extra[0,j,channel,2,half]+=contribution\n'
            '                    extra[1,j,channel,2,half]+=interpolate(a,b,v,ax-hx,ay-hy,cx+points,cy+points)\n'
            '                    extra[2,j,channel,2,half]+=interpolate(a,b,v,ax-fx,ay-fy,cx+points,cy+points)',
        '        fits_by_method.append(min(sigmas,key=objective))':
            '        fits_by_method.append(frozen_widths[label][m])',
    }
    for old,new in replacements.items():
        require(raw.count(old)==1,"REPLAY_SOURCE_CHANGED:"+old)
        raw=raw.replace(old,new)
    return raw


def compare(scope):
    np = scope["np"]
    p = scope["p"]
    radius, sites, window_size = (scope[name] for name in ("R","sites","wr"))
    stat, weights, measured, smooth, kernel, erode = (
        scope[name] for name in ("contrast_statistics","weights","measured","smooth","kernel","erode"))
    configs = (scope["stack"], *scope["extra"])
    packed = np.asarray(configs)
    supports = packed[...,0,:,:]>p["weightMin"]
    result = []
    for c,label in enumerate(scope["labels"]):
        sigmas = scope["results"][label]["sigmaPx"]
        for cal in (0,1):
            samples = [[] for _ in configs]
            flux_ratios = [[] for _ in configs]
            rms_ratios = [[] for _ in configs]
            native_windows = [0 for _ in configs]
            supported = [0 for _ in configs]
            stars_with_windows = set()
            for j in scope["test_ix"]:
                valid = [erode(supports[v,j,c].all(axis=(0,1))) for v in range(len(configs))]
                ap, an = scope["aperture_masks"][j],scope["annulus_masks"][j]
                full_support = [erode((packed[v,j,c].sum(axis=1)[:,0]>p["weightMin"]).all(axis=0)) for v in range(len(configs))]
                for v,mask in enumerate(full_support):
                    supported[v] += bool((ap&mask).sum()>=p["coverageMin"]*ap.sum()
                                         and (an&mask).sum()>=p["coverageMin"]*an.sum())
                both = np.logical_and.reduce(full_support)
                crop, ring = ap&both, an&both
                if crop.sum()>=p["coverageMin"]*ap.sum() and ring.sum()>=p["coverageMin"]*an.sum():
                    dx,dy = scope["xy"][j]-scope["center_grid"][j]
                    rr = ((scope["pp"]-dx)**2+(scope["qq"]-dy)**2)[crop]
                    photometry=[]
                    for v in range(len(configs)):
                        ref = packed[v,j,c].sum(axis=1)
                        images = [measured(ref[m],ref[m,0]>p["weightMin"])[cal] for m in range(3)]
                        ordered = [images[2],*(smooth(images[m],kernel(sigma)) for m,sigma in enumerate(sigmas))]
                        local=[img[crop]-np.median(img[ring]) for img in ordered]
                        sums=np.asarray([profile.sum() for profile in local])
                        positive=np.maximum(np.asarray(local),0)
                        rad=np.sqrt((positive@rr)/np.maximum(positive.sum(axis=1),1e-12))
                        photometry.append((sums,rad))
                    if all((sums>0).all() and (rad>0).all() for sums,rad in photometry):
                        for v,(sums,rad) in enumerate(photometry):
                            flux_ratios[v].append(sums[1:]/sums[0]-1)
                            rms_ratios[v].append(rad[1:]/rad[0]-1)
                for x,y in sites:
                    ix,iy=radius+x,radius+y
                    section=np.s_[iy-window_size:iy+window_size+1,ix-window_size:ix+window_size+1]
                    included=[mask[section].all() for mask in valid]
                    for v,ok in enumerate(included):
                        native_windows[v]+=bool(ok)
                    if not all(included):
                        continue
                    stars_with_windows.add(scope["ids"][j])
                    for v in range(len(configs)):
                        images = []
                        for m in range(3):
                            pair=[measured(packed[v,j,c,m,h],supports[v,j,c,m,h])[cal] for h in (0,1)]
                            images.append(pair[0]-pair[1])
                        order=[images[2],*(smooth(images[m],kernel(sigma)) for m,sigma in enumerate(sigmas))]
                        values=np.asarray([img[section].ravel() for img in order])
                        require(np.isfinite(values).all(),"INVALID_SHARED_PIXELS")
                        samples[v].append(values)
            row={"parity":label,"calibration":cal,"nativeWindows":native_windows,
                 "supportedStellarApertures":supported,"commonWindows":len(samples[0]),
                 "starsWithCommonWindows":len(stars_with_windows),"commonPhotometry":len(flux_ratios[0])}
            row["matchedSupportFluxDeltaP90Pct"] = [
                (100*np.quantile(np.abs(a),.90,axis=0)).tolist() if a else None for a in flux_ratios]
            row["matchedSupportRadiusDeltaP90Pct"] = [
                (100*np.quantile(np.abs(a),.90,axis=0)).tolist() if a else None for a in rms_ratios]
            if len(samples[0])>=MIN_WINDOWS:
                row["noise"]={}
                for side in p["coreSides"]:
                    stats=[]
                    for sample in samples:
                        data=np.asarray(sample)
                        sd=[stat(data[:,i,:],weights(side))["apertureStdAdu"] for i in range(3)]
                        stats.append([sd[0]/sd[1],sd[0]/sd[2]])
                    row["noise"][side]=stats
            result.append(row)
    return result


def main(args, vector_path, out):
    root=args[0]
    source=root/"match_heart_radius.py"
    previous=json.loads(pinned(root/"riscontro.json",REPLAY))
    widths={label:point["sigmaPx"] for label,point in previous["results"].items()}
    vectors=json.loads(pinned(vector_path,VECTORS))
    require(len(vectors)==1123,"VECTOR_COHORT")
    original=sys.argv
    try:
        sys.argv=[str(value) for value in (source,*args,out)]
        scope={"__file__":str(source),"select_groups":select_groups,"vectors":vectors,"frozen_widths":widths}
        exec(compile(prepare_source(pinned(source,PROGRAM).decode()),str(source),"exec"),scope)
    finally:
        sys.argv=original
    require(json.loads(json.dumps(scope["report"]))==previous,"BASELINE_NOT_REPRODUCED")
    selected=scope["selected"]
    require(0<len(selected)<=319,"SELECTED_DEPTH_CHANGED")
    magnitudes = [[hypot(*vectors[m]) for vectors in selected.values()] for m in (0,1)]
    report={"schema":"BKL046_IC1805_GAIA_CORRECTION_KERNEL_TRANSFER_V1",
            "baselineReproduced":True,"gaiaVectorsSha256":VECTORS,"sourceSha256":PROGRAM,
            "fixedKernelWidths":widths,"selectedInputApertures":len(selected),
            "shiftP90Px":[float(scope["np"].quantile(m,.90)) for m in magnitudes],
            "maximumShiftPx":[max(m) for m in magnitudes],
            "modes":["all","selectedNominal","selectedHistoryCorrection","selectedFrameCorrection"],
            "noiseMinimumCommonWindows":MIN_WINDOWS,
            "rows":compare(scope),"nativeExecutions":0,"scientificClosures":0}
    with out.open("x", encoding="utf-8",newline="\n") as f:
        json.dump(report,f,sort_keys=True,indent=2,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    values=[Path(a) for a in sys.argv[1:]]
    main(values[:-2],*values[-2:])
