from hashlib import file_digest,sha256
import json
from pathlib import Path
import sys
from urllib.parse import urlencode


PINS = {
    "u3me0101r":"44e43206618793fbc920ce374fb4ba79ff2969cddf25ef2cd9caa48148f7c197",
    "u3me0102r":"150d624fb6300dfe900d7b984ba6432280bf06c024c3b9f1d958d822afc06089",
}


def main():
    directory,runtime,support,archive = map(Path,sys.argv[1:])
    loader = archive/"BKL046-N11-DeMCELS-sensibilita-PSF-20261203"/"verifica.py"
    source = loader.read_bytes()
    if sha256(source).hexdigest()!="20385a0513c0246d25161b143a8609ee3c629cf339804cde3926fdcca1b03458":
        raise ValueError("Frozen DeMCELS loader changed")
    front,found,_ = source.decode().partition("    observations = []")
    if not found:
        raise ValueError("Frozen data-loader boundary absent")
    ns={"__file__":str(loader)}
    args=sys.argv
    try:
        sys.argv=[str(loader),str(directory),str(runtime),str(support),str(archive)]
        exec(compile(front+"    return locals()\n",str(loader),"exec"),ns)
        loaded=ns["main"]()
    finally:
        sys.argv=args

    np = loaded["np"]
    radius,ring,x,y = (loaded[name] for name in ("radius","ring","x","y"))
    quadrant=(x>=0).astype(int)+2*(y>=0).astype(int)
    sky,clear = loaded["grids"]["N11B"]
    fits,WCS=loaded["fits"],loaded["WCS"]
    images={}
    manifest={}
    for root,pin in PINS.items():
        name=root+"_flt.fits"
        path=directory/name
        with path.open("rb") as stream:
            if file_digest(stream,"sha256").hexdigest()!=pin:
                raise ValueError(f"Different WFPC2 exposure {name}")
        with fits.open(path,memmap=True,checksum=True) as hdus:
            hdr=hdus[0].header
            if (hdr["PROPOSID"],hdr["INSTRUME"],hdr["FILTNAM1"],hdr["ROOTNAME"],hdr["EXPTIME"])!=(6698,"WFPC2","F656N",root,500):
                raise ValueError("Unexpected WFPC2 exposure")
            sci=hdus["SCI",3]
            dq,err=(hdus[key,3].data for key in ("DQ","ERR"))
            if sci.header["DETECTOR"]!=3 or sci.header["BUNIT"]!="COUNTS" or not sci.shape==dq.shape==err.shape:
                raise ValueError("Unexpected WFPC2 detector, units or alignment")
            wcs=WCS(sci.header,hdus).celestial
            px,py=wcs.world_to_pixel(sky)
            finite=np.isfinite(px)&np.isfinite(py)
            ix=np.rint(np.where(finite,px,-1)).astype(int)
            iy=np.rint(np.where(finite,py,-1)).astype(int)
            inside=np.flatnonzero(finite&(ix>=0)&(iy>=0)&(ix<sci.shape[1])&(iy<sci.shape[0]))
            at=iy[inside],ix[inside]
            valid=np.isfinite(sci.data[at])&np.isfinite(err[at])&(err[at]>0)&(dq[at]==0)
            accepted=inside[valid]
            values=np.full(len(radius),np.nan)
            values[accepted]=sci.data[iy[accepted],ix[accepted]]/hdr["EXPTIME"]
            images[root]=values
            manifest[root]=dict(name=name,sha256=pin,bytes=path.stat().st_size,exposureSeconds=hdr["EXPTIME"],
                                mjd=hdr["EXPSTART"],wcsName=sci.header.get("WCSNAME"),
                                acceptedSamples=int(valid.sum()),insideSamples=len(inside),
                                url="https://mast.stsci.edu/api/v0.1/Download/file?"+urlencode({"uri":"mast:HST/product/"+name}))
    left=images["u3me0101r"]
    right=images["u3me0102r"]
    base=clear&np.isfinite(left)&np.isfinite(right)
    reports=[]
    for tile in ("LMC_c01_T11","LMC_c01_T12"):
        products={k:loaded["sample"](entry) for k,entry in loaded["modes"]["N11B",tile].items()}
        common=base&np.logical_and.reduce([np.isfinite(v) for v in products.values()])
        for aperture_radius in (3,5):
            aperture=radius<=aperture_radius
            for excluded in (None,0,1,2,3):
                retain=np.ones(radius.shape,dtype=bool) if excluded is None else quadrant!=excluded
                on,off=aperture&common&retain,ring&common&retain
                support=[float(on.sum()/(aperture&retain).sum()),float(off.sum()/(ring&retain).sum())]
                passed=min(support)>=.5
                record=dict(tile=tile,radius=aperture_radius,excludedQuadrant=excluded,
                            support=support,passes=passed,on=int(on.sum()),off=int(off.sum()))
                if passed:
                    score=lambda v:float(np.mean(v[on])-np.median(v[off]))
                    pub=score(products["ha_sub_r"])
                    a,b=score(left),score(right)
                    record.update(published=pub,hstCountsPerSecond=[a,b],
                                  hstDifference=float(a-b),hstSignsAgree=bool(np.sign(a)==np.sign(b)),
                                  bothHstAgreeWithDeMCELS=bool(np.sign(a)==np.sign(b)==np.sign(pub)))
                reports.append(record)
    report=dict(schema="BKL046_N11B_WFPC2_EXPOSURE_REPLAY_V1",assets=manifest,rows=reports,
                detector=3,originalGaiaExclusionArcsec=.8,strictDqZero=True,independentVisits=1,
                absoluteFluxCompared=False,nativeExecutions=0)
    with (directory/"riscontro.json").open("x", encoding="utf-8",newline="\n") as out:
        json.dump(report,out,indent=2,allow_nan=False)
        out.write("\n")
    for record in reports:
        if record["excludedQuadrant"] is None or not record.get("bothHstAgreeWithDeMCELS"):
            print(record)
    print("qualified",sum(r["passes"] for r in reports),"HST internal",sum(r.get("hstSignsAgree",False) for r in reports),
          "both match DeMCELS",sum(r.get("bothHstAgreeWithDeMCELS",False) for r in reports))


if __name__=="__main__":
    main()

