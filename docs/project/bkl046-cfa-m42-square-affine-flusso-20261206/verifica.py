"""Apply the affine Square overlap to raw M42 aperture and sky photometry."""
from hashlib import sha256
from pathlib import Path

ROOT=Path(__file__).parent.parent
SOURCE=ROOT/"BKL046-CFA-M42-Square-flusso-appaiato-20261205/verifica.py"
SOURCE_SHA="4e2327d3037e59dcad5c110547b3421afc7746e375853a21c3a17aac4f228f56"
GEOMETRY=ROOT/"BKL046-CFA-Square-geometria-affine-20261206/square.py"
GEOMETRY_SHA="2bfc67c8b1af52ff2d8a0c80485071e3719815204ca22786c724ccf0098dc7cc"
MODES=("centerOnly","fullAffine")


def checked(path,pin):
    content=path.read_bytes()
    if sha256(content).hexdigest()!=pin:
        raise ValueError(f"{path.name}: fingerprint differs")
    return content


def matrix_fit(np, reference, observed, train):
    center=reference[train].mean(axis=0)
    scale=reference[train].std(axis=0)
    design=np.column_stack((np.ones(len(reference)),(reference-center)/scale))
    beta,_,rank,sing=np.linalg.lstsq(design[train],observed[train],rcond=None)
    if rank!=3 or sing[0]/sing[-1]>50:
        raise ValueError("Frozen disjoint affine fit differs")
    return design@beta,(beta[1:]/scale[:,None]).T


def accrue(np, overlap, centers, matrix, raw, dark, black, white, width, x0, y0):
    offsets=np.column_stack((x0,y0))@matrix.T
    samples=(centers[:,None,:]+offsets).reshape(-1,2)
    sample,pixels,w=overlap(samples,matrix,width)
    x,y=pixels.T
    h,width_image=raw.shape
    valid=(x>=0)&(x<width_image)&(y>=0)&(y<h)
    x,y,w,sample=(a[valid] for a in (x,y,w,sample))
    value=raw[y,x]
    valid=(value>black[y%2,x%2])&(value<white-16)
    x,y,w,sample,value=(a[valid] for a in (x,y,w,sample,value))
    value=value.astype(np.float64)-dark[y,x]
    channel=np.where((x+y)%2==1,1,np.where(y%2==0,0,2))
    index=sample*3+channel
    shape=(len(centers),len(x0),3)
    weights=np.bincount(index,w,minlength=len(samples)*3).reshape(shape).transpose(0,2,1)
    signal=np.bincount(index,w*value,minlength=len(samples)*3).reshape(shape).transpose(0,2,1)
    return weights,signal


def report_flux(np, totals, aperture, sky, held, ids):
    results={}
    for i,channel in enumerate("RGB"):
        shared=np.logical_and.reduce([pair[1][:,i]>1e-14 for pair in totals.values()])
        rows=[]
        for j in np.flatnonzero(held):
            crop=shared[j]&aperture
            bg=shared[j]&sky
            row={"sourceId":ids[j],"apertureSamples":int(crop.sum()),"skySamples":int(bg.sum())}
            if crop.sum()<.98*aperture.sum() or bg.sum()<.98*sky.sum():
                rows.append(row|{"exclusion":"Common aperture or sky support below 98%"})
                continue
            values={}
            for key,(flux,weight) in totals.items():
                samples=flux[j,i,crop]/weight[j,i,crop]
                background=np.median(flux[j,i,bg]/weight[j,i,bg])
                values[key]=float((samples-background).sum()*.25)
            if any(not np.isfinite(v) or v<=0 for v in values.values()):
                rows.append(row|{"exclusion":"Nonpositive or nonfinite matched flux"})
                continue
            dif={mode:100*(values[.7,mode]/values[1.,mode]-1) for mode in MODES}
            shifts={str(w):100*(values[w,"fullAffine"]/values[w,"centerOnly"]-1) for w in (.7,1.)}
            rows.append(row|{"centerOnlyPixfracPercent":dif["centerOnly"],"affinePixfracPercent":dif["fullAffine"],
                             "pixfracContrastChangePercentagePoints":dif["fullAffine"]-dif["centerOnly"],
                             "fullAffineVersusCenterOnlyFluxPercent":shifts})
        usable=[x for x in rows if "exclusion" not in x]
        if not usable:
            raise ValueError(f"No paired photometry in {channel}")
        p=np.asarray([r["pixfracContrastChangePercentagePoints"] for r in usable])
        results[channel]={"compared":len(usable),"excluded":len(rows)-len(usable),
                          "medianAbsolutePixfracContrastChangePercentagePoints":float(np.median(np.abs(p))),
                          "maxAbsolutePixfracContrastChangePercentagePoints":float(np.max(np.abs(p))),
                          "maxAbsoluteFluxChangePercentByPixfrac":{
                              w:max(abs(r["fullAffineVersusCenterOnlyFluxPercent"][w]) for r in usable)
                              for w in ("0.7","1.0")},
                          "signFlips":sum(r["centerOnlyPixfracPercent"]*r["affinePixfracPercent"]<0 for r in usable),
                          "sources":rows}
    return results


