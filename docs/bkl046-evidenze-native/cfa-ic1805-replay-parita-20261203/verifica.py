"""Replay IC 1805 kernels on all, low-disagreement, and count-matched pose sets."""
from hashlib import sha256
import json
from math import hypot
from pathlib import Path
import sys

PROGRAM = "b5c440a116b84fac9acaa294ba7bcd6eb250957ff5a032954e03ad29c0351814"
PARITY = "5aa721557e500f9fcb3ee03cfcb4f8a12c84a90797e9cdd425169cd8481f2588"
REPLAY = "b0a7b9c3ffdd72d8127c6d741243791275083ccc0d811885a1711c90b96c76e4"
CUT = 0.30
MIN_WINDOWS = 100


def require(ok, label):
    if not ok:
        raise ValueError(label)


def pinned(path, expected):
    raw = path.read_bytes()
    require(sha256(raw).hexdigest()==expected,"PIN:"+path.name)
    return raw


def select_groups(per_frame, records, ids, parity):
    unique = {}
    counts = {}
    for i, group in enumerate(per_frame):
        for j, _, q in group:
            key = records[i]["member"], ids[j]
            if key in parity:
                unique[q] = parity[key]
                counts.setdefault((j,i%2),[]).append(q)
    chosen = {q for q,delta in unique.items() if delta <= CUT}
    control = set()
    for points in counts.values():
        n = len(points)
        k = sum(q in chosen for q in points)
        if k:
            control.update(points[((2*i+1)*n)//(2*k)] for i in range(k))
        require(sum(q in control for q in points)==k,"CONTROL_DEPTH")
    return chosen,control


def prepare_source(source):
    raw, sep, _ = source.partition('with out.open("xb") as f:')
    require(bool(sep), "WRITE_BOUNDARY")
    replacements = {
        'with ZipFile(archive) as z:':
            'selected,control=select_groups(per_frame,catalog["inputs"]["lights"][1:],ids,parity)\n'
            'extra=np.zeros((2,)+stack.shape,dtype=stack.dtype)\n'
            'with ZipFile(archive) as z:',
        '                    stack[j,channel,m,half]+=deposit(a,b,v,ax,ay,cx+points,cy+points,width)':
            '                    contribution=deposit(a,b,v,ax,ay,cx+points,cy+points,width)\n'
            '                    stack[j,channel,m,half]+=contribution\n'
            '                    for subset,collection in enumerate((selected,control)):\n'
            '                        if q in collection: extra[subset,j,channel,m,half]+=contribution',
        '                stack[j,channel,2,half]+=interpolate(a,b,v,ax,ay,cx+points,cy+points)':
            '                contribution=interpolate(a,b,v,ax,ay,cx+points,cy+points)\n'
            '                stack[j,channel,2,half]+=contribution\n'
            '                for subset,collection in enumerate((selected,control)):\n'
            '                    if q in collection: extra[subset,j,channel,2,half]+=contribution',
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
            samples = [[],[],[]]
            flux_ratios = [[],[],[]]
            rms_ratios = [[],[],[]]
            native_windows = [0,0,0]
            supported = [0,0,0]
            stars_with_windows = set()
            for j in scope["test_ix"]:
                valid = [erode(supports[v,j,c].all(axis=(0,1))) for v in range(3)]
                ap, an = scope["aperture_masks"][j],scope["annulus_masks"][j]
                full_support = [erode((packed[v,j,c].sum(axis=1)[:,0]>p["weightMin"]).all(axis=0)) for v in range(3)]
                for v,mask in enumerate(full_support):
                    supported[v] += bool((ap&mask).sum()>=p["coverageMin"]*ap.sum()
                                         and (an&mask).sum()>=p["coverageMin"]*an.sum())
                both = np.logical_and.reduce(full_support)
                crop, ring = ap&both, an&both
                if crop.sum()>=p["coverageMin"]*ap.sum() and ring.sum()>=p["coverageMin"]*an.sum():
                    dx,dy = scope["xy"][j]-scope["center_grid"][j]
                    rr = ((scope["pp"]-dx)**2+(scope["qq"]-dy)**2)[crop]
                    photometry=[]
                    for v in range(3):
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
                    for v in range(3):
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


def main(args, parity_path, out):
    root=args[0]
    source=root/"match_heart_radius.py"
    previous=json.loads(pinned(root/"riscontro.json",REPLAY))
    widths={label:point["sigmaPx"] for label,point in previous["results"].items()}
    report_parity=json.loads(pinned(parity_path,PARITY))
    parity={(row["member"],row["starOrdinal"]):hypot(*row["differenceXY"]) for row in report_parity["rows"]}
    require(len(parity)==2003,"PARITY_COHORT")
    original=sys.argv
    try:
        sys.argv=[str(value) for value in (source,*args,out)]
        scope={"__file__":str(source),"select_groups":select_groups,"parity":parity,"frozen_widths":widths}
        exec(compile(prepare_source(pinned(source,PROGRAM).decode()),str(source),"exec"),scope)
    finally:
        sys.argv=original
    require(json.loads(json.dumps(scope["report"]))==previous,"BASELINE_NOT_REPRODUCED")
    selected,control=scope["selected"],scope["control"]
    require(len(selected)==len(control)>0,"DEPTH_MISMATCH")
    report={"schema":"BKL046_IC1805_PARITY_STACK_REPLAY_V1",
            "baselineReproduced":True,"paritySha256":PARITY,"sourceSha256":PROGRAM,
            "cutPx":CUT,"fixedKernelWidths":widths,"selectedInputApertures":len(selected),
            "countMatchedControlInputApertures":len(control),"sharedInputApertures":len(selected&control),
            "modes":["all","greenDisagreementAtMost0.30","cadenceSpacedCountMatched"],
            "noiseMinimumCommonWindows":MIN_WINDOWS,
            "rows":compare(scope),"nativeExecutions":0,"scientificClosures":0}
    with out.open("x", encoding="utf-8",newline="\n") as f:
        json.dump(report,f,sort_keys=True,indent=2,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    values=[Path(a) for a in sys.argv[1:]]
    main(values[:-2],*values[-2:])
