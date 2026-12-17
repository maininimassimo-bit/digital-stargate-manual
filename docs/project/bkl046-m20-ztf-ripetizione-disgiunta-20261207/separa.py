"""Audit whether disjoint ZTF visit groups can repeat the M20 diffuse measurement."""
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import sys


DRIVER="BKL046-M20-ZTF-VPHAS-Confronto-Diffuso-20261207/confronta.py"
BASE="BKL046-M20-ZTF-VPHAS-Confronto-Diffuso-20261207/riscontro.json"
PINS={
    DRIVER:"97624863616ff82c8d1a677d89b4988751eeddee766306635b86dad6520b7a05",
    BASE:"2cacc099c2166ff09e66f4514824aee4726dfc3d01a732ce28c20cee5f9a1475",
}
MIN=250


def need(condition,message):
    if not condition:
        raise ValueError(message)


def pinned(root,file):
    raw=(root/file).read_bytes()
    need(sha256(raw).hexdigest()==PINS[file],"SOURCE:"+file)
    return raw


def patch(source,old,new):
    need(source.count(old)==1,"INTERFACE:"+old)
    return source.replace(old,new)


def audit(np,x,y,cells,coarse,shassa,bands,flux,grey,usable,ids,evaluate):
    order=np.argsort(np.asarray(ids))
    years=np.array([ids[i][:4] for i in order])
    need(len(ids)==18 and set(years)=={"2018","2019"} and len(shassa)==252 and int(usable.sum())==15198,
         "FIXED_DIFFUSE_SUPPORT")
    bits=np.left_shift(np.uint32(1),np.arange(len(ids),dtype=np.uint32))
    active=np.isfinite(flux[order][:,cells,:]) & usable[cells][None,:,:]
    words=np.sum(active.astype(np.uint32)*bits[:,None,None],axis=0,dtype=np.uint32)
    groups=[]
    for tail in combinations(range(1,len(ids)),8):
        members=(0,*tail)  # Enumerate each unordered 9/9 split once.
        from2018=int(np.count_nonzero(years[list(members)]=="2018"))
        if from2018==4:  # Both groups contain four visits from 2018 and five from 2019.
            groups.append(sum(int(bits[i]) for i in members))
    need(len(groups)==8820,"BALANCED_PARTITION_ROSTER")
    counts=[]
    # Enumerate coverage without exposing intensities to partition selection.
    for start in range(0,len(groups),128):
        chunk=np.asarray(groups[start:start+128],dtype=np.uint32)
        intersections=chunk[:,None,None]&words[None,:,:]
        shared=(intersections!=0)&(intersections!=words[None,:,:])
        pass_cell=shared.sum(axis=2)>=20
        supported=np.zeros((len(chunk),len(shassa)),dtype=bool)
        for pos,slots in enumerate(pass_cell):
            supported[pos,coarse[slots]]=True
        counts.extend(supported.sum(axis=1).tolist())

    # Ordered generation resolves ties by the lexicographically earliest chronological roster.
    best_index=int(np.argmax(counts))
    best=groups[best_index]
    interleaved=sum(int(bits[i]) for i in range(0,len(ids),2))
    need(interleaved in groups,"PREFROZEN_ALTERNATING_SPLIT")

    def selection(word):
        intersection=words&np.uint32(word)
        shared=(intersection!=0)&(intersection!=words)
        keep=shared.sum(axis=1)>=20
        cached,coarse_inverse=np.unique(coarse[keep],return_inverse=True)
        return shared,keep,cached,coarse_inverse

    def describe(word,expected):
        shared,keep,cached,inverse=selection(word)
        need(len(cached)==expected,"PARTITION_COVERAGE")
        left=[int(order[i]) for i,b in enumerate(bits) if word&int(b)]
        right=[int(order[i]) for i,b in enumerate(bits) if not word&int(b)]
        summaries=dict(shassaPixels=len(cached),cells=int(keep.sum()),samples=int(shared[keep].sum()),
                       visits=[[ids[i] for i in part] for part in (left,right)],
                       status="INSUFFICIENT_SHARED_SUPPORT" if len(cached)<MIN else "MEASURED")
        if len(cached)>=MIN:
            available=np.zeros_like(usable)
            available[cells[keep]]=shared[keep]
            summaries["measurements"]=[
                evaluate(np,x,y,cells[keep],inverse,shassa[cached],bands,flux[part],grey[part],
                         available,[ids[i] for i in part]) for part in (left,right)
            ]
        return summaries

    return dict(partitions=len(groups),partitionsAtOrAboveThreshold=sum(c>=MIN for c in counts),
                shassaPixelHistogram={str(k):counts.count(k) for k in sorted(set(counts))},
                maxCoverage=describe(best,counts[best_index]),
                chronologicalAlternation=describe(interleaved,counts[groups.index(interleaved)]))


def main(root,work,assets,archive):
    source=pinned(root,DRIVER).decode("utf-8-sig")
    previous=json.loads(pinned(root,BASE))
    evidence={}
    def collect(np,x,y,cells,coarse,shassa,bands,flux,grey,usable,ids,review):
        evidence.update(audit(np,x,y,cells,coarse,shassa,bands,flux,grey,usable,ids,review))

    # Only each subpanel is allowed one member at a shared sample. The pair still requires two.
    source=patch(source,"def evaluate(np,x,y,cells,coarse,shassa,bands,flux,grey,usable,ids):",
        "def evaluate(np,x,y,cells,coarse,shassa,bands,flux,grey,usable,ids,min_visits=2):")
    source=patch(source,"need((valid_count>=2).all()","need((valid_count>=min_visits).all()")
    hook="            metrics=evaluate(np,xs,ys,kept,slot,shassa,bands,flux,grey,usable,ids)"
    source=patch(source,hook,hook+"\n"
        "            collect(np,xs,ys,kept,slot,shassa,bands,flux,grey,usable,ids,\n"
        "                    lambda *args: evaluate(*args,min_visits=1))")
    scope=dict(__name__="m20_partition",collect=collect)
    exec(compile(source,str(root/DRIVER),"exec"),scope)
    actual=scope["main"](root,work,assets,archive)
    need(actual==previous and len(evidence)>0,"DIFFUSE_REPLAY")
    return dict(schema="BKL046_M20_DISJOINT_VISIT_REPEAT_4ARCSEC_V1",pins=PINS,
                minimumShassaPixels=MIN,selectionUsedFlux=False,sharedVphasAndShassaReference=True,
                referenceFluxIsAbsolute=False,result=evidence,scientificClosures=0,nativeExecutions=0)


if __name__=="__main__":
    report=main(*(Path(item) for item in sys.argv[1:5]))
    with Path(sys.argv[5]).open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")
