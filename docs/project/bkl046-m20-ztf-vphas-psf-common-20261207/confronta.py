"""Coarsen VPHAS+ and ZTF on their native grids to a nominal 5 arcsec PSF."""
from hashlib import sha256
import json
from pathlib import Path
import sys


DRIVER="BKL046-M20-VPHAS-PSF-Diffuso-20261207/trasferisci.py"
PARENT="BKL046-M20-VPHAS-PSF-Diffuso-20261207/riscontro.json"
WIDTHS="BKL046-ZTF-M20-PS1-PSF-20261207/riscontro.json"
PINS={
    DRIVER:"c848354a909b47cd2a58f8a3df3e5aa2071e82cf15049ba40ec94f8f1e9d7a94",
    PARENT:"36464347c9af3ab2d99222750db13720a560e2b7c0f8aa6008adc22242973428",
    WIDTHS:"72c7d749f79b2cc33dda4932fb73c26c2eeb0f52f66c6522d2f3512b289567e9",
}
TARGET=5.
FWHM=2.3548200450309493


def need(condition,reason):
    if not condition:
        raise ValueError(reason)


def pinned(root,key):
    raw=(root/key).read_bytes()
    need(sha256(raw).hexdigest()==PINS[key],"SOURCE:"+key)
    return raw


def patch(source,old,new):
    need(source.count(old)==1,"INTERFACE:"+old)
    return source.replace(old,new)


def sample(np,image,quality,x,y,inside,scale,native_sigma,threshold=None):
    sigma=((TARGET/FWHM/scale)**2-native_sigma**2)**0.5
    need(np.isfinite(sigma) and sigma>0,"TARGET_SIGMA")
    radius=int(np.ceil(4*sigma))
    inside=inside&(x>=radius)&(y>=radius)&(x<image.shape[1]-radius)&(y<image.shape[0]-radius)
    chosen=np.flatnonzero(inside)
    output=np.full(x.shape,np.nan)
    if not len(chosen):
        return output
    u,v=x.flat[chosen],y.flat[chosen]
    left,top=int(u.min()-radius),int(v.min()-radius)
    right,bottom=int(u.max()+radius+1),int(v.max()+radius+1)
    data=np.asarray(image[top:bottom,left:right],dtype=float)
    bits=quality[top:bottom,left:right]
    valid=np.isfinite(data)&((bits==0) if threshold is None else (bits>=threshold))
    integral=np.pad(~valid,((1,0),(1,0))).cumsum(axis=0).cumsum(axis=1)
    u,v=u-left,v-top
    xa,xb,ya,yb=u-radius,u+radius+1,v-radius,v+radius+1
    clean=(integral[yb,xb]-integral[ya,xb]-integral[yb,xa]+integral[ya,xa])==0
    if not clean.any():
        return output
    offsets=np.arange(-radius,radius+1)
    kernel=np.exp(-0.5*(offsets/sigma)**2)
    kernel/=kernel.sum()
    temp=np.apply_along_axis(np.convolve,1,np.where(valid,data,0.),kernel,"same")
    smoothed=np.apply_along_axis(np.convolve,0,temp,kernel,"same")
    output.flat[chosen[clean]]=smoothed[v[clean],u[clean]]
    return output


