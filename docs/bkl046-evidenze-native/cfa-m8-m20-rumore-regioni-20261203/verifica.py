"""Measure observational aperture-noise sensitivity to detector subregions."""
from hashlib import sha256
from pathlib import Path
import json
import sys

runtime, noise, stars_path, out=map(Path,sys.argv[1:])
sys.path.insert(0,str(runtime))
import numpy as np

def pinned(path,digest):
    raw=path.read_bytes()
    assert sha256(raw).hexdigest()==digest
    return raw

old=pinned(noise/"riscontro.json","218ffd7a24a87da24798e76ee6165f212b96029394a11cbcb89ff6425690b15b")
assert old==(noise/"replay-H.json").read_bytes()
summary=json.loads(old)
protocol=json.loads(pinned(noise/"protocollo.json","846cab84d678c6ba36f01d8fe2ffee89c33010294ca04d176f87df9dfe6b49b7"))
pinned(noise/"aperture_noise.py","a6b6c55f779053f64fc667f75d0703c28a306dcea4aab7b8f59d6cfb9ca6b88d")
stars=json.loads(pinned(stars_path,"29aec711f14fc71aae8936575243eec70cdca8271d53e95f7e6a35f3eef151d7"))
tracks=stars["completeTracks"]
coords={key:stars["referenceCandidates"][key]["xy"] for key in tracks}
assert len(coords)==54
mx,my=np.median(list(coords.values()),axis=0)
labels={key:("E" if x>=mx else "W")+("+" if y>=my else "-") for key,(x,y) in coords.items()}
assert len(set(labels.values()))==4
radius=protocol["windowRadius"]
xx,yy=np.meshgrid(np.arange(-radius,radius+1),np.arange(-radius,radius+1))
edge=np.maximum(abs(xx),abs(yy))==radius

def statistic(values,w):
    shape=values.shape
    flat=values.reshape(shape[0],-1,shape[-1])
    projections=flat@w
    full=np.std(projections,axis=0,ddof=1).reshape(shape[1:3])
    diag=np.sqrt(np.var(flat,axis=0,ddof=1)@(w*w)).reshape(shape[1:3])
    assert np.all(diag>0)
    return full,diag

rows=[]
for parity,base in summary["summary"].items():
    records=[row for row in summary["rows"] if row["parity"]==parity]
    assert len(records)==base["retainedWindows"]
    assert len({(row["id"],tuple(row["offset"])) for row in records})==len(records)
    values=np.asarray([row["residuals"] for row in records])
    assert values.shape[1:]==(3,2,49) and np.isfinite(values).all()
    blocks=np.array([labels[row["id"]] for row in records])
    for side in protocol["coreSides"]:
        core=(abs(xx)<=side//2)&(abs(yy)<=side//2)
        w=(core-edge*core.sum()/edge.sum()).ravel()
        for region in ("ALL",*sorted(set(labels.values()))):
            subset={"all":np.ones(len(values),dtype=bool)} if region=="ALL" else {
                "omit":blocks!=region,"only":blocks==region}
            for selection,mask in subset.items():
                assert mask.sum()>40
                full,diag=statistic(values[mask],w)
                if selection=="all":
                    for i, method in enumerate(protocol["methods"]):
                        for k in (0,1):
                            old_base=base["byCoreSide"][str(side)][method][k]
                            assert abs(full[i,k]-old_base["apertureStdAdu"])<2e-8
                            assert abs(diag[i,k]-old_base["diagonalStdAdu"])<2e-8
                rows.append(dict(parity=parity,side=side,region=region,selection=selection,
                                 windows=int(mask.sum()),
                                 tracks=len({row["id"] for row,use in zip(records,mask,strict=True) if use}),
                                 std=full.tolist(),varianceInflation=((full/diag)**2).tolist(),
                                 bilinearVsDrop1=(full[2]/full[0]).tolist(),
                                 bilinearVsDrop07=(full[2]/full[1]).tolist()))
assert len(rows)==72
with out.open("x",encoding="utf-8",newline="\n") as f:
    json.dump(dict(schema="BKL046_CFA_EMPIRICAL_APERTURE_NOISE_REGIONS_V1",
                   inputSha256=sha256(old).hexdigest(),methods=protocol["methods"],observationalReceipt=True,
                   singleFieldAndSharedPoseSplits=True,groupedByDetectorCoordinates=True,
                   independentFieldValidation=False,matchedEffectiveResolution=False,rows=rows,
                   nativeExecutions=0),
              f,sort_keys=True,indent=2,allow_nan=False)
    f.write("\n")
