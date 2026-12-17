"""Measure geometry and DQ coverage of archived independent HST epochs."""
from hashlib import sha256
import json
from pathlib import Path
import sys

runtime, archive, muse, hst, decam, gaia, output = map(Path, sys.argv[1:])
root=archive.parent
src=root/"BKL046-30Dor-risoluzione-contrasto-20261203"/"verifica.py"

def pinned(path,digest):
    raw=path.read_bytes()
    assert sha256(raw).hexdigest()==digest
    return raw

raw=pinned(src,"7d6ca3f3567beaa9380ecdfd044694edf4cfd432cf628daaa74314cb9aebdd23").decode()
prior=json.loads(pinned(src.parent/"riscontro.json",
                        "e03a8229076e54ea585efc9e98be0a426f0738fb6d476d47c4254906f077ac86"))
head, stop, _=raw.partition('with output.open("x",encoding="utf-8",newline="\\n") as stream:')
assert stop
scope={"__file__":str(src)}
exec(compile(head,str(src),"exec"),scope)
assert scope["rows"]==prior["rows"]
np, fits, WCS=(scope["scope"][x] for x in ("np","fits","WCS"))
scope0=scope["scope"]
earlier=root/"BKL046-F656N-verifica-visite-30Dor-v702"
old=json.loads(pinned(earlier/"ingressi.json",
                       "c5419d69f1aabe4417484538b33470a2d75dcb410f6b9a10addcf77512ad2b8c"))
maps={}
epochs={}
for folder, rows, epoch in ((root,old,"discovery"),(hst,scope0["hst_rows"],"reserved")):
    for item in rows:
        path=scope0["file_pin"](folder,item,"file")
        with fits.open(path,memmap=False) as hdus:
            header=hdus[0].header
            assert header["FILTER"]=="F656N" and header["PROPOSID"]==11360
            name=item["root"]
            epochs[name]=dict(group=epoch,dateObs=header["DATE-OBS"],expstart=header["EXPSTART"])
            hit=[]
            for sci in (hdu for hdu in hdus if hdu.name=="SCI"):
                dq=hdus["DQ",sci.ver]
                hit.append(scope0["sample"](WCS(sci.header,hdus).celestial,sci.data,dq.data,header["EXPTIME"]))
            assert len(hit)==2
            # This is a union of support from both chips of one exposure. It does not stack flux.
            maps[name]=np.isfinite(hit[0])|np.isfinite(hit[1])

rad, clear, smooth=(scope[key] for key in ("rad","clear","smooth"))
results=[]
for i,patch in enumerate(scope0["patches"]):
    for width in scope["widths"]:
        decam_ok=np.logical_and.reduce([
            np.isfinite(smooth(data[i].reshape(rad.shape),np.isfinite(data[i].reshape(rad.shape))&clear[i],width))
            for data in scope0["decam_values"].values()])
        per_epoch={}
        for epoch in ("discovery","reserved"):
            valid=[]
            for key, masks in maps.items():
                if epochs[key]["group"]==epoch:
                    mask=masks[i].reshape(rad.shape)&clear[i]
                    valid.append(np.isfinite(smooth(np.ones_like(rad),mask,width)))
            assert len(valid)==4
            per_epoch[epoch]=np.sum(valid,axis=0)
        for radius in scope["p"]["radiiArcsec"]:
            ap=rad<=radius
            ring=(rad>=scope["start"])&(rad<=scope["end"])
            def measure(mask):
                return [float((mask&ap).sum()/ap.sum()),float((mask&ring).sum()/ring.sum())]
            results.append(dict(pixel=patch["musePixel"],radius=radius,width=width,
                                discoveryTwoAndDecam=measure(decam_ok&(per_epoch["discovery"]>=2)),
                                reservedTwoAndDecam=measure(decam_ok&(per_epoch["reserved"]>=2)),
                                oneEachGroupAndDecam=measure(decam_ok&(per_epoch["discovery"]>=1)&(per_epoch["reserved"]>=1)),
                                bothGroupsTwoAndDecam=measure(decam_ok&(per_epoch["discovery"]>=2)&(per_epoch["reserved"]>=2))))
assert len(results)==48
with output.open("x",encoding="utf-8",newline="\n") as stream:
    json.dump(dict(schema="BKL046_30DOR_TWO_GROUP_COVERAGE_DIAGNOSTIC_V1",poses=epochs,
                   rows=results,baselineExactlyReplayed=True,coverageOnly=True,
                   scientificIndependenceQualified=False,nativeExecutions=0),
              stream,sort_keys=True,indent=2,allow_nan=False)
    stream.write("\n")
