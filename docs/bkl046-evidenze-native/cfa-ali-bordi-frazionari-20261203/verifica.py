"""Measure CFA wings at common on-sky radii using the archived astrometric projections."""
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

ROOT=Path("O:/")
FIELDS={
    "IC1805":("match_heart_radius.py","b5c440a116b84fac9acaa294ba7bcd6eb250957ff5a032954e03ad29c0351814",
               "b0a7b9c3ffdd72d8127c6d741243791275083ccc0d811885a1711c90b96c76e4"),
    "M8_M20":("match_resolution.py","8f0bb81b73bcd8fa6125c402cee7255c964c2066389836f6a58d3e40c6f77719",
               "6b0af19c12ba9719eb0fb9fc5320b66fac1bbad790593559e7e49b40d96a87f3"),
}


def read(path,pin):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def run(field,args,output):
    name,source_pin,report_pin=FIELDS[field]
    root=args[0]
    source=root/name
    reference=json.loads(read(root/"riscontro.json",report_pin))
    body,token,_=read(source,source_pin).decode().partition('with out.open("xb") as f:')
    assert token
    needle="        fits_by_method.append(min(sigmas,key=objective))"
    assert body.count(needle)==1
    body=body.replace(needle,"        fits_by_method.append(widths[label][m])")
    needle="                differences[m].append(shift)"
    assert body.count(needle)==1
    body=body.replace(needle,needle+"\n                compare_angular(j,c,m,label,cal_index)")
    rows=[]
    scope={"__file__":str(source),"widths":{k:r["sigmaPx"] for k,r in reference["results"].items()}}
    astrometry=None
    grids={}
    boundaries={}

    def projection():
        import numpy as np
        from astropy.io import fits
        from astropy.wcs import WCS

        if field=="IC1805":
            association=json.loads(read(ROOT/"BKL046-IC1805-Gaia-v1/riscontro.json",
                                    "e205be51911ba9d4ea5a8132c0ec2dc2133f5049049e02da0f0531be75912071"))
            with ZipFile(args[1]/"HeartNebula.zip") as archive, archive.open(association["field"]["fitsMember"]) as stream:
                header=fits.Header.fromfile(stream)
            assert sha256(header.tostring().encode("ascii")).hexdigest()==association["inputs"]["header"]
            wcs=WCS(header,naxis=2)
            matches={row["rawId"] for row in association["associations"]["pairs"] if row["alternativeNativePx"]>8}
            return wcs.pixel_to_world,matches
        folder=ROOT/"BKL046-M8-M20-Gaia-v1"
        plate_pin="b4d9d1ee43b8c707383b0884dbb2b577abb145696c1c05c447c98d337819c254"
        plate=json.loads(read(folder/"riscontro-plate-completo.json",plate_pin))
        isolated=json.loads(read(folder/"riscontro-isolato.json",
                                 "a2d46c85c9695bf71f7402eafea55434040785e66e3bfe42b7297e931f6db0bb"))
        assert not plate["associationPassed"] and isolated["associationPassed"]
        assert isolated["inputSha256"]["plate"]==plate_pin
        with ZipFile(args[2]/"Brutes_180s.zip") as source_archive:
            raw=source_archive.read(plate["member"])
        assert sha256(raw).hexdigest()==plate["memberSha256"]
        from io import BytesIO
        header=fits.Header.fromfile(BytesIO(raw))
        center=(np.array([header["NAXIS1"],header["NAXIS2"]])-1)/2
        scale=header["XPIXSZ"]/(1000*header["FOCALLEN"])*(180/np.pi)
        assert abs(scale*3600-plate["nominalArcsecPx"])<1e-10
        wcs=WCS(naxis=2)
        wcs.wcs.crpix=[1,1]
        wcs.wcs.crval=[header["RA"],header["DEC"]]
        wcs.wcs.cdelt=[scale,scale]
        wcs.wcs.ctype=["RA---TAN","DEC--TAN"]
        coefficients=np.asarray(plate["coefficients"])
        assert coefficients.shape==(6,2)
        def world(x,y):
            shape=np.asarray(x).shape
            u=(np.asarray(x).ravel()-center[0])/2500
            v=(np.asarray(y).ravel()-center[1])/2500
            matrix=np.column_stack((np.ones(len(u)),u,v,u*u,u*v,v*v))
            xq,yq=(matrix@coefficients).T
            return wcs.pixel_to_world(xq.reshape(shape),yq.reshape(shape))
        return world,{row["rawId"] for row in isolated["pairs"]}

    def weighted_median(values,weights):
        np=scope["np"]
        order=np.argsort(values,kind="stable")
        values=values[order]
        weights=weights[order]
        cumulative=np.cumsum(weights)
        mid=cumulative[-1]/2
        k=int(np.searchsorted(cumulative,mid))
        return float((values[k]+values[k+1])/2 if cumulative[k]==mid and k+1<len(values) else values[k])

    @lru_cache(maxsize=3)
    def subpixel_offsets(n):
        np=scope["np"]
        steps=(np.arange(n)+.5)/n-.5
        return np.meshgrid(steps,steps)

    def geometry(world,j):
        np=scope["np"]
        cx,cy=scope["xy"][j]
        gx,gy=scope["center_grid"][j]
        x,y=gx+scope["pp"],gy+scope["qq"]
        center=world(cx,cy)
        totals=[]
        for n in (1,8,16):
            sx,sy=subpixel_offsets(n)
            decay=center.separation(world(x[...,None,None]+sx,y[...,None,None]+sy)).arcsec
            aperture=(decay<=16).mean(axis=(-2,-1))
            wing=((decay>12)&(decay<=16)).mean(axis=(-2,-1))
            sky=((decay>=24)&(decay<=28)).mean(axis=(-2,-1))
            assert np.all(wing<=aperture) and not np.any((aperture>0)&(sky>0))
            assert 0<wing.sum()<aperture.sum() and sky.sum()>0
            totals.append((aperture,wing,sky))
        boundaries[j]=[dict(samplesPerAxis=n,apertureAreaPx=float(m[0].sum()),wingAreaPx=float(m[1].sum()),
                            skyAreaPx=float(m[2].sum()))
                       for n,m in zip((1,8,16),totals,strict=True)]
        return totals

    def compare_angular(j,c,method,parity,calibration):
        nonlocal astrometry
        if method!=0:
            return
        if astrometry is None:
            astrometry=projection()
        world,matches=astrometry
        star=scope["ids"][j]
        if star not in matches:
            return
        protocol=scope["p"]
        common=scope["full_common"][j,c]
        if j not in grids:
            grids[j]=geometry(world,j)
        center,low,high=grids[j]
        variants=(("center",center),("fractional8",low),("fractional16",high),
                  ("fractional16FixedSky",(high[0],high[1],center[2])))
        row=dict(star=star,parity=parity,calibration=calibration,profiles={})
        for label,masks in variants:
            usable=tuple(mask*common for mask in masks)
            coverage=[float(ok.sum()/full.sum()) if full.sum() else 0
                      for ok,full in zip(usable,masks,strict=True)]
            if min(coverage)<protocol["coverageMin"] or usable[2].sum()<24:
                row["profiles"][label]=dict(coverage=coverage,status="INCOMPLETE")
                continue
            data=scope["z"][j,c,2,calibration]
            total,wing,sky=usable
            sky_pixels=sky>0
            sky_level=weighted_median(data[sky_pixels],sky[sky_pixels])
            flux=float(((data[total>0]-sky_level)*total[total>0]).sum())
            if flux<=0:
                row["profiles"][label]=dict(coverage=coverage,status="NONPOSITIVE_APERTURE")
                continue
            row["profiles"][label]=dict(coverage=coverage,status="MEASURED",skyAdu=sky_level,
                    wingFraction=float(((data[wing>0]-sky_level)*wing[wing>0]).sum()/flux))
        rows.append(row)
    scope["compare_angular"]=compare_angular
    previous=sys.argv
    try:
        sys.argv=[str(value) for value in (source,*args,output)]
        exec(compile(body,str(source),"exec"),scope)
    finally:
        sys.argv=previous
    assert json.loads(json.dumps(scope["report"]))==reference
    np=scope["np"]
    pairs=[row for row in rows if all(profile["status"]=="MEASURED" for profile in row["profiles"].values())]
    assert pairs
    by_parity={}
    for parity in ("R","G1","G2","B"):
        cohort=[row for row in pairs if row["parity"]==parity]
        assert cohort
        methods={kind:np.asarray([row["profiles"][kind]["wingFraction"] for row in cohort])
                 for kind in ("center","fractional8","fractional16","fractional16FixedSky")}
        change=methods["fractional16"]-methods["center"]
        step=abs(methods["fractional16"]-methods["fractional8"])
        by_parity[parity]=dict(rows=len(cohort),stars=len({r["star"] for r in cohort}),
             medianPercent={kind:100*float(np.median(values)) for kind,values in methods.items()},
             fraction16MinusCenterMedianPoints=100*float(np.median(change)),
             fraction16MinusCenterP90AbsolutePoints=100*float(np.quantile(abs(change),.9)),
             fraction16Minus8P90AbsolutePoints=100*float(np.quantile(step,.9)),
             fraction16FixedSkyMinusCenterMedianPoints=100*float(np.median(methods["fractional16FixedSky"]-methods["center"])))
    report=dict(schema="BKL046_CFA_PSF_FRACTIONAL_ANGULAR_APERTURE_V1",field=field,baselineReproduced=True,
                usesIsolatedGaiaCohort=True,angularRadiiArcsec=[12,16,24,28],
                subpixelSampling="uniform within detector pixel, classified by spherical separation",
                rowsTested=len(rows),pairedRows=len(pairs),pairedStars=len({row["star"] for row in pairs}),
                byParity=by_parity,maskAreas={str(scope["ids"][j]):values for j,values in boundaries.items()},
                rows=rows,nativeExecutions=0,scientificClosures=0)
    with output.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    run(sys.argv[1],[Path(value) for value in sys.argv[2:-1]],Path(sys.argv[-1]))
