"""Audit Bayer coverage with dark-trained masks and inverse variance weights."""
from hashlib import file_digest,sha256
from io import BytesIO
from itertools import product
import json
import os
from pathlib import Path
import sys
from zipfile import ZipFile

protocol, measured, capture, stellar, wheel, vc, deps, output=map(Path,sys.argv[1:])
dlls=[os.add_dll_directory(str(wheel/"rawpy")),os.add_dll_directory(str(vc))]
sys.path[:0]=[str(wheel),str(deps)]
import numpy as np
import rawpy

assert (np.__version__,rawpy.__version__,tuple(rawpy.libraw_version))==("2.3.5","0.25.1",(0,21,4))
raw=protocol.read_bytes()
plan=json.loads(raw)


def checked(path,pin):
    with path.open("rb") as f:
        assert file_digest(f,"sha256").hexdigest()==pin,path
    return path


def load(path,pin):
    return json.loads(checked(path,pin).read_bytes())


with ZipFile(checked(measured,plan["measuredArchiveSha256"])) as z:
    payload=z.read("riscontro-1.json")
    assert payload==z.read("riscontro-2.json")
    prior=json.loads(payload)
cat=load(capture/"riscontro.json",plan["captureReceiptSha256"])
stars=load(stellar,plan["stellarReceiptSha256"])
source=checked(capture/"HeartNebula.zip",plan["rawZipSha256"])
sites=np.array([[0,0],[1,0],[0,1],[1,1]])
widths=[1.,.7]
ref=2*np.asarray(stars["referenceCoordinatesBinned"])+.5
specifications=[]
all_coordinates=[]
for row in prior["results"]:
    origin=2*np.floor(ref[row["referenceOrdinal"]]/2).astype(int)
    targets=origin+sites
    channels=origin+sites
    plan_row=[]
    for half in row["observationsByHalf"]:
        shifts=np.asarray([sample["shift"] for sample in half])
        expected=targets[None,None,:,:]+shifts[:,None,None,:]
        coords=channels[None,:,None,:]+2*np.rint((expected-channels[None,:,None,:])/2).astype(int)
        delta=np.abs(expected-coords)
        assert np.all(delta<=1+1e-12)
        assert np.all(coords>=0) and np.all(coords<[3908,2602])
        assert np.all(coords%2==sites[None,:,None,:])
        points=coords.reshape(-1,2)
        all_coordinates.append(points)
        plan_row.append((len(half),delta))
    specifications.append(plan_row)
coords,inverse=np.unique(np.vstack(all_coordinates),axis=0,return_inverse=True)
assert len(coords)>100
x,y=coords.T
parity=x%2+2*(y%2)
dark=sorted(cat["inputs"]["darks"],key=lambda x:x["dateTimeOriginal"])
assert len(dark)==17 and len({r["dateTimeOriginal"] for r in dark})==17
assert all(r["iso"]==800 and r["secondsNumerator"]/r["secondsDenominator"]==60 for r in dark+cat["inputs"]["lights"])
observed=[]
with ZipFile(source) as bundle:
    for info in dark:
        data=bundle.read(info["member"])
        assert sha256(data).hexdigest()==info["sha256"]
        with rawpy.imread(BytesIO(data)) as frame:
            image=frame.raw_image_visible
            black=frame.raw_image
            assert image.shape==(2602,3908) and frame.raw_pattern.tolist()==[[0,1],[3,2]]
            assert (frame.sizes.top_margin,frame.sizes.left_margin)==(18,30)
            offsets=[]
            for ox,oy in sites:
                offset=np.mean([np.median(black[18+oy:2620:2,a+ox:b:2]) for a,b in ((4,16),(16,28))])
                offsets.append(offset)
            observed.append(image[y,x].astype(float)-np.asarray(offsets)[parity])
matrix=np.asarray(observed)
training,held=matrix[::2],matrix[1::2]
assert (len(training),len(held))==(9,8)


def center_scale(values,axis=0):
    c=np.median(values,axis=axis,keepdims=True)
    s=1.4826*np.median(np.abs(values-c),axis=axis)
    return np.squeeze(c,axis=axis),s


