"""Compare SMP27 DeMCELS widths along the actual STIS detector direction."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.wcs import WCS
from astropy.wcs.utils import proj_plane_pixel_scales
import numpy as np


def pinned(path, digest):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=digest:
        raise ValueError(f"{path.name}: source digest differs")
    return raw


def bilinear(data, x, y):
    i,j=np.floor(x).astype(int),np.floor(y).astype(int)
    a,b=x-i,y-j
    z=[data[j,i],data[j,i+1],data[j+1,i],data[j+1,i+1]]
    if any(not np.all(np.isfinite(v)) for v in z):
        raise ValueError("Nonfinite interpolation support")
    return (1-a)*(1-b)*z[0]+a*(1-b)*z[1]+(1-a)*b*z[2]+a*b*z[3]


def crossing(distance, values):
    hits=np.flatnonzero(values<=values[0]/2)
    if not len(hits):
        raise ValueError("Half maximum outside the sampled radius")
    index=int(hits[0])
    x=distance[index-1:index+1]
    y=values[index-1:index+1]
    return float(x[0]+(x[1]-x[0])*(values[0]/2-y[0])/(y[1]-y[0]))


def widths(data,wcs,target,annulus,angles):
    cx,cy=map(float,wcs.world_to_pixel(target))
    scale=float(np.sqrt(np.prod(proj_plane_pixel_scales(wcs))))*3600
    reach=int(np.ceil(annulus[1]/scale))+2
    xi,yi=round(cx),round(cy)
    patch=data[yi-reach:yi+reach+1,xi-reach:xi+reach+1]
    if patch.shape!=(2*reach+1,2*reach+1):
        raise ValueError("Missing stellar window")
    y,x=np.mgrid[yi-reach:yi+reach+1,xi-reach:xi+reach+1]
    dx,dy=(x-cx)*scale,(y-cy)*scale
    radius=np.hypot(dx,dy)
    ring=(radius>=annulus[0])&(radius<=annulus[1])&np.isfinite(patch)
    if ring.sum()<50:
        raise ValueError("Insufficient background")
    design=np.array([np.ones(ring.sum()),dx[ring],dy[ring]]).T
    beta,_,rank,_=np.linalg.lstsq(design,patch[ring],rcond=None)
    if rank!=3:
        raise ValueError("Degenerate background")
    background=beta[0]+beta[1]*dx+beta[2]*dy
    res=patch-background
    scatter=1.4826*np.median(np.abs(res[ring]-np.median(res[ring])))
    i,j=np.unravel_index(np.argmax(np.where((radius<=0.9)&np.isfinite(res),res,-np.inf)),res.shape)
    peak=float(res[i,j])
    if not peak>8*scatter>0:
        raise ValueError("Nucleus falls below the frozen contrast threshold")
    centre=wcs.pixel_to_world(int(x[i,j]),int(y[i,j]))
    distance=np.linspace(0,2.4,97)
    measurements=[]
    for angle in angles:
        lr=[]
        for direction in (angle,angle+180):
            sky=centre.directional_offset_by(direction*np.pi/180,distance*np.pi/(180*3600))
            px,py=wcs.world_to_pixel(sky)
            values=bilinear(res,px-(xi-reach),py-(yi-reach))
            lr.append(crossing(distance,values))
        measurements.append(dict(positionAngleEastOfNorthDeg=angle,fwhmArcsec=sum(lr),halfWidthsArcsec=lr))
    return dict(backgroundAnnulusArcsec=annulus,
                nucleusPixelOffsetArcsec=float(centre.separation(target).arcsec),
                peakToRingMad=float(peak/scatter), nativePixelArcsec=scale,
                minDirectionalWidthArcsec=min(r["fwhmArcsec"] for r in measurements),
                maxDirectionalWidthArcsec=max(r["fwhmArcsec"] for r in measurements),
                directionalWidths=measurements)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive",type=Path)
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    base=args.archive
    d=base/"BKL046-DeMCELS-nebulose-ritagli-candidati-20261205"/"acquisizione-v2"
    h=base/"BKL046-SMP27-STIS-Halpha-profilo-trasversale-20261205"
    dem="e1eec7561f63d822848dcec4981b778d5232be982d8c26af74f15bb90199822c"
    ref="7f289f5578ab4d04ed855bf100eedcb8bd2ae0db8344fd9452f1f832774cf872"
    witness=json.loads(pinned(h/"riscontro.json",ref))
    source=base/"BKL046-SMP27-HST-STIS-riferimento-Halpha-20261205"
    angles=[]
    for name,digest,indices in (
        ("o5bm30020_crj.fits","938ea024ef6dd5b3d9cbad7d534643291eaa563c7d2e0209425c9f05afa2fed1",(1,)),
        ("o5bm30020_flt.fits","d493388ce9563a9e8f7ee2ee2b9ba9bfeccc090aa0cad40c2c92a04adcd45c85",(1,2)),
    ):
        with fits.HDUList.fromstring(pinned(source/name,digest)) as image:
            for index in indices:
                header=image["SCI",index].header
                if header["DISPAXIS"]!=1:
                    raise ValueError("Unexpected STIS dispersion direction")
                angles.append((header["ORIENTAT"],header["PA_APER"]))
    if len(set(angles))!=1 or len(angles)!=len(witness["profiles"]):
        raise ValueError("Inconsistent STIS orientation")
    detector,aperture=angles[0]
    with fits.HDUList.fromstring(pinned(
            source/"o5bm30010_sx2.fits",
            "14664a0ad07b70d4172eada18d3e496bd9a07bf90f7c3b0e032abb2e6e916735")) as image:
        direct=WCS(image["SCI",1].header).celestial
        direct_angle=float(np.rad2deg(direct.pixel_to_world(550,550).position_angle(
            direct.pixel_to_world(550,551)).rad))%360
    deviations=[((angle-detector+180)%360)-180 for angle in (aperture,direct_angle)]
    if max(map(abs,deviations))>0.15:
        raise ValueError("The direct astrometric WCS does not support the STIS detector angle")
    samples=(detector,aperture,direct_angle)
    axes=[v[k] for r in witness["profiles"] for v in r["windows"]
          for k in ("supportNormalizedFwhmArcsec","noSupportNormalizationFwhmArcsec")]
    target,=[v for v in json.loads(pinned(d/"riscontro.json",dem))["targets"] if v["target"]=="SMP27"]
    ra,dec=target["hstPositionJ2000"]
    pos=SkyCoord(ra,dec,unit=("hourangle","deg"))
    rows=[]
    for tile,products in sorted(target["matchedTiles"].items()):
        for product in products:
            raw=pinned(d/product["file"],product["sha256"])
            if len(raw)!=product["bytes"]:
                raise ValueError("FITS size differs")
            with fits.HDUList.fromstring(raw) as image:
                hdu=image[0]
                data=np.asarray(hdu.data,dtype=np.float64)
                grid=WCS(hdu.header).celestial
                measurements=[widths(data,grid,pos,annulus,samples) for annulus in ((3.0,5.0),(4.0,6.0))]
            rows.append(dict(tile=tile,kind=product["kind"],imageSha256=product["sha256"],
                             nominalExposureSeconds=product["nominalExposureSeconds"],
                             measurements=measurements))
    if len(rows)!=5:
        raise ValueError("Unexpected product census")
    report=dict(schema="BKL046_SMP27_DEMCELS_STIS_MATCHED_DIRECTION_V1",
                demcelsInventorySha256=dem,hstProfileSha256=ref,
                stisDetectorPositionAngleDeg=detector, stisAperturePositionAngleDeg=aperture,
                directImageDetectorYPositionAngleDeg=direct_angle,
                stisObservedCrossDispersionFwhmArcsec=[min(axes),max(axes)],
                exposuresAcrossTilesIndependentVerified=False,
                psfDeconvolved=False,scientificClosuresAdded=0,products=rows)
    payload=json.dumps(report,indent=2,allow_nan=False)+"\n"
    with args.output.open("x",encoding="utf-8",newline="\n") as out:
        out.write(payload)


if __name__=="__main__":
    main()
