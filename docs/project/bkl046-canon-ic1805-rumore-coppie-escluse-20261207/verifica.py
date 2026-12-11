"""Evaluate absolute bilinear noise prediction for held Canon calibration pairs."""
from collections import defaultdict
import gzip
from hashlib import file_digest, sha256
from io import BytesIO
import json
import os
from pathlib import Path
import sys
from zipfile import ZipFile

PIN = "a75b6f68cae31cadb94c62583d88d798bff0fc6e73cbc25e0c0fb2d4159fb63f"

def checked(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"Digest mismatch: {path.name}")
    return json.loads(raw)

def encode(data):
    return (json.dumps(data,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()

def main(runtime, canon, vc, protocol, output):
    wheel=canon/"rawpy-wheel"
    if sha256((vc/"msvcp140.dll").read_bytes()).hexdigest() != "2a2aef1d8ccb312edb33554e3db0ac8c158957dc3e31faf5de02b3eab340afcc":
        raise ValueError("Unexpected Microsoft runtime")
    dll=os.add_dll_directory(str(wheel/"rawpy"))
    support=os.add_dll_directory(str(vc))
    sys.path[:0]=[str(wheel),str(runtime)]
    import rawpy
    import numpy as np
    if (np.__version__,rawpy.__version__,tuple(rawpy.libraw_version))!=("2.3.5","0.25.1",(0,21,4)):
        raise ValueError("Unexpected decoding runtime")
    plan=checked(protocol,PIN)
    records=checked(canon/"riscontro.json",plan["inputManifestSha256"])["inputs"]
    archive=canon/"HeartNebula.zip"
    with archive.open("rb") as stream:
        if file_digest(stream,"sha256").hexdigest()!=plan["archiveSha256"]:
            raise ValueError("Unexpected ZIP identity")

    phases=[]
    for fx,fy in plan["phaseXY"]:
        kernel=np.outer([1-fy,fy],[1-fx,fx])
        weight=np.zeros((3,3))
        for y in range(2):
            for x in range(2):
                weight[y:y+2,x:x+2]+=kernel
        if abs(weight.sum()-4)>1e-12:
            raise ValueError("Unexpected aperture weight sum")
        phases.append((weight,float((weight**2).sum()),float(4*(kernel**2).sum())))

    def supports(image):
        return image[..., :63,:63].reshape(*image.shape[:-2],21,3,21,3).swapaxes(-3,-2).reshape(
            *image.shape[:-2],441,3,3)

    detail, excluded, rosters=[],[],{}
    with dll, support, ZipFile(archive) as source:
        for group,exposure,count in (("biases",1,5),("darks",60,8)):
            candidates=sorted(records[group],key=lambda item:item["dateTimeOriginal"])
            eligible=[r for r in candidates if (r["iso"],r["secondsNumerator"],r["secondsDenominator"])==(800,exposure,1)]
            if len(eligible)//2 != count or len({r["member"] for r in eligible})!=len(eligible):
                raise ValueError("Unexpected exposure roster")
            roster=eligible[:2*count]
            rosters[group]=dict(pairs=count,unpaired=len(eligible)-len(roster),excludedByMetadata=len(candidates)-len(eligible))
            frames=[]
            for member in roster:
                data=source.read(member["member"])
                if sha256(data).hexdigest()!=member["sha256"]:
                    raise ValueError("Camera member identity changed")
                with rawpy.imread(BytesIO(data)) as decoded:
                    pattern=bytes(decoded.color_desc[i] for i in decoded.raw_colors_visible[:2,:2].ravel())
                    img=decoded.raw_image_visible
                    if pattern!=b"RGGB" or img.shape!=(2602,3908):
                        raise ValueError("Unexpected Bayer lattice")
                    size=plan["tileWidth"]
                    frames.append([img[y:y+size,x:x+size].copy() for y,x in plan["tilesTopLeftYX"]])
            for tile in range(len(plan["tilesTopLeftYX"])):
                cube=np.asarray([frame[tile] for frame in frames],dtype=float)
                for band,(y,x) in {"R":(0,0),"G1":(0,1),"G2":(1,0),"B":(1,1)}.items():
                    bayer=cube[:,y::2,x::2]
                    diff=(bayer[1::2]-bayer[::2])/np.sqrt(2)
                    native=supports(diff)
                    for pair in range(count):
                        keep=np.arange(count)!=pair
                        mask_frames=np.repeat(keep,2)
                        typical=np.median(bayer[mask_frames],axis=0)
                        center=np.median(typical)
                        threshold=max(plan["hotPixelFloorDN"],
                            plan["hotPixelScaledMadFactor"]*1.4826*np.median(abs(typical-center)))
                        good=supports(abs(typical-center)<=threshold).all(axis=(1,2))
                        n=int(good.sum())
                        if n<plan["minValidNativeSupports"]:
                            excluded.append(dict(series=group,pair=pair,tile=tile,band=band,validNativeSupports=n))
                            continue
                        subset=native[:,good]
                        scalar=float(np.mean(np.var(subset[keep],axis=(1,2,3),ddof=1)))
                        for phase,(weight,shared,diag) in enumerate(phases):
                            sums=np.einsum("ab,pnab->pn",weight,subset)
                            empirical=np.var(sums,axis=1,ddof=1)
                            predictions={"diagonal":scalar*diag,"sharedWeights":scalar*shared,
                                         "empiricalOtherPairs":float(np.mean(empirical[keep]))}
                            models={}
                            for name,var in predictions.items():
                                if min(var,empirical[pair])<=0:
                                    raise ValueError("Nonpositive variance")
                                z=sums[pair]/np.sqrt(var)
                                models[name]=dict(relativeVarianceError=float(var/empirical[pair]-1),
                                    meanZ=float(np.mean(z)),outsideNominal95=int(np.sum(abs(z)>plan["nominalAbsoluteZ"])))
                            detail.append(dict(series=group,pair=pair,tile=tile,band=band,phase=phase,
                                               nativeDisjointSums=n,models=models))
    groups=defaultdict(list)
    for row in detail:
        groups[row["series"],row["phase"]].append(row)
    summary=defaultdict(dict)
    for (group,phase),rows in sorted(groups.items()):
        total=sum(record["nativeDisjointSums"] for record in rows)
        models={}
        for name in rows[0]["models"]:
            errors=np.abs([record["models"][name]["relativeVarianceError"] for record in rows])
            count=sum(record["models"][name]["outsideNominal95"] for record in rows)
            pair_rates=[]
            for pair in range(rosters[group]["pairs"]):
                matched=[record for record in rows if record["pair"]==pair]
                pair_total=sum(record["nativeDisjointSums"] for record in matched)
                pair_rates.append(sum(record["models"][name]["outsideNominal95"] for record in matched)/pair_total
                                  if pair_total else None)
            models[name]=dict(medianAbsoluteVarianceError=float(np.median(errors)),
                p95AbsoluteVarianceError=float(np.quantile(errors,.95)),fractionOutsideNominal95=count/total,
                pairOutsideNominal95Fractions=pair_rates)
        summary[group][phase]=dict(phaseXY=plan["phaseXY"][phase],pairedTiles=len(rows),sums=total,models=models)
    archive=gzip.compress(encode(detail),compresslevel=9,mtime=0)
    output.mkdir()
    with (output/"tutti-gli-esiti.json.gz").open("xb") as stream:
        stream.write(archive)
    with (output/"riscontro.json").open("xb") as stream:
        stream.write(encode(dict(schema="BKL046_CANON_IC1805_ABSOLUTE_NOISE_HELD_PAIR_RESULT_V1",protocolSha256=PIN,
            rosters=rosters,pairedTileBandPhaseCases=len(detail),excluded=excluded,summary=dict(summary),
            detailedArchiveSha256=sha256(archive).hexdigest(),scientificClosures=0,nativeExecutions=0)))

if __name__=="__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