def main():
    source=checked(SOURCE,SOURCE_SHA).decode().replace("\r\n","\n")
    geometry=checked(GEOMETRY,GEOMETRY_SHA)
    replacements=(
        ("    totals={k:[np.zeros((44,3,len(x))),np.zeros((44,3,len(x)))] for k in (.7,1.0)}",
         """    totals={(width,mode):[np.zeros((44,3,len(x))),np.zeros((44,3,len(x)))]
            for width in (.7,1.0) for mode in MODES}
    sq={"__name__":"fixed_polygon_kernel"}
    exec(compile(EXACT_KERNEL,"square.py","exec"),sq)
    reference=None
    matrices=[]
    targets=np.flatnonzero(held)
    identity=np.eye(2)
    identity_checks=0"""),
        ("        coordinates=2*np.asarray([positions[sid] for sid in ids])+.5",
         """        coordinates=2*np.asarray([positions[sid] for sid in ids])+.5
        first=reference is None
        if first:
            reference=coordinates.copy()
            centers,matrix=coordinates,identity
        else:
            centers,matrix=matrix_fit(np,reference,coordinates,~held)
        matrices.append({"frame":frame["name"],"linearMap":matrix.tolist(),
            "determinant":float(np.linalg.det(matrix))})"""),
        ("""            for i in range(0,len(ids),4):
                sl=slice(i,i+4)
                for width,(flux,weight) in totals.items():
                    dw,df=accumulate(np,axis,coordinates[sl],raw,dark,black,int(image.white_level),width,x,y)
                    flux[sl]+=df
                    weight[sl]+=dw""",
         """            for i in range(0,len(targets),4):
                chosen=targets[i:i+4]
                for (width,mode),(flux,weight) in totals.items():
                    if mode=="centerOnly":
                        dw,df=accumulate(np,axis,centers[chosen],raw,dark,black,int(image.white_level),width,x,y)
                    else:
                        dw,df=accrue(np,sq["overlap"],centers[chosen],matrix,raw,dark,black,int(image.white_level),width,x,y)
                        if first:
                            check_w,check_f=accumulate(np,axis,centers[chosen],raw,dark,black,int(image.white_level),width,x,y)
                            if not np.allclose(dw,check_w,rtol=0,atol=1e-11):
                                raise ValueError("Identity area does not reproduce")
                            if not np.allclose(df,check_f,rtol=0,atol=1e-7):
                                raise ValueError("Identity flux does not reproduce")
                            identity_checks+=len(chosen)
                    flux[chosen]+=df
                    weight[chosen]+=dw"""),
        ("result=quantify(np,totals[.7],totals[1.0],aperture,sky,held)",
         "result=report_flux(np,totals,aperture,sky,held,ids)"),
        ("BKL046_M42_SQUARE_PAIRED_APERTURE_FLUX_V1","BKL046_M42_SQUARE_FULL_AFFINE_APERTURE_FLUX_V1"),
        ('estimate="100 * (pixfrac 0.7 / pixfrac 1.0 - 1); fixed same output support",',
         """estimate="Same four-way support; affine overlap versus centers only, fixed local aperture",
                linearMaps=matrices, translationIdentityRawFluxChecks=identity_checks,
                geometryCodeSha256=KERNEL_PIN, sourceCodeSha256=SOURCE_PIN,
                disjointFitStars=20, outputWeightsMeasuredInReferencePixelArea=True,"""),
    )
    for before,after in replacements:
        if source.count(before)!=1:
            raise ValueError("Frozen raw source integration anchor differs")
        source=source.replace(before,after)
    scope={"__name__":"fixed_m42_flux","__file__":str(SOURCE),"matrix_fit":matrix_fit,"accrue":accrue,
           "report_flux":report_flux,"EXACT_KERNEL":geometry,"MODES":MODES,"KERNEL_PIN":GEOMETRY_SHA,
           "SOURCE_PIN":SOURCE_SHA}
    exec(compile(source,str(SOURCE),"exec"),scope)
    scope["main"]()


if __name__=="__main__":
    main()
