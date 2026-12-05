from collections import Counter
from hashlib import sha256
from io import BytesIO
import itertools
import json
from pathlib import Path
import sys
from zipfile import ZipFile


def pin(path, expected):
    value = path.read_bytes()
    if sha256(value).hexdigest()!=expected:
        raise ValueError(f"Different content at {path}")
    return value


def main():
    directory,runtime,archive = map(Path,sys.argv[1:])
    sys.path.insert(0,str(runtime))
    import numpy as np
    from astropy.io import fits
    from astropy.io.votable import parse_single_table
    from astropy.time import Time
    from astropy.wcs import WCS

    acquis = json.loads(pin(directory/"acquisizione.json",
                      "c25bb96144c60562e22a023d8f9cc7b632f20af41c96ac86583e75e477730c60"))
    originals_sha = "136d029803585c42a223609341cd74a2f7d7c89d12e17c080adcd3414a6da287"
    originals = json.loads(pin(directory/"maschere-originali.json",originals_sha))
    manifest = {(r["label"],r["epoch"],r["kind"]):r for r in acquis["assets"]}
    source_mask = {(r["label"],r["epoch"]):r for r in originals["assets"]}

    gaia = pin(archive/"BKL046-MARS-DECam-maschera-Gaia-v1.zip",
               "2d4da4e4ca71984079b01db8cee26f29ee69a037c57d9ea62f1b3415c898f819")
    with ZipFile(BytesIO(gaia)) as z:
        entry, = json.loads(z.read("cataloghi.json"))["fields"]["M20"]["parts"]
        raw = z.read(entry["name"]+".vot")
        if sha256(raw).hexdigest()!=entry["sha256"]:
            raise ValueError("Different Gaia rows")
        table=parse_single_table(BytesIO(raw)).to_table(use_names_over_ids=True)
        helper=z.read("analisi.py").decode("utf-8-sig")
    method, found, _ = helper.partition("\ndef main():")
    if not found:
        raise ValueError("Missing Gaia sampler boundary")
    ns={"__name__":"archived_gaia","__file__":str(directory/"verifica.py")}
    exec(compile(method,"Gaia-pinned-helper","exec"),ns)

    def geometry(region):
        outer = region.startswith("outer")
        size = 63 if outer else 21
        x,y = [a.ravel() for a in np.meshgrid(np.arange(size),np.arange(size))]
        if outer:
            a,b=map(int,region[-2:])
            ok=(x//21==a)&(y//21==b)
            x,y=x[ok],y[ok]
        w=WCS(naxis=2)
        w.wcs.crval = (270.2856210503295,-23.206966123595173) if outer else acquis["positions"]["center"]
        w.wcs.crpix=[1,1]
        w.wcs.cdelt=[1,1]
        w.wcs.ctype=["RA---TAN","DEC--TAN"]
        sky=w.pixel_to_world((x-size//2)*(.6/257),(y-size//2)*(.6/257)).icrs
        return sky,x%21,y%21

    def bytes_for(item):
        raw=pin(directory/item["file"],item["sha256"])
        if len(raw)!=item["bytes"]:
            raise ValueError("Asset length differs")
        return raw

    def is_r(h):
        value = h.get("FPA.FILTER")
        return isinstance(value,str) and value.startswith("r.")

    def data_for(region,epoch,sky):
        parts={kind:bytes_for(manifest[region,epoch,kind]) for kind in ("sci","wt","mask")}
        mraw=bytes_for(source_mask[region,epoch])
        with fits.open(BytesIO(parts["sci"])) as fs, fits.open(BytesIO(parts["wt"])) as fw, \
             fits.open(BytesIO(parts["mask"])) as fc, fits.open(BytesIO(mraw)) as ff:
            sci,wt,cut=fs[0],fw[0],fc[0]
            m,=[h for h in ff if h.is_image and h.header.get("NAXIS")==2]
            if not all(is_r(h.header) and h.header["MJD-OBS"]==sci.header["MJD-OBS"]
                       for h in (sci,wt,cut,m)):
                raise ValueError("Band or exposure does not agree")
            if not(sci.shape==wt.shape==cut.shape==(acquis["cutoutPixels"],)*2 and m.data.dtype.kind in "ui"):
                raise ValueError("Unexpected image or native integer mask")
            w = WCS(sci.header).celestial
            x,y=w.world_to_pixel(sky)
            for ancillary in (wt,cut):
                xx,yy=WCS(ancillary.header).celestial.world_to_pixel(sky)
                np.testing.assert_allclose(x,xx,rtol=0,atol=1e-6)
                np.testing.assert_allclose(y,yy,rtol=0,atol=1e-6)
            mx,my=WCS(m.header).celestial.world_to_pixel(sky)
            if not np.isfinite(np.array([x,y,mx,my])).all():
                raise ValueError("Invalid WCS sampling")
            dx,dy=mx-x,my-y
            shift=[int(round(np.median(v))) for v in (dx,dy)]
            np.testing.assert_allclose(dx,shift[0],rtol=0,atol=0.25)
            np.testing.assert_allclose(dy,shift[1],rtol=0,atol=0.25)
            geometric=(x>=0)&(y>=0)&(x<sci.shape[1]-1)&(y<sci.shape[0]-1)
            geometric&=(mx>=0)&(my>=0)&(mx<m.shape[1]-1)&(my<m.shape[0]-1)
            ids=np.flatnonzero(geometric)
            ix,iy=np.floor(x[ids]).astype(int),np.floor(y[ids]).astype(int)
            fracx,fracy=x[ids]-ix,y[ids]-iy
            sw=np.zeros(len(ids))
            good=np.ones(len(ids),dtype=bool)
            flags=Counter()
            zero_to_nan=0
            finite_mask_matches=0
            for i,j,weight in ((0,0,(1-fracx)*(1-fracy)),(1,0,fracx*(1-fracy)),
                               (0,1,(1-fracx)*fracy),(1,1,fracx*fracy)):
                a,b=ix+i,iy+j
                v,wtv=sci.data[b,a],wt.data[b,a]
                q=m.data[b+shift[1],a+shift[0]]
                transferred=cut.data[b,a]
                comparable=np.isfinite(transferred)
                if np.any(transferred[comparable]!=q[comparable]):
                    raise ValueError("Finite PS1 cutout mask values differ from original flags")
                zero_to_nan += int(((q==0)&~comparable).sum())
                finite_mask_matches += int(comparable.sum())
                flags.update(int(val) for val in q)
                ok=(q==0)&np.isfinite(v)&np.isfinite(wtv)&(wtv>0)
                good &= ok
                sw+=weight*np.where(ok,v,0.)
            points=np.full(len(sky),np.nan)
            points[ids[good]]=sw[good]
            return points, float(sci.header["MJD-OBS"]), dict(
                nGeometric=int(len(ids)),nMaskAndPositiveWeight=int(good.sum()),maskShiftPixels=shift,
                scienceExposureSeconds=float(sci.header["EXPTIME"]),nativeZeroRenderedNaN=zero_to_nan,
                maxPixelDisagreement=[float(np.ptp(dx)),float(np.ptp(dy))],
                maxAbsOffsetFromInteger=[float(np.max(np.abs(dx-shift[0]))),float(np.max(np.abs(dy-shift[1])))],
                finiteMaskMatches=finite_mask_matches,originalFlagsByNeighbour=dict(flags))

    def subsample(values,x,y,keep):
        output=[]
        for a,b in itertools.product(range(4),repeat=2):
            selection=keep&(x//5==a)&(y//5==b)
            if int(selection.sum())>=8:
                output.append(dict(tile=[a,b],n=int(selection.sum()),median=float(np.median(values[selection]))))
        return output

    regions={}
    for region in ("center","outer01","outer11"):
        sky,x,y=geometry(region)
        datasets = {}
        for label,epoch in source_mask:
            if label!=region:
                continue
            values,mjd,metadata=data_for(region,epoch,sky)
            p=np.flatnonzero(np.isfinite(values))
            vectors=sky[p].cartesian.xyz.value.T
            stars,_=ns["stellar_positions"](np,table,Time(mjd,format="mjd"))
            keep=np.isfinite(values)
            keep[p] &= ns["min_sep"](np,vectors,stars)>6
            datasets[epoch]=dict(mjd=mjd,counts=metadata,nAfterGaia=int(keep.sum()),
                tiles=subsample(values,x,y,keep),
                valuesOnFrozenGrid=[float(v) if k else None for v,k in zip(values,keep,strict=True)])
        regions[region]=datasets
    report=dict(schema="BKL046_M20_PS1_WCS_ORIGINAL_MASKS_V1",originalMasksSha256=originals_sha,
                cutoutManifestSha256=originals["cutoutManifestSha256"],fields=regions,
                pixInsightStarted=False,scientificClosures=0)
    with (directory/"riscontro-PS1.json").open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,indent=2,allow_nan=False)
        out.write("\n")
    for region, d in regions.items():
        print(region, {k:[v["counts"]["nMaskAndPositiveWeight"],v["nAfterGaia"],len(v["tiles"]),
                          v["counts"]["nativeZeroRenderedNaN"]] for k,v in d.items()})


if __name__=="__main__":
    main()

