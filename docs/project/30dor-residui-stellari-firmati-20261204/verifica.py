"""Measure signed residuals at the N662 stellar positions in the public line maps."""
from hashlib import sha256
import json
from pathlib import Path
import sys


def pinned(path, digest):
    raw=Path(path).read_bytes()
    if sha256(raw).hexdigest()!=digest:
        raise ValueError(f"Pin differs for {Path(path).name}")
    return raw


def amplitude(data, point, scale, fwhm, np):
    px,py=point
    radius=2.1
    half=int(np.ceil(radius/scale))+1
    ix,iy=round(float(px)),round(float(py))
    if not (half<=ix<data.shape[1]-half and half<=iy<data.shape[0]-half):
        return None
    x,y=np.meshgrid((np.arange(ix-half,ix+half+1)-px)*scale,
                    (np.arange(iy-half,iy+half+1)-py)*scale)
    z=np.asarray(data[iy-half:iy+half+1,ix-half:ix+half+1],dtype=float)
    region=(np.hypot(x,y)<=radius)
    good=region&np.isfinite(z)
    if good.sum()<max(20,0.8*region.sum()):
        return None
    x,y,z=x[good],y[good],z[good]
    template=np.exp(-4*np.log(2)*(x*x+y*y)/(fwhm*fwhm))
    design=np.column_stack((np.ones(len(z)),x,y,template))
    beta,_,rank,_=np.linalg.lstsq(design,z,rcond=None)
    if rank!=4:
        return None
    return float(beta[3])


def heading(rows, np):
    usable=[row for row in rows if row["normalizedAmplitude"] is not None]
    extremes=[row for row in usable if row["outsideAllLocalControls"]]
    return dict(count=len(rows),withEnoughLocalControls=len(usable),
                negativeInRawFit=sum(row["signedAmplitudeDn"]<0 for row in usable),
                outsideAllLocalControls=len(extremes),
                outsideAllLocalControlsNegative=sum(row["signedAmplitudeDn"]<0 for row in extremes),
                medianStandardizedAmplitude=float(np.median([row["normalizedAmplitude"] for row in usable])))


def main():
    out,runtime,archive=map(Path,sys.argv[1:])
    sys.path.insert(0,str(runtime))
    import numpy as np
    from astropy.coordinates import SkyCoord
    from astropy.io import fits
    from astropy.wcs import WCS
    from astropy.wcs.utils import proj_plane_pixel_scales
    from astropy import units as u

    catalog=archive/"BKL046-30Dor-PSF-stelle-comuni-20261203/riscontro.json"
    baseline=archive/"BKL046-30Dor-PSF-continuo-sottratto-20261203/riscontro.json"
    final=archive/"BKL046-30Dor-DeMCELS-candidato-fondo-20261203"
    stars=json.loads(pinned(catalog,"245f7231f9cc66ae215161946178a7abe8d4cdec6280dd1c8ed9e49fe5cf9055"))["candidates"]
    selected=json.loads(pinned(baseline,"1a2f0b57cd874ae28f03e836bb8aa5d356fad9a136d25b9908e72ea23954cac3"))["rows"]
    assets=json.loads(pinned(final/"ingressi.json","fb04e426019110df544880096925a03164d139aaf2628c90126389aa6838059b"))["assets"]
    sky=SkyCoord([row["ra"] for row in stars]*u.deg,[row["dec"] for row in stars]*u.deg)
    offsets=np.array([(r*np.cos(t*np.pi/4),r*np.sin(t*np.pi/4))
                      for r in (6.,9.) for t in range(8)])
    summary,results={},[]
    for asset in assets:
        tile=asset["tile"]
        references={row["gaiaId"]:row for row in selected if row["tile"]==tile}
        image=final/asset["name"]
        raw=pinned(image,asset["sha256"])
        if len(raw)!=asset["bytes"]:
            raise ValueError("Unexpected image length")
        with fits.open(image,memmap=True) as hdus:
            wcs=WCS(hdus[0].header).celestial
            pscale=proj_plane_pixel_scales(wcs)*3600
            scale=float(np.sqrt(np.prod(pscale)))
            px,py=wcs.world_to_pixel(sky)
            all_points=np.column_stack((px,py))
            these=[]
            for row,point in zip(stars,all_points,strict=True):
                key=row["gaiaId"]
                if key not in references:
                    continue
                width=references[key]["raw"]["fwhmArcsec"]
                signal=amplitude(hdus[0].data,point,scale,width,np)
                if signal is None:
                    raise ValueError("Historical selected position not measurable")
                nc=[]
                for control in point+offsets/scale:
                    if np.any(np.linalg.norm(all_points-control,axis=1)*scale < 3.):
                        continue
                    sample=amplitude(hdus[0].data,control,scale,width,np)
                    if sample is not None:
                        nc.append(sample)
                score,extreme=None,None
                if len(nc)>=8:
                    level=float(np.median(nc))
                    mad=float(1.4826*np.median(np.abs(np.asarray(nc)-level)))
                    if mad>0:
                        score=(signal-level)/mad
                        extreme=abs(signal-level)>max(abs(value-level) for value in nc)
                these.append(dict(gaiaId=key,tile=tile,signedAmplitudeDn=signal,n662FwhmArcsec=width,
                                  localControlsDn=nc,normalizedAmplitude=score,outsideAllLocalControls=extreme))
            if len(these)!=len(references):
                raise ValueError("Historical N662 selection differs")
        results.extend(these)
        summary[tile]=heading(these,np)

    pairs={}
    for row in results:
        pairs.setdefault(row["gaiaId"],[]).append(row)
    paired=[records for records in pairs.values() if len(records)==2]
    both=[rows for rows in paired if all(row["outsideAllLocalControls"] for row in rows)]
    comparison=dict(repeatedGaiaStars=len(paired),bothTilesOutsideLocalControls=len(both),
                    sameSignedAmplitudeInBothTiles=sum(a["signedAmplitudeDn"]*b["signedAmplitudeDn"]>0 for a,b in both))
    if len(results)!=44 or len(paired)!=15:
        raise ValueError("Historical sample differs")
    output=dict(schema="BKL046_DEMCELS_SIGNED_FORCED_STELLAR_RESIDUALS_V1",tiles=summary,repeated=comparison,
                rows=results,controlRadiiArcsec=[6,9],minControls=8,
                controlExclusionArcsec=3,commonPsfQualified=False,scientificClosures=0,nativeExecutions=0)
    with out.open("x",encoding="utf-8",newline="\n") as stream:
        json.dump(output,stream,sort_keys=True,indent=2,allow_nan=False)
        stream.write("\n")
    print(json.dumps({"tiles":summary,"repeated":comparison},sort_keys=True))


if __name__=="__main__":
    main()