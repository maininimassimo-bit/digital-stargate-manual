from contextlib import ExitStack
from collections import defaultdict
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
from runpy import run_path
import sys

base = Path(__file__).resolve().parent
source = Path(r"O:\BKL046-Omega-veto-iniezioni-drizzle-v1")
prior = Path(r"O:\BKL046-NGC2808-fotometria-cieca-v1")
reference = Path(r"O:\BKL046-UVIS-F814W-omega-dq256-wcs-v2")
frames_root = Path(r"O:\BKL046-UVIS-F814W-omega-WCS-FITS-v1\registered")
modes = ("original", "recomputed", "nearest", "four")

def check(path,pin):
    assert sha256(path.read_bytes()).hexdigest()==pin, path
    return path

def read(path):
    return json.loads(path.read_bytes().decode("utf-8-sig"))

def populate(stack, lib, replay, applications, inputs):
    np, fits = lib["np"], lib["fits"]
    wcs_class = lib["lib"]["WCS"]
    grouped=defaultdict(list)
    for row in applications:
        grouped[row["root"],row["ext"]].append(row)
    result={}
    for root,record in inputs["frames"].items():
        if record["durationClass"]!="long":
            continue
        path=lib["ensure"](frames_root/record["file"],record["sha256"])
        image=stack.enter_context(fits.open(path,memmap=False))
        for ext in (1,2):
            sci=image["SCI",ext]
            leaf=f"{root}_sci{ext}_crmask.fits"
            mask_path=lib["ensure"](source/"export"/("injected-"+leaf),replay["injectedMaskSha256"][leaf])
            dq=np.asarray(image["DQ",ext].data,dtype=np.uint16)
            mask=fits.getdata(mask_path)
            original_mask=fits.getdata(lib["ensure"](reference/"export"/("candidate-"+leaf),replay["baselineMaskSha256"][leaf]))
            assert original_mask.shape==mask.shape and set(np.unique(original_mask))=={0,1}
            assert mask.shape==sci.shape==dq.shape and set(np.unique(mask))=={0,1}
            valid=(np.isin(dq & 0xEFFF,[0,64]))
            result[root,ext]=dict(original=sci.data,scene=lib["observed_image"](sci.data,grouped[root,ext]),
                wcs=wcs_class(sci.header,fobj=image),dq=dq,mask=mask,originalMask=original_mask,valid=valid,
                peerGood=valid&(mask==1),error=image["ERR",ext].data,seconds=record["seconds"])
    assert len(result)==4
    return result

def neighborhoods(lib,frame,y,x):
    np=lib["np"]
    center=frame["scene"][y,x]
    surrounds=lib["sample"](frame["scene"],y,x,lib["ring"])
    finite=np.isfinite(center)&np.isfinite(surrounds).all(axis=1)
    excess=center-np.median(surrounds,axis=1)
    return excess, center>=np.max(surrounds,axis=1), finite

def build_masks(lib, key, frames):
    np=lib["np"]
    root,ext=key
    frame=frames[key]
    peer,={k[0] for k in frames if k[0]!=root}
    twins={i:frames[peer,i] for i in (1,2)}
    nearest=frame["mask"].copy()
    four=frame["mask"].copy()
    h,w=nearest.shape
    wanted=(nearest==0)&np.isin(frame["dq"],[0,64])
    y,x=np.nonzero(wanted[1:h-1,1:w-1])
    y+=1
    x+=1
    covered=finite_count=0
    for start in range(0,len(y),8192):
        yy,xx=y[start:start+8192],x[start:start+8192]
        sky=frame["wcs"].all_pix2world(np.column_stack((xx,yy)),0)
        positions={}
        valid={}
        for i,twin in twins.items():
            xy=twin["wcs"].all_world2pix(sky,0,quiet=True)
            hh,ww=twin["scene"].shape
            positions[i]=xy
            valid[i]=np.isfinite(xy).all(axis=1)&(xy[:,0]>=4)&(xy[:,0]<ww-5)&(xy[:,1]>=4)&(xy[:,1]<hh-5)
        for i,twin in twins.items():
            match=valid[i]&~valid[3-i]
            covered+=int(match.sum())
            if not match.any():
                continue
            cy,cx=yy[match],xx[match]
            xy=positions[i][match]
            px,py=np.rint(xy).astype(int).T
            x0,y0=np.floor(xy).astype(int).T
            central,local,finite=neighborhoods(lib,frame,cy,cx)
            other,_,peer_finite=neighborhoods(lib,twin,py,px)
            sigma=frame["error"][cy,cx]
            numeric=finite&peer_finite&np.isfinite(sigma)&(sigma>0)
            finite_count+=int(numeric.sum())
            veto=local&(central>=20*sigma)&(other*frame["seconds"]/twin["seconds"]<central/4)
            can_restore=numeric&~veto
            near_ok=can_restore&twin["peerGood"][py,px]
            four_ok=near_ok.copy()
            for dy,dx in product((0,1),repeat=2):
                four_ok &= twin["peerGood"][y0+dy,x0+dx]
            nearest[cy[near_ok],cx[near_ok]]=1
            four[cy[four_ok],cx[four_ok]]=1
    near_changes=(nearest!=frame["mask"])
    four_changes=(four!=frame["mask"])
    assert np.all(~near_changes|wanted) and np.all(~four_changes|near_changes)
    summary=dict(eligibleInterior=len(y),uniquePeer=covered,finitePairs=finite_count,
                   nearestOpened=int(near_changes.sum()),fourOpened=int(four_changes.sum()))
    for name,data in (("nearest",near_changes),("four",four_changes)):
        payload=np.packbits(data.reshape(-1),bitorder="big").tobytes()
        leaf=f"{root}-sci{ext}-{name}.bin"
        output=base/leaf
        if sys.argv[1:]:
            assert output.read_bytes()==payload,leaf
        else:
            with output.open("xb") as handle:
                handle.write(payload)
        summary[name+"DeltaSha256"]=sha256(payload).hexdigest()
    summary["shape"]=[h,w]
    return (frame["originalMask"],frame["mask"],nearest,four),summary

