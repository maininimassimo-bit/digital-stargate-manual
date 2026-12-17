"""Measure CFA wings at common on-sky radii using the archived astrometric projections."""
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
    scales={}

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
        np=scope["np"]
        protocol=scope["p"]
        common=scope["full_common"][j,c]
        cx,cy=scope["xy"][j]
        gx,gy=scope["center_grid"][j]
        x,y=gx+scope["pp"],gy+scope["qq"]
        pixel_radius=np.hypot(x-cx,y-cy)
        if j not in grids:
            origin=world(cx,cy)
            grids[j]=origin.separation(world(x,y)).arcsec
            scales[j]=[float(origin.separation(world(cx+1,cy)).arcsec),
                       float(origin.separation(world(cx,cy+1)).arcsec)]
        angular_radius=grids[j]
        scopes=(
            ("pixels",pixel_radius,6,8,pixel_radius,9,13),
            ("angularAperture",angular_radius,12,16,pixel_radius,9,13),
            ("angularSky",pixel_radius,6,8,angular_radius,24,28),
            ("angular",angular_radius,12,16,angular_radius,24,28),
        )
        row=dict(star=star,parity=parity,calibration=calibration,angularScaleAxesArcsec=scales[j],profiles={})
        for label,radius,inner,outer,sky_radius,sky_inner,sky_outer in scopes:
            aperture=radius<=outer
            wing=(radius>inner)&aperture
            sky=(sky_radius>=sky_inner)&(sky_radius<=sky_outer)
            assert not np.any(sky&aperture)
            masks=(aperture,wing,sky)
            usable=tuple(mask&common for mask in masks)
            coverage=[float(ok.sum()/full.sum()) if full.sum() else 0 for ok,full in zip(usable,masks,strict=True)]
            if min(coverage)<protocol["coverageMin"] or usable[2].sum()<24:
                row["profiles"][label]=dict(coverage=coverage,status="INCOMPLETE")
                continue
            data=scope["z"][j,c,2,calibration]
            total_mask,wing_mask,bg_mask=usable
            sky_level=float(np.median(data[bg_mask]))
            flux=float((data[total_mask]-sky_level).sum())
            if flux<=0:
                row["profiles"][label]=dict(coverage=coverage,status="NONPOSITIVE_APERTURE")
                continue
            row["profiles"][label]=dict(coverage=coverage,status="MEASURED",skyAdu=sky_level,
                    wingFraction=float((data[wing_mask]-sky_level).sum()/flux))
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
    assert pairs and all(0<value<5 for scale in scales.values() for value in scale)
    by_parity={}
    for parity in ("R","G1","G2","B"):
        cohort=[row for row in pairs if row["parity"]==parity]
        assert cohort
        methods={kind:np.asarray([row["profiles"][kind]["wingFraction"] for row in cohort])
                 for kind in ("pixels","angularAperture","angularSky","angular")}
        by_parity[parity]=dict(rows=len(cohort),stars=len({r["star"] for r in cohort}),
            medianPercent={kind:100*float(np.median(values)) for kind,values in methods.items()},
            pairedChangeFromPixelMedianPoints={kind:100*float(np.median(values-methods["pixels"]))
                                              for kind,values in methods.items() if kind!="pixels"})
    report=dict(schema="BKL046_CFA_PSF_COMMON_ANGULAR_APERTURE_V1",field=field,baselineReproduced=True,
                usesIsolatedGaiaCohort=True,pixelRadii=[6,8,9,13],angularRadiiArcsec=[12,16,24,28],
                maskBoundary="pixel centers mapped to spherical separation; no aperture fractional weighting",
                rowsTested=len(rows),pairedRows=len(pairs),pairedStars=len({row["star"] for row in pairs}),
                scaleArcsecPx=[float(np.min(list(scales.values()))),float(np.max(list(scales.values())))],
                byParity=by_parity,rows=rows,nativeExecutions=0,scientificClosures=0)
    with output.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    run(sys.argv[1],[Path(value) for value in sys.argv[2:-1]],Path(sys.argv[-1]))
