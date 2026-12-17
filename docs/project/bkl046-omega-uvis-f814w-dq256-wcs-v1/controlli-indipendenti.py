"""Select comparison events from long FLC data before looking at either mask."""
from collections import Counter, defaultdict
import csv
from contextlib import ExitStack
from hashlib import file_digest
import json
from pathlib import Path
from runpy import run_path
import sys

base = Path(__file__).resolve().parent
source = Path(r"O:\BKL046-UVIS-F814W-replica-archivio-v1")
supplement = Path(r"O:\BKL046-UVIS-F814W-omega-FPR-v1\omega-gaia-fpr-subset.csv")
loader = run_path(str(source/"verifica-carica-omega-uvis.py"))
ast = loader["prior"]["ast"]
np, fits, WCS, Time = (ast[k] for k in ("np", "fits", "WCS", "Time"))
margin = 32
limit = 256
ring = tuple((dy,dx) for dy in (-1,0,1) for dx in (-1,0,1) if (dy,dx) != (0,0))

def digest(path):
    with path.open("rb") as f:
        return file_digest(f, "sha256").hexdigest()

def pinned(path, sha):
    assert digest(path)==sha, path
    return path

def put(path, rows, verify):
    payload=(json.dumps(rows,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    if verify:
        assert path.read_bytes()==payload
    else:
        with path.open("xb") as f:
            f.write(payload)

def gaia_grid(pos, mag):
    grid=defaultdict(list)
    for x,y in pos[np.isfinite(pos).all(axis=1)&(mag<=19.5)]:
        grid[(int(x//8),int(y//8))].append((x,y))
    return grid

def excludes(grid,x,y):
    j,k=x//8,y//8
    return any((gx-x)**2+(gy-y)**2 <= 64
               for a in range(j-1,j+2) for b in range(k-1,k+2)
               for gx,gy in grid.get((a,b),()))

def blocks(array, start, stop, width, dy, dx):
    return array[start+dy:stop+dy,margin+dx:width-margin+dx]

def peak_rows(q):
    sci,dq,err,_,grid=q
    height,width=sci.shape
    for start in range(margin,height-margin,96):
        stop=min(start+96,height-margin)
        center=blocks(sci,start,stop,width,0,0)
        uncertainty=blocks(err,start,stop,width,0,0)
        flags=blocks(dq,start,stop,width,0,0)
        adjacent=np.stack([blocks(sci,start,stop,width,dy,dx) for dy,dx in ring])
        usable=np.isfinite(center)&np.isfinite(uncertainty)&(uncertainty>0)&np.isfinite(adjacent).all(axis=0)
        usable &= np.isin(flags & 0xEFFF, [0,64]) & (center>=adjacent.max(axis=0))
        for dy,dx in ring:
            usable &= (blocks(dq,start,stop,width,dy,dx) & (256|2048))==0
        excess=center-np.median(adjacent,axis=0)
        for iy,ix in np.argwhere(usable & (excess>=20*uncertainty)):
            x,y=int(ix)+margin,int(iy)+start
            if not excludes(grid,x,y):
                yield x,y,float(excess[iy,ix]),float(excess[iy,ix]/uncertainty[iy,ix])

def peer_valid(data,x,y,sample_excess,scale,centers):
    sci,dq,err,_,grid=data
    height,width=sci.shape
    if not (margin<=x<width-margin and margin<=y<height-margin):
        return None
    grade=dq[y-1:y+2,x-1:x+2]
    if int(grade[1,1]) & 0xEFFF not in (0,64) or np.any(grade & (256|2048)):
        return None
    pixels=sci[y-1:y+2,x-1:x+2]
    if not np.isfinite(pixels).all() or not np.isfinite(err[y,x]) or not err[y,x]>0:
        return None
    delta=float(pixels[1,1]-np.median([pixels[1+dy,1+dx] for dy,dx in ring]))
    if delta*scale>=sample_excess/4 or excludes(grid,x,y):
        return None
    return dict(x=x,y=y, excess=delta, continuousXY=centers)

def choose(verify):
    inputs=base/"inputs.json"
    pins=json.loads(inputs.read_bytes())["frames"]
    orig=source/"riscontro-carica-omega-uvis-f814w.json"
    cfg=json.loads(orig.read_bytes())["effectiveProtocol"]
    _,values=ast["catalogue"](source/"gaia-uvis.csv",cfg)
    with supplement.open(newline="",encoding="utf-8") as stream:
        supplemental=np.array([[float(x[k]) if x[k] else np.nan for k in
               ("ra","dec","pmra","pmdec","ref_epoch","phot_g_mean_mag")]
               for x in csv.DictReader(stream) if float(x["phot_g_mean_mag"])<=19.5])
    roots=tuple(k for k,v in pins.items() if v["durationClass"]=="long")
    assert len(roots)==2
    with ExitStack() as stack:
        data={}
        for root in roots:
            row=pins[root]
            path=pinned(source/"flc"/row["file"],row["sha256"])
            h=stack.enter_context(fits.open(path,memmap=False))
            epoch=float(Time(h[0].header["EXPSTART"],format="mjd",scale="utc").tcb.jyear)
            ra,dec,mag,_=ast["sky"](values,epoch)
            ra0,dec0,pa,pd,ref,gm=supplemental.T
            valid_motion=np.isfinite(supplemental[:,:5]).all(axis=1)
            delta=epoch-ref
            ra_alt=np.where(valid_motion,ra0+delta*pa/(3.6e6*np.cos(np.deg2rad(dec0))),ra0)
            dec_alt=np.where(valid_motion,dec0+delta*pd/3.6e6,dec0)
            ra=np.concatenate((ra,ra_alt))
            dec=np.concatenate((dec,dec_alt))
            mag=np.concatenate((mag,gm))
            by_ext={}
            for ext in (1,2):
                w=WCS(h["SCI",ext].header,fobj=h)
                catalogue=np.array(w.all_world2pix(ra,dec,0,quiet=True)).T
                by_ext[ext]=(h["SCI",ext].data,np.asarray(h["DQ",ext].data,dtype=np.uint16),
                      h["ERR",ext].data,w,gaia_grid(catalogue,mag))
            data[root]=by_ext
        selected={}
        for root in roots:
            peer,=(x for x in roots if x!=root)
            scale=pins[root]["seconds"]/pins[peer]["seconds"]
            for ext,q in data[root].items():
                candidates=sorted(peak_rows(q),key=lambda r:(-r[3],r[1],r[0]))
                w=q[3]
                world=w.all_pix2world(np.array([r[:2] for r in candidates],dtype=float),0)
                assert len(world)>0
                projections={e:other[3].all_world2pix(world,0,quiet=True) for e,other in data[peer].items()}
                chosen=[]
                for i,(x,y,excess,score) in enumerate(candidates):
                    if any((x-r["x"])**2+(y-r["y"])**2<16 for r in chosen):
                        continue
                    matched=[]
                    for e,xy in projections.items():
                        uv=xy[i]
                        if np.isfinite(uv).all():
                            sample=peer_valid(data[peer][e],*map(int,np.rint(uv)),excess,scale,uv.tolist())
                            if sample is not None:
                                matched.append(dict(sample,ext=e))
                    if len(matched)==1:
                        chosen.append(dict(x=x,y=y,excess=excess,score=score,peer=matched[0]))
                    if len(chosen)>=limit:
                        break
                selected[f"{root}/SCI{ext}"]=dict(rawCandidates=len(candidates),peerRoot=peer,events=chosen)
    result=dict(protocolSha256=digest(base/"protocollo.json"), inputsSha256=digest(inputs),
                catalogueSha256=cfg["catalogueSha256"],crowdedCatalogueSha256=digest(supplement), sourceReportSha256=digest(orig),
                classificationUsesMasks=False, scientificClosures=0, selected=selected)
    path=base/"controlli-indipendenti.json"
    put(path,result,verify)
    print(json.dumps({key:len(value["events"]) for key,value in selected.items()}))

def measure(verify):
    path=base/"controlli-indipendenti.json"
    report=json.loads(path.read_bytes())
    assert digest(path)==json.loads((base/"protocollo.json").read_bytes())["controlSelectionSha256"]
    totals=Counter()
    results={}
    for name,group in report["selected"].items():
        root,ext=name.split("/SCI")
        leaf=f"{root}_sci{ext}_crmask.fits"
        masks=[]
        for role in ("control","candidate"):
            declared=json.loads((base/"esito-guest.json").read_bytes())["manifest"]
            name_on_disk=f"{role}-{leaf}"
            masks.append(fits.getdata(pinned(base/"export"/name_on_disk,declared[name_on_disk])))
        tallies=Counter()
        changed=[]
        for point in group["events"]:
            old,new=(int(mask[point["y"],point["x"]]) for mask in masks)
            assert old in (0,1) and new in (0,1)
            key=("retain" if old else "reject")+"To"+("Retain" if new else "Reject")
            tallies[key]+=1
            if new!=old:
                changed.append(dict(point,transition=key))
        assert sum(tallies.values())==len(group["events"])
        totals.update(tallies)
        results[name]=dict(tallies=tallies,changed=changed)
    result=dict(selectionSha256=digest(path), transientLikeCandidates=True, labelledGroundTruth=False,
                contingency=totals, results=results, scientificClosures=0)
    put(base/"riscontro-controlli-indipendenti.json",result,verify)
    print(json.dumps(totals))

if __name__=="__main__":
    assert sys.argv[1:] in (["select"],["select","--verify"],["measure"],["measure","--verify"])
    {"select":choose,"measure":measure}[sys.argv[1]](len(sys.argv)==3)

