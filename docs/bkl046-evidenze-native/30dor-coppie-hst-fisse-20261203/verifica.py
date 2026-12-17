"""Use fixed HST exposure pairs on the common, masked angular grid."""
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import sys

runtime, archive, muse, hst, decam, gaia, output = map(Path, sys.argv[1:])
parent=archive.parent/"BKL046-30Dor-copertura-due-epoche-20261203"
src=parent/"verifica.py"

def pinned(path,digest):
    raw=path.read_bytes()
    assert sha256(raw).hexdigest()==digest
    return raw

raw=pinned(src,"bec7d5417a5e908a4bfd9ed7f5ba5a9d8cf7a8a48b2a435da736ef578bf407f8")
prior=json.loads(pinned(parent/"riscontro.json",
                       "b4a5af7790b4eedef958b31fcddd414eae0a6b3628e97f38273c0dc936353902"))
head, stop, _=raw.decode().partition('with output.open("x",encoding="utf-8",newline="\\n") as stream:')
assert stop
needle='            maps[name]=np.isfinite(hit[0])|np.isfinite(hit[1])'
assert head.count(needle)==1
head=head.replace(needle,needle+"\n"+
    "            assert not np.any(np.isfinite(hit[0])&np.isfinite(hit[1]))\n"+
    "            flux[name]=np.where(np.isfinite(hit[0]),hit[0],hit[1])")
flux={}
s={"__file__":str(src),"flux":flux}
exec(compile(head,str(src),"exec"),s)
assert s["results"]==prior["rows"]
np,rad,smooth,clear=(s[key] for key in ("np","rad","smooth","clear"))
epochs=s["epochs"]
first=sorted(key for key,item in epochs.items() if item["group"]=="discovery")
second=sorted(key for key,item in epochs.items() if item["group"]=="reserved")
assert len(first)==len(second)==4
tiles=s["scope0"]["decam_values"]
rows=[]
for i,patch in enumerate(s["scope0"]["patches"]):
    maps={key:value[i].reshape(rad.shape) for key,value in {**flux,**tiles}.items()}
    for width in s["scope"]["widths"]:
        work={key:smooth(image,clear[i]&np.isfinite(image),width) for key,image in maps.items()}
        for a,b in product(first,second):
            images={key:work[key] for key in (a,b,*tiles)}
            support=np.logical_and.reduce([np.isfinite(image) for image in images.values()])
            for radius in s["scope"]["p"]["radiiArcsec"]:
                ap=rad<=radius
                ring=(rad>=s["scope"]["start"])&(rad<=s["scope"]["end"])
                chosen_ap,chosen_ring=ap&support,ring&support
                fraction=[float(chosen_ap.sum()/ap.sum()),float(chosen_ring.sum()/ring.sum())]
                row=dict(pixel=patch["musePixel"],radius=radius,width=width,
                         exposures=[a,b],support=fraction)
                rows.append(row)
                if min(fraction)<s["scope"]["p"]["minimumCommonFraction"]:
                    row["state"]="INSUFFICIENT_COMMON_SUPPORT"
                    continue
                row["state"]="EVALUATED"
                row["contrast"]={key:float(np.mean(image[chosen_ap])-np.median(image[chosen_ring]))
                                 for key,image in images.items()}
assert len(rows)==768
with output.open("x",encoding="utf-8",newline="\n") as stream:
    json.dump(dict(schema="BKL046_30DOR_FIXED_HST_PAIRS_V1",rows=rows,
                   prevCoverageExactlyReplayed=True,heldOutProgram=False,
                   psfMatchingPerformed=False,absolutePhotometryQualified=False,nativeExecutions=0),
              stream,sort_keys=True,indent=2,allow_nan=False)
    stream.write("\n")