def evaluate(lib,maps,replay):
    result={}
    variants=[]
    for name in modes:
        cases=[]
        for row in replay["outcomes"]:
            cells=[(row["frame"],row["extension"],row["xy"],1)]
            if row["label"]=="persistent":
                cells.append((row["peer"],row["peerExtension"],row["peerXY"],1))
            poses=[]
            for root,ext,xy,scale in cells:
                value=lib["associate"](maps[root,ext,name],xy)
                truth=sum(sample[2] for sample in row["samples"])*row["amplitude"]*row["sigma"]*scale
                if value["status"]=="MEASURED":
                    value["fraction"]=value["flux"]/truth
                poses.append(dict(value,frame=root,extension=ext,truth=truth))
            cases.append(dict(id=row["id"],label=row["label"],footprint=row["footprint"],poses=poses))
        persistent=[c for c in cases if c["label"]=="persistent"]
        transient=[c["poses"][0] for c in cases if c["label"]=="transient"]
        assert len(persistent)==52 and len(transient)==64
        result[name]=dict(persistentPairsWithDetection=sum(all(p["status"]!="NO_DETECTION" for p in c["poses"]) for c in persistent),
            persistentPairsMeasured=sum(all(p["status"]=="MEASURED" for p in c["poses"]) for c in persistent),
            persistentPairsWithinFivePct=sum(all(p["status"]=="MEASURED" and abs(p["fraction"]-1)<=0.05 for p in c["poses"]) for c in persistent),
            transientDetections=sum(p["status"]!="NO_DETECTION" for p in transient),
            transientPositiveMeasured=sum(p["status"]=="MEASURED" and p["flux"]>0 for p in transient))
        variants.append(dict(mask=name,cases=cases))
    return result,variants

def main():
    assert sys.argv[1:] in ([],["--verify"])
    p=base/"protocollo.json"
    pin=(base/"protocollo.sha256").read_text().strip()
    protocol=read(check(p,pin))
    lib=run_path(str(check(prior/"verifica.py",protocol["blindExtractorSha256"])))
    rule=Path(r"O:\BKL046-NGC2808-riammissione-cieca-v1")
    check(rule/"verifica.py",protocol["ruleSourceSha256"])
    ngc=read(check(rule/"sintesi.json",protocol["ngc2808SummarySha256"]))
    replay=read(check(source/"riscontro.json",protocol["maskReplaySha256"]))
    inputs=read(check(source/"inputs.json","3e163b5dc6aee0e49e95eabcc38def44c52d0553fe56d34223b5b9eb15a0143c"))
    applications=read(check(source/"export/applied.json",protocol["applicationSha256"]))
    maps,stats,changes={},{},{}
    with ExitStack() as stack:
        frames=populate(stack,lib,replay,applications,inputs)
        for key,frame in frames.items():
            root,ext=key
            masks,details=build_masks(lib,key,frames)
            changes[f"{root}/SCI{ext}"]=details
            for name,mask in zip(modes,masks,strict=True):
                found=lib["extract"](frame["scene"],frame["original"],frame["error"],frame["valid"]&(mask==1))
                maps[root,ext,name]=found
                info=lib["tally"](found)
                stats[f"{root}/SCI{ext}/{name}"]=info
    summary,results=evaluate(lib,maps,replay)
    assert all(row["seconds"]==697 for row in inputs["frames"].values())
    compare={}
    for name in ("nearest","four"):
        compare[name]={}
        for metric in ("persistentPairsWithinFivePct","transientPositiveMeasured"):
            compare[name][metric]=dict(
                omega=summary[name][metric]-summary["recomputed"][metric],
                ngc2808=ngc["summary"][name][metric]-ngc["summary"]["recomputed"][metric])
    data=lib["encode"](dict(protocolSha256=pin,maskChanges=changes,extraction=stats,summary=summary,
                trials=results,deltaComparedWithNGC2808=compare,blindMaskConstruction=True,calibratedPhotometry=False,scientificClosures=0))
    path=base/"riscontro.json"
    if sys.argv[1:]:
        assert path.read_bytes()==data
    else:
        with path.open("xb") as handle:
            handle.write(data)
    print(json.dumps(summary))

if __name__=="__main__":
    main()