level,sd=center_scale(training)
held_level,held_sd=center_scale(held)
accepted=np.ones(len(coords),dtype=bool)
scale_weight=np.ones(len(coords))
defects=[]
for k,label in enumerate(("R","G1","G2","B")):
    pick=parity==k
    median_level,spread=center_scale(level[pick])
    median_sd=float(np.median(sd[pick]))
    assert median_sd>0
    hot_limit=float(median_level+max(20,8*spread))
    noisy_limit=max(8,2.5*median_sd)
    hot=level[pick]>hot_limit
    noisy=sd[pick]>noisy_limit
    trained=hot|noisy
    held_bad=(held_level[pick]>hot_limit)|(held_sd[pick]>noisy_limit)
    accepted[pick]=~trained
    clipped_sd=np.maximum(sd[pick],median_sd/2)
    scale_weight[pick]=np.clip((median_sd/clipped_sd)**2,.25,4.)
    defects.append(dict(parity=label,distinctPixels=int(pick.sum()),hotLimitAdu=hot_limit,noisyLimitAdu=noisy_limit,
                        medianTrainSigmaAdu=median_sd,trainHot=int(hot.sum()),trainNoisy=int(noisy.sum()),
                        trainExcluded=int(trained.sum()),heldExcluded=int(held_bad.sum()),both=int((trained&held_bad).sum()),
                        heldSigmaByTrainingQuartile=[
                            dict(pixels=len(ids),medianAdu=float(np.median(held_sd[pick][ids])))
                            for ids in np.array_split(np.argsort(sd[pick],kind="stable"),4)
                        ]))


def support(w):
    count=(w>1e-12).sum(axis=0)
    total=w.sum(axis=0)
    squares=(w*w).sum(axis=0)
    n_eff=np.divide(total*total,squares,out=np.zeros_like(total),where=squares>0)
    share=np.divide(w.max(axis=0),total,out=np.zeros_like(total),where=total>0)
    return dict(n=float(n_eff.min()),positive=int(count.min()),maxShare=float(share.max()))


results=[]
cursor=0
for row,spec in zip(prior["results"],specifications,strict=True):
    entries={str(w):{k:[] for k in ("geometry","masked","weighted")} for w in widths}
    removed=0
    for half,(length,distance) in enumerate(spec):
        stop=cursor+length*16
        index=inverse[cursor:stop].reshape(length,4,4)
        cursor=stop
        for width in widths:
            w=np.prod(np.clip((1+width)/2-distance,0,width),axis=-1)
            assert np.allclose(w.sum(axis=-1),width**2,atol=2e-12,rtol=0)
            baseline=support(w)
            previous=row["perWidth"][str(width)]["observed"][half]
            assert baseline["positive"]==previous["positive"]
            for key in ("n","maxShare"):
                assert np.isclose(baseline[key],previous[key],atol=1e-11,rtol=0)
            masked=w*accepted[index]
            weighted=masked*scale_weight[index]
            entries[str(width)]["geometry"].append(baseline)
            entries[str(width)]["masked"].append(support(masked))
            entries[str(width)]["weighted"].append(support(weighted))
        removed+=int((~accepted[index]).sum())
    results.append(dict(referenceOrdinal=row["referenceOrdinal"],entries=entries,excludedPixelAssignments=removed))
assert cursor==len(inverse)
summary=[]
for width in widths:
    group=dict(width=width)
    for scenario in ("geometry","masked","weighted"):
        halves=[r["entries"][str(width)][scenario] for r in results]
        worst=np.asarray([min(h["n"] for h in hs) for hs in halves])
        passes=worst>=2-1e-12
        if scenario=="geometry":
            gate=passes
        group[scenario]=dict(sufficient=int(passes.sum()),noCoverage=sum(min(h["positive"] for h in hs)==0 for hs in halves),
                             lost=int((gate&~passes).sum()),gained=int((~gate&passes).sum()),
                             medianWorst=float(np.median(worst)))
    summary.append(group)
report=dict(schema=plan["schema"],protocolSha256=sha256(raw).hexdigest(),defects=defects,summary=summary,
            distinctPixels=len(coords),trainDarks=len(training),heldDarks=len(held),stars=len(results),results=results,
            nativeExecutions=0,scientificClosures=0)
with output.open("x",encoding="utf-8",newline="\n") as f:
    json.dump(report,f,indent=2,sort_keys=True,allow_nan=False)
    f.write("\n")
print(json.dumps(dict(summary=summary,defects=defects,distinctPixels=len(coords))))
