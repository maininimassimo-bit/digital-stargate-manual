"""Attribute common-support losses without changing any photometric scores."""
from hashlib import sha256
import json
from pathlib import Path
import sys

runtime, archive, muse, hst, decam, gaia, output = map(Path, sys.argv[1:])
assert len(sys.argv)==8
parent = archive.parent / "BKL046-30Dor-risoluzione-contrasto-20261203"
src = parent/"verifica.py"

def pinned(path,digest):
    raw=path.read_bytes()
    assert sha256(raw).hexdigest()==digest
    return raw

raw=pinned(src,"7d6ca3f3567beaa9380ecdfd044694edf4cfd432cf628daaa74314cb9aebdd23")
previous=json.loads(pinned(parent/"riscontro.json",
                           "e03a8229076e54ea585efc9e98be0a426f0738fb6d476d47c4254906f077ac86"))
head, stop, _=raw.decode().partition('with output.open("x",encoding="utf-8",newline="\\n") as stream:')
assert stop
needle='            rows.append(row)'
assert head.count(needle)==1
head=head.replace(needle,needle+"\n"+
    "            causes.append(attribute(patch,r,fwhm,a,b,ap,ring,maps,blurred,clear[i]))")
causes=[]
scope={"__file__":str(src),"causes":causes}

def attribute(patch,r,fwhm,a,b,ap,ring,maps,blurred,star_clear):
    np=scope["np"]
    clear={key:np.isfinite(image) for key,image in blurred.items()}
    names=list(clear)
    hst=set(scope["scope"]["hst_values"])
    decam=set(scope["scope"]["decam_values"])

    def intersection(keys):
        return np.logical_and.reduce([clear[key] for key in keys])

    def support(mask):
        return [float(np.count_nonzero(mask&ap)/np.count_nonzero(ap)),
                float(np.count_nonzero(mask&ring)/np.count_nonzero(ring))]

    all_valid=intersection(names)
    assert np.array_equal(a,all_valid&ap) and np.array_equal(b,all_valid&ring)
    no_stars=np.ones_like(star_clear)
    smooth=scope["smooth"]
    no_stellar_mask=np.logical_and.reduce(
        [np.isfinite(smooth(image,np.isfinite(image)&no_stars,fwhm)) for image in maps.values()])
    stellar_only=np.isfinite(smooth(np.ones_like(star_clear,dtype=float),star_clear,fwhm))
    any_hst=np.logical_or.reduce([clear[key] for key in hst])
    return dict(pixel=patch["musePixel"],radius=r,width=fwhm,
                observed=support(all_valid), hstOnly=support(intersection(hst)),
                decamOnly=support(intersection(decam)),
                starMaskOnly=support(stellar_only),
                allImagesWithoutStarMask=support(no_stellar_mask),
                bothDecamAtLeastOneHst=support(intersection(decam)&any_hst),
                removeOneImage={key:support(intersection(k for k in names if k!=key))
                                for key in names})

scope["attribute"]=attribute
exec(compile(head,str(src),"exec"),scope)
assert scope["rows"]==previous["rows"]
assert len(causes)==48
with output.open("x", encoding="utf-8", newline="\n") as stream:
    json.dump(dict(schema="BKL046_30DOR_RESOLUTION_SUPPORT_ATTRIBUTION_V1",
                   baselineExactlyReplayed=True, rows=causes, threshold=.5,
                   noAlternativePhotometricScores=True, nativeExecutions=0),
              stream,sort_keys=True,indent=2,allow_nan=False)
    stream.write("\n")