def main(root,work,assets):
    source=pinned(root,DRIVER).decode("utf-8-sig")
    previous=json.loads(pinned(root,PARENT))
    ztf_nights=json.loads(pinned(root,WIDTHS))["result"]["nights"]
    details={}
    final={}

    def scale(np,wcs):
        from astropy.wcs.utils import proj_plane_pixel_scales
        return float(np.sqrt(np.prod(proj_plane_pixel_scales(wcs))))*3600

    def vphas(np,image,quality,x,y,wcs,band,ccd):
        if str(ccd) not in previous["kernels"]:
            return np.full(x.shape,np.nan)
        native=previous["kernels"][str(ccd)]["trainingWidthsPixels"][band]
        pixel=scale(np,wcs)
        details[f"VPHAS/{ccd}/{band}"]=[pixel,native*pixel*FWHM]
        return sample(np,image,quality,x,y,np.ones(x.shape,dtype=bool),pixel,native,90)

    def ztf(np,visits,sky,factors,positions):
        need({v[0] for v in visits}==set(ztf_nights),"ZTF_ROSTER")
        outputs=[]
        for (day,wcs,image,quality),factor in zip(visits,factors,strict=True):
            _,inside,x,y=positions(np,wcs,sky,image.shape)
            pixel=scale(np,wcs)
            width=ztf_nights[day]["medianFwhmEquivalentArcsec"]
            details[f"ZTF/{day}"]=[pixel,width]
            outputs.append(sample(np,image,quality,x,y,inside,pixel,width/FWHM/pixel)*factor)
        return outputs

    adapt="""
        common=selected & ha["kernelValid"] & red["kernelValid"] & i_band["kernelValid"]
        usable=common.sum(axis=1)>=20
"""
    addition="""
        tags=[visit[0] for visit in visits]
        _,target_factors=scales(root/"BKL046-ZTF-Filamenti-Forma-Maschera-20261207/fonti",
                               "M20",tools["acquisition"],tags,tools["fits"],np)
        angular=ztf_target(np,visits,sky,target_factors,positions)
        target_support=common.copy()
        for values in (*angular,ha["broad"],red["broad"],i_band["broad"]):
            target_support &= np.isfinite(values)
        target_cells=target_support.sum(axis=1)>=20
        supported={label:np.isfinite(values) for label,values in zip(
            ("ZTF1","ZTF2","ZTF3","ZTF4","VPHAS-ha","VPHAS-r","VPHAS-i"),
            (*angular,ha["broad"],red["broad"],i_band["broad"]),strict=True)}
        final["maskDiagnostics"]={
            label:dict(samples=int((common&valid).sum()),
                       cells=int(((common&valid).sum(axis=1)>=20).sum()))
            for label,valid in supported.items()}
        final.update(baseCommonCells=int(usable.sum()), cells=int(target_cells.sum()),
                     samples=int(target_support[target_cells].sum()))
        final["native"]=evaluate(target_support,target_cells,"flux",target_comparison=True)
        final["vphasInternal"]=evaluate(target_support,target_cells,"matched",target_comparison=True)
        final["nominal5arcsec"]=evaluate(target_support,target_cells,"broad",angular,target_comparison=True)
"""
    source=patch(source,adapt,adapt+addition)
    source=patch(source,"def evaluate(selected,usable,band_key):",
                        "def evaluate(selected,usable,band_key,ztf_override=None,target_comparison=False):")
    source=patch(source,'    prefix="        def evaluate',
        """    support='        need(len(slots)>=250,"COARSE_SHASSA_SUPPORT")'
    body=body.replace(support,
        '        if target_comparison and len(slots)<250:\\n'
        '            return dict(threeBandCells=int(usable.sum()),threeBandSamples=int(good.sum()),'
        'shassaPixels=len(slots),status="INSUFFICIENT_COARSE_SUPPORT")\\n'+support)
    prefix="        def evaluate""")
    source=patch(source,'    prefix="        def evaluate',
        '    body=body.replace("for x in ztf_values]",'
        '"for x in (ztf_values if ztf_override is None else ztf_override)]")\n'
        '    prefix="        def evaluate')
    source=patch(source,
        "                kernel_valid = np.zeros(clean.shape,dtype=bool)",
        "                kernel_valid = np.zeros(clean.shape,dtype=bool)\\n                broad = np.full(clean.shape,np.nan)")
    source=patch(source,
        "                    kernel_valid[inside] = local_valid",
        "                    kernel_valid[inside] = local_valid\n"
        '                    broad[inside] = vphas_target(np,full_array,ancillary.data,ix[inside],iy[inside],'
        'wcs(ext.header).celestial,tag,int(ext.name.split("#")[1]))')
    source=patch(source,"kernelValid=kernel_valid)","kernelValid=kernel_valid,broad=broad)")
    source=patch(source,"psf_convolve=psf_convolve)","psf_convolve=psf_convolve,vphas_target=vphas_target)")
    source=patch(source,"transfer_results=evidence,psf_convolve=convolve_samples,adapt_pixels=adapt_pixels)",
        "transfer_results=evidence,psf_convolve=convolve_samples,adapt_pixels=adapt_pixels,"
        "vphas_target=vphas_target,ztf_target=ztf_target,final=final)")
    scope=dict(__name__="m20_broad_case",__file__=str(root/DRIVER),vphas_target=vphas,ztf_target=ztf,final=final)
    exec(compile(source,str(root/DRIVER),"exec"),scope)
    actual=scope["main"](root,work,assets)
    need(json.loads(json.dumps(actual,allow_nan=False))==previous,'PRIOR_EXPERIMENT_REPLAY')
    supports={(final[x]["threeBandCells"],final[x]["threeBandSamples"],final[x]["shassaPixels"])
              for x in ("native","vphasInternal","nominal5arcsec")}
    need(len(supports)==1,"COMPARISON_SUPPORT")
    return dict(schema="BKL046_M20_VPHAS_ZTF_NOMINAL_NATIVE_GRID_SMOOTHING_V1",pins=PINS,
                targetFwhmArcsec=TARGET, measuredWidthsAndPixelScales=details,result=final,
                coarseReferenceChanged=False,calibratedDiffuseTransfer=False,
                scientificClosures=0,nativeExecutions=0)


if __name__=="__main__":
    report=main(Path(sys.argv[1]),Path(sys.argv[2]),Path(sys.argv[3]))
    with Path(sys.argv[4]).open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")
