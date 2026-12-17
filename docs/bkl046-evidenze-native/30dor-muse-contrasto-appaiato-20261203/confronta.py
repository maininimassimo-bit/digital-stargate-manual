from hashlib import file_digest,sha256
import json
from pathlib import Path
import sys


def pinned(path,digest):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=digest:
        raise ValueError(f"Different source {path.name}")
    return raw


def import_prefix(path,digest,stop,args,returns):
    source=pinned(path,digest).decode()
    front,mark,_=source.partition(stop)
    if not mark:
        raise ValueError(f"Missing loader boundary in {path.name}")
    context={"__file__":str(path)}
    original=sys.argv
    try:
        sys.argv=[str(path),*map(str,args)]
        exec(compile(front+"    return "+returns+"\n",str(path),"exec"),context)
        return context["main"]()
    finally:
        sys.argv=original


def main():
    directory,runtime,support,archive=map(Path,sys.argv[1:])
    sky_dir=archive/"BKL046-30Dor-tre-strumenti-supporto-20261203"
    band_dir=archive/"BKL046-30Dor-passabande-profilo-empirico-20261203"
    frozen,resolution,wfpc,pc_grids=import_prefix(
        sky_dir/"confronta.py","e9037d1dd953711bd0b11db7938c48c0d7d7715db62d0fbf3a58d786994f1982",
        "    reports = []",[directory,runtime,support,archive],"frozen,resolution,wfpc,pc_grids")
    through,ephemeris,earth,region,band_curves=import_prefix(
        band_dir/"confronta.py","b09437c5e9ce8e02348c5610c26f7b6d0ce2587aed70b112add66d6317b07d3b",
        "    values=[]",[directory,runtime,archive],"through,ephemeris,earth,region,curves")
    np=frozen["np"]
    from astropy.io import fits
    from astropy.wcs import WCS

    frames=archive/"BKL046-F656N-verifica-visite-30Dor-v702"
    discovery=json.loads(pinned(frames/"ingressi.json","c5419d69f1aabe4417484538b33470a2d75dcb410f6b9a10addcf77512ad2b8c"))
    for row in discovery:
        h=fits.getheader(archive/row["file"])
        if (h["INSTRUME"],h["PROPOSID"],h["FILTER"],h["ROOTNAME"].lower())!=("WFC3",11360,"F656N",row["root"]):
            raise ValueError("Unexpected WFC3 discovery observation")
        ephemeris["WFC3"].append((row["root"],earth((h["EXPSTART"]+h["EXPEND"])/2)))
    velocities=dict(ephemeris["WFPC2"]+ephemeris["WFC3"])
    pc_names=tuple(wfpc)
    tile_names=tuple(frozen["tiles"])
    patch_ids=[r["musePixel"] for r in frozen["s"]["scope0"]["patches"]]
    i=patch_ids.index([224,288])
    rad=frozen["rad"].ravel()
    sky,clear=pc_grids[i]
    contrasts_using={key:values[i] for key,values in
                     {**wfpc,**frozen["tiles"],**frozen["flux"]}.items()}
    reference=json.loads(pinned(sky_dir/"confronto.json","1761c5b9ea40bc9f73bb40305060e684bb674f9c404cf9746425b0c0b30026cc"))
    planned=[row for row in reference["reports"] if row["pixel"]==[224,288] and row["nominalSmoothing"]==0]
    m=archive/"BKL046-30Dor-MUSE-cubo-ESO-20261203"
    manifest=json.loads(pinned(m/"ingressi.json","f5ae987a32d14a50a97465830be18be4b1fd1097edb6bbba9f3200a02916cc3e"))
    src=m/manifest["name"]
    with src.open("rb") as stream:
        if src.stat().st_size!=manifest["bytes"] or file_digest(stream,"sha256").hexdigest()!=manifest["sha256"]:
            raise ValueError("Different MUSE cube")
    windows={"ha":(6562.80,6564.61,"n6583",5.),
             "n6548":(6548.05,6549.86,"n6548",3.75),
             "n6583":(6583.45,6585.27,"n6583",3.75)}
    speed=299792.458
    with fits.open(src,memmap=True,lazy_load_hdus=False) as hdus:
        data,stat=hdus["DATA"],hdus["STAT"]
        h=data.header
        if hdus[0].header["SPECSYS"]!="BARYCENT" or h["CTYPE3"]!="AWAV" or stat.shape!=data.shape:
            raise ValueError("Unexpected MUSE coordinates")
        px,py=WCS(h).celestial.world_to_pixel(sky)
        finite=np.isfinite(px)&np.isfinite(py)
        ix=np.rint(np.where(finite,px,-1)).astype(int)
        iy=np.rint(np.where(finite,py,-1)).astype(int)
        inside=np.flatnonzero(finite&(ix>=0)&(iy>=0)&(ix<data.shape[2])&(iy<data.shape[1])&(rad<=8))
        step=h["CD3_3"]
        full=h["CRVAL3"]+(np.arange(data.shape[0])+1-h["CRPIX3"])*step
        signals={}
        for line,(air,vac,reference_line,halfwidth) in windows.items():
            ctr=air*(1+region["fits"][reference_line]["barycentricVelocityKmS"]/speed)
            ids=np.flatnonzero(abs(full-ctr)<=10)
            dx=full[ids]-ctr
            side=(abs(dx)>=6)&(abs(dx)<=10)
            inner=abs(dx)<=halfwidth
            if min(np.sum(side&(dx<0)),np.sum(side&(dx>0)))<2:
                raise ValueError("Continuum support insufficient")
            key=(slice(int(ids[0]),int(ids[-1])+1),iy[inside],ix[inside])
            pixels=np.asarray(data.data[key],float)
            noise=np.asarray(stat.data[key],float)
            available=(np.isfinite(pixels)&np.isfinite(noise)&(noise>0)).all(axis=0)
            basis=np.column_stack([np.ones(len(dx)),dx])
            continuum=np.linalg.lstsq(basis[side],pixels[side][:,available],rcond=None)[0]
            residual=np.full((int(inner.sum()),len(sky)),np.nan)
            residual[:,inside[available]]=(pixels[:,available]-basis@continuum)[inner]
            signals[line]=(full[ids][inner],residual,vac/air)
    def synthetic(profile,observer):
        out=np.zeros(len(sky))
        for wave,residual,ratio in signals.values():
            shifted=wave*(ratio if profile!="DECam-N662" else 1.)*(1-observer/speed)
            out+=step*(through(profile,shifted)@residual)
        return out
    models={}
    for name in pc_names:
        for detector in ("WFPC2-PC1","WFPC2-WF4"):
            models[name+"-"+detector]=synthetic(detector,velocities[name])
    for name in frozen["first"]+frozen["second"]:
        models[name]=synthetic("WFC3-UVIS2",velocities[name])
    models["DECam-N662"]=synthetic("DECam-N662",0.)
    results=[]
    for row in planned:
        radius=row["radius"]
        ap,ann=rad<=radius,(rad>=6)&(rad<=8)
        for case in row["fullyMatched"]:
            if not case["passes"]:
                continue
            observed_names=(*pc_names,*tile_names,*case["wfc3"])
            observed={name:contrasts_using[name] for name in observed_names}
            predicted={name:models[name] for name in models if name.startswith(pc_names) or name in (*case["wfc3"],"DECam-N662")}
            image_mask=clear.ravel()&np.logical_and.reduce([np.isfinite(v) for v in observed.values()])
            fractions=lambda mask:[float((ap&mask).sum()/ap.sum()),float((ann&mask).sum()/ann.sum())]
            if fractions(image_mask)!=case["support"]:
                raise ValueError("Historical image-only support mismatch")
            common=image_mask&np.logical_and.reduce([np.isfinite(v) for v in predicted.values()])
            support_fractions=fractions(common)
            rec=dict(radius=radius,wfc3=case["wfc3"],imageSupport=case["support"],fullSupport=support_fractions,
                     commonPoints=int(common.sum()),passes=min(support_fractions)>=.5)
            if rec["passes"]:
                a,b=common&ap,common&ann
                def score(maps):
                    return {name:float(np.mean(v[a])-np.median(v[b])) for name,v in maps.items()}
                rec.update(observed=score(observed),synthetic=score(predicted))
            results.append(rec)
    if len(results)!=22:
        raise ValueError("Expected 22 historical matched cases")
    result=dict(schema="BKL046_30DOR_MUSE_APERTURE_ANNULUS_FOLD_V1",pixel=[224,288],rows=results,
                cubeSha256=manifest["sha256"],nominalThroughput=True,linesOnly=True,
                psfMatchingPerformed=False,nativeExecutions=0)
    with (directory/"riscontro.json").open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result,out,indent=2,allow_nan=False)
        out.write("\n")
    for radius in (3,5):
        cases=[r for r in results if r["radius"]==radius]
        good=[r for r in cases if r["passes"]]
        print(radius,len(good),max(min(r["fullSupport"]) for r in cases))
        for k in ("observed","synthetic"):
            if good:
                for key in sorted({p for r in good for p in r[k]}):
                    vals=[r[k][key] for r in good if key in r[k]]
                    print(k,key,min(vals),max(vals))


if __name__=="__main__":
    main()
