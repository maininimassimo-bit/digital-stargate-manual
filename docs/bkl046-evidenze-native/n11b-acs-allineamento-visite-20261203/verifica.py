import json
from hashlib import sha256
from pathlib import Path
import sys


def main():
    directory,runtime,support,archive=map(Path,sys.argv[1:])
    earlier=archive/"BKL046-N11B-HST-copertura-continuo-20261203"
    loader=earlier/"confronta.py"
    source=loader.read_bytes()
    if sha256(source).hexdigest()!="524177f35cca47c9be4d085a2ffd6a99163dcb219368af4782286bc12045c5e0":
        raise ValueError("Frozen ACS comparison changed")
    old_report=(earlier/"confronto.json").read_bytes()
    if sha256(old_report).hexdigest()!="1457cea8aa6a58bda2763c7cbe218537fee2790d4383dd5531c9410323b2677f":
        raise ValueError("Frozen ACS report changed")
    prefix,found,_=source.decode().partition("    resolved=[]")
    if not found:
        raise ValueError("Missing prior loader boundary")
    ns={"__file__":str(loader)}
    args=sys.argv
    try:
        sys.argv=[str(loader),str(earlier),str(runtime),str(support),str(archive)]
        exec(compile(prefix+"    return locals()\n",str(loader),"exec"),ns)
        loaded=ns["main"]()
    finally:
        sys.argv=args

    np,fits,WCS=(loaded[k] for k in ("np","fits","WCS"))
    from scipy.ndimage import gaussian_filter,map_coordinates
    from scipy.optimize import minimize
    from scipy.signal import correlate2d

    source_images={}
    for visit in ("01","02"):
        for band in loaded["filters"]:
            dataset=f"hst_9419_{visit}_acs_wfc_{band.lower()}"
            sii,wht=[loaded["cutmap"][dataset,ext] for ext in ("SCI","WHT")]
            def open_cut(item):
                file=earlier/item["name"]
                raw=file.read_bytes()
                if len(raw)!=item["bytes"] or sha256(raw).hexdigest()!=item["sha256"]:
                    raise ValueError("Different ACS cutout")
                image=fits.getdata(file,0).astype(float)
                return fits.getheader(file,0),image
            header,img=open_cut(sii)
            _,weight=open_cut(wht)
            conv=float(header["PHOTFLAM"])/next(row["pixelArea"] for row in loaded["metadata"] if row["dataset"]==dataset)
            source_images[visit,band]=(WCS(header).celestial,img,weight>0.,conv)

    patches=((32,184,32,184),(32,184,232,384),(232,384,32,184),(232,384,232,384))
    reference=source_images["01","F550M"][0]

    def highpass(image,mask):
        if not (np.isfinite(image).all() and mask.all()):
            raise ValueError("Alignment cutout contains invalid pixels")
        smoothed=gaussian_filter(image,1.0)-gaussian_filter(image,4.0)
        low,high=np.quantile(smoothed,[.015,.985])
        return np.clip(smoothed,low,high)

    yy,xx=np.indices((416,416),dtype=float)
    xy={}
    all_patches={}
    for band in ("F550M","F814W"):
        aw,im_a,mask_a,_=source_images["01",band]
        bw,im_b,mask_b,_=source_images["02",band]
        sky=reference.pixel_to_world(xx,yy)
        ax,ay=aw.world_to_pixel(sky)
        bx,by=bw.world_to_pixel(sky)
        a=map_coordinates(highpass(im_a,mask_a),[ay,ax],order=1,mode="constant",cval=0.,prefilter=False)
        b=highpass(im_b,mask_b)
        xy[band]=(bx,by,b)
        store=[]
        for y0,y1,x0,x1 in patches:
            av=a[y0:y1,x0:x1].ravel()
            queryx=xx[y0:y1,x0:x1].ravel()
            queryy=yy[y0:y1,x0:x1].ravel()
            # Use WCS to compare the same sky points. The shift is expressed in
            # visit 01 F550M pixels, independently of other filter pixel axes.
            av=av-av.mean()
            store.append((queryx,queryy,av,np.linalg.norm(av)))
        all_patches[band]=store

    def correlation(band,patch,offset):
        x,y,a,norm=all_patches[band][patch]
        bw=source_images["02",band][0]
        bx,by=bw.world_to_pixel(reference.pixel_to_world(x+offset[0],y+offset[1]))
        b=map_coordinates(xy[band][2],[by,bx],order=1,mode="constant",cval=0.,prefilter=False)
        b-=b.mean()
        return float(np.sum(a*b)/(norm*np.linalg.norm(b)))

    # Coarse patch alignment on the integer grid, followed by a subpixel fit
    # using only the two preassigned F550M patches.
    ax,ay=xy["F550M"][:2]
    band_b=xy["F550M"][2]
    both=map_coordinates(band_b,[ay,ax],order=1,mode="constant",cval=0.,prefilter=False)
    template_x,template_y,template,_=all_patches["F550M"][0]
    width=152
    region=both[20:196,20:196]
    cross=correlate2d(region,template.reshape((width,width)),mode="valid")
    yoff,xoff=np.unravel_index(np.argmax(cross),cross.shape)
    initial=np.asarray([xoff-12,yoff-12],dtype=float)
    objective=lambda offset: -np.mean([correlation("F550M",i,offset) for i in (0,3)])
    optimum=minimize(objective,initial,method="Powell",bounds=[(-12,12),(-12,12)],
                     options={"xtol":1e-4,"ftol":1e-8,"maxiter":30})
    shift=optimum.x
    if not optimum.success or np.abs(shift).max()>11.5:
        raise ValueError("Best shift is not constrained by the fitted search window")
    cross_checks=[]
    for band in ("F550M","F814W"):
        for i in range(4):
            cross_checks.append(dict(band=band,patch=i,usedForFit=band=="F550M" and i in (0,3),
                                     before=correlation(band,i,[0.,0.]),after=correlation(band,i,shift)))

    sky,clear=loaded["loaded"]["grids"]["N11B"]
    rad,ring=loaded["radius"],loaded["ring"]
    rx,ry=reference.world_to_pixel(sky)
    matrix=[]
    lam=np.array([6549.86,6564.61,6585.27])*(1+300./299792.458)
    for band in loaded["filters"]:
        wave,weighted,norm,slope=loaded["curvemap"][band]
        r=np.interp(lam,wave,weighted,left=0,right=0)/norm
        matrix.append([1.,slope,50.*r[1],50.*(r[2]+r[0]/2.96)])
    inverse=np.linalg.inv(matrix)
    predictions={}
    for visit,use_shift in (("01",False),("02",False),("02",True)):
        grid=reference.pixel_to_world(rx+shift[0],ry+shift[1]) if use_shift else sky
        data=[]
        for band in loaded["filters"]:
            ww,img,mask,conv=source_images[visit,band]
            sx,sy=ww.world_to_pixel(grid)
            coverage=map_coordinates(mask.astype(float),[sy,sx],order=1,mode="constant",cval=0.,prefilter=False)
            image=map_coordinates(img,[sy,sx],order=1,mode="constant",cval=0.,prefilter=False)*conv
            data.append(np.where(np.isclose(coverage,1.,rtol=0.,atol=1e-10),image,np.nan))
        predictions[visit,use_shift]=(inverse@np.array(data))[2]*50.
    nominal_nearest={visit:(inverse@data)[2]*50. for visit,data in loaded["calibrated"].items()}
    common=clear&np.logical_and.reduce([np.isfinite(v) for v in (*predictions.values(),*nominal_nearest.values())])
    rows=[]
    for radius in (3,5):
        aperture=rad<=radius
        on,off=aperture&common,ring&common
        support_fraction=[float(on.sum()/aperture.sum()),float(off.sum()/ring.sum())]
        if min(support_fraction)<.5:
            raise ValueError("Common support falls below the baseline threshold")
        score=lambda v:float(np.mean(v[on])-np.median(v[off]))
        rows.append(dict(radius=radius,support=support_fraction,nearest=[score(nominal_nearest[v]) for v in ("01","02")],
                         bilinearUnshifted=[score(predictions[v,False]) for v in ("01","02")],
                         bilinearShifted=[score(predictions["01",False]),score(predictions["02",True])]))
    result=dict(schema="BKL046_N11B_ACS_VISIT_ASTROMETRIC_SENSITIVITY_V1",shiftReferencePixels=shift.tolist(),
                shiftNormArcsec=float(np.linalg.norm(shift)*.05),
                alignmentValidation=cross_checks,contrasts=rows,assumedVelocityKmS=300,
                psfMatchingPerformed=False,physicalFluxQualified=False,nativeExecutions=0)
    with (directory/"riscontro.json").open("x", encoding="utf-8",newline="\n") as out:
        json.dump(result,out,indent=2,allow_nan=False)
        out.write("\n")
    print(json.dumps(result,indent=2))


if __name__=="__main__":
    main()

