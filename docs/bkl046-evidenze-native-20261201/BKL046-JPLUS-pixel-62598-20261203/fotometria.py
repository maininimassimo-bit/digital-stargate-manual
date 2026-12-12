from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys


COHORT_PIN = "d3e04807403d4250f604606d35cc25de29acaaa81459e42b036e8640a9484ad6"
BANDS = ("J0378","J0395","gSDSS","rSDSS")
RADII = (1.5,2.25,3.0)


def digest(raw):
    return sha256(raw).hexdigest()


def exact(path, pin):
    raw=path.read_bytes()
    if digest(raw)!=pin:
        raise ValueError(f"Frozen file differs: {path.name}")
    return raw


def measurement(np, WCS, scales, sat, science, weight, coord):
    p, ph = science
    q, qh = weight
    if p.shape!=q.shape or sat<=0:
        raise ValueError("Invalid pair geometry or saturation")
    ws, ww = WCS(ph).celestial, WCS(qh).celestial
    grid=np.array([[0,0],[p.shape[1]-1,0],[0,p.shape[0]-1],[p.shape[1]-1,p.shape[0]-1],[39,39]])
    shift=np.max(np.abs(ww.all_world2pix(ws.all_pix2world(grid,0),0)-grid))
    if not np.isfinite(shift) or shift>.01:raise ValueError("Weight WCS mismatch")
    pixels=ws.all_world2pix([[*coord]],0)[0]
    scale=np.array(scales(ws))*3600
    if np.max(np.abs(scale-.555))>.02 or not np.isfinite(pixels).all():
        raise ValueError("Unexpected projected scale")
    yy,xx=np.indices(p.shape)
    radial=np.hypot((xx-pixels[0])*scale[0],(yy-pixels[1])*scale[1])
    good=np.isfinite(p)&np.isfinite(q)&(q>0)&(p<sat)
    sky=p[(radial>=6)&(radial<=9)&good]
    if len(sky)<100:raise ValueError("Sky annulus lacks valid pixels")
    center=np.median(sky)
    mad=np.median(np.abs(sky-center))*1.4826
    if mad<=0:raise ValueError("Sky scale is zero")
    sky=sky[np.abs(sky-center)<3*mad]
    background=np.median(sky)

    def aperture(x,y,r):
        width=8
        sub=(np.arange(width)+.5)/width-.5
        a=np.zeros(p.shape)
        for yi in sub:
            for xi in sub:
                rr=((xx+xi-x)*scale[0])**2+((yy+yi-y)*scale[1])**2
                a+=(rr<=r*r)
        a/=width**2
        support=a>0
        if not np.all(good[support]) or np.any(support[[0,-1],:]) or np.any(support[:,[0,-1]]):
            raise ValueError("Unusable aperture sample")
        return float(np.sum(a[support]*(p[support]-background)))

    result=[]
    for r in RADII:
        signal=aperture(*pixels,r)
        blanks=[aperture(pixels[0]+12*np.cos(angle)/scale[0],
                         pixels[1]+12*np.sin(angle)/scale[1],r) for angle in np.linspace(0,2*np.pi,8,endpoint=False)]
        bias=np.median(blanks)
        noise=np.median(np.abs(blanks-bias))*1.4826
        if signal<=0 or noise<=0:
            raise ValueError("Nonpositive flux or empirical background error")
        result.append(dict(radiusArcsec=r,flux=signal,blankMad=float(noise),
                           blankMedian=float(bias),backgroundOnlySNR=float(signal/noise)))
    return dict(centerPixel=pixels.tolist(),plateScaleArcsec=scale.tolist(),
                weightWcsMaxResidualPixel=float(shift),background=float(background),
                backgroundPixels=len(sky),apertures=result)


def main():
    root, cohort, packages=map(Path,sys.argv[1:4])
    manifest_pin=sys.argv[4]
    sys.path.insert(0,str(packages))
    import numpy as np
    from astropy.io import fits
    from astropy.wcs import WCS
    from astropy.wcs.utils import proj_plane_pixel_scales
    joined=json.loads(exact(cohort,COHORT_PIN))
    points={r["nativeRow"]:r["candidateRows"][0] for r in joined["rows"] if r["coneCandidates"]==1}
    manifest=json.loads(exact(root/"manifest.json",manifest_pin))
    entries={(f["nativeRow"],f["band"],f["kind"]):f for f in manifest["files"]}
    if len(entries)!=16 or manifest["maskCutoutsIncluded"]:
        raise ValueError("Unexpected cutout manifest")
    outputs={}
    identity={}
    for i, point in points.items():
        outputs[i]={}
        for band in BANDS:
            pair=[]
            for kind in ("science","weight"):
                item=entries[i,band,kind]
                raw=exact(root/item["filename"],item["sha256"])
                with fits.open(BytesIO(raw)) as opened:
                    header=opened[0].header.copy()
                    data=opened[0].data.astype(float)
                    if header["OBJECT"]!="J-PLUS-00579" or header["FILTER"]!=band:
                        raise ValueError("Image identity differs")
                    pair.append((data,header))
            signature=tuple(pair[0][1].get(k) for k in ("OBJECT","FILTER","OAJ PRO REFIMAGE","EXPTIME"))
            if band in identity and signature!=identity[band]:
                raise ValueError("Different input coadds for same band")
            if None in signature:
                raise ValueError("No coadd provenance in header")
            identity[band]=signature
            pos=(float(point["alpha_j2000"]),float(point["delta_j2000"]))
            output=measurement(np,WCS,proj_plane_pixel_scales,pair[0][1]["SATURATE"],*pair,pos)
            outputs[i][band]=output
    if set(outputs)!={567,626}:raise ValueError("Unexpected object pair")
    colors={}
    const=2.5/np.log(10)
    for i,r in enumerate(RADII):
        per_band={}
        for band in BANDS:
            a,b=(outputs[k][band]["apertures"][i] for k in (567,626))
            dm=-2.5*np.log10(b["flux"]/a["flux"])
            sig=const*np.hypot(a["blankMad"]/a["flux"], b["blankMad"]/b["flux"])
            per_band[band]=(dm,sig)
        colors[str(r)]={f"{one}-{two}":dict(pixelDifferentialMag=float(per_band[one][0]-per_band[two][0]),
                                            backgroundOnlyErrorMag=float(np.hypot(per_band[one][1],per_band[two][1])))
                        for one,two in (("J0378","J0395"),("J0378","gSDSS"),("J0395","gSDSS"),("gSDSS","rSDSS"))}
    print(json.dumps(dict(schema="BKL046_JPLUS_DR2_62598_PIXEL_DIFFERENTIAL_V1",
                          manifestSha256=manifest_pin,objects=outputs,differentialColors=colors,
                          maskCutoutsIncluded=False,scientificClosures=0),indent=2,allow_nan=False))


if __name__=="__main__":
    main()
