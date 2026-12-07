"""Apply colour-independent fixed stellar masks to the frozen VPHAS+ pair analysis."""
from hashlib import file_digest
import json
from pathlib import Path
import sys
from textwrap import indent


HERE=Path(__file__).resolve().parent
DRIVER="BKL046-M20-VPHAS-Colore-i-20261207/confronta.py"
PARENT="BKL046-M20-VPHAS-Colore-i-20261207/riscontro.json"
PINS={
    DRIVER:"c998b3fcc02e487ccf7ca7cbc112b7ae0ec1531456988f56428064d3cd1435c6",
    PARENT:"c8ec5416ac5f730a6b1a1618cf8835eaf9aa153c112190bac294689f9a575250",
    "r-cat.fits":"0a96e1e6aaceb387aca1fa1e5e5f1f9d2a331fff1521457c2d3a362eede52a14",
    "protocollo.json":"aeffb571379fd3976b87359449fe71f98ad3fedbcc6455c3ffCAAef63b80980c".lower(),
}
DETECTORS=(85,86,87,88,93,94,95,96)


def need(condition,reason):
    if not condition:
        raise ValueError(reason)


def pinned(base,name):
    path=base/name
    with path.open("rb") as stream:
        need(file_digest(stream,"sha256").hexdigest()==PINS[name],"SOURCE:"+name)
    return path


def main(root,work,assets):
    protocol=json.loads(pinned(HERE,"protocollo.json").read_bytes())
    prior=json.loads(pinned(root,PARENT).read_bytes())
    need(protocol["parentThreeBandSha256"]==PINS[PARENT],"PROTOCOL")
    driver=pinned(root,DRIVER)
    source=driver.read_text(encoding="utf-8-sig")
    measured={}

    def masks(np,tools,sky):
        from astropy.coordinates import SkyCoord
        center=SkyCoord(269.8563740082,-24.6630973855,unit="deg")
        cosine=np.cos(center.dec.radian)
        templates=[]
        peaks=[]
        metadata={}
        with tools["fits"].open(pinned(assets,"r-cat.fits")) as opened:
            h=opened[0].header
            need(h["FILTER"]=="r_SDSS" and len(opened)==33,"R_CATALOGUE")
            for ccd in DETECTORS:
                ext=opened[f"ESO_CCD_#{ccd}"]
                a=ext.data
                flux=np.asarray(a["Aper_flux_3"],dtype=float)
                coord=SkyCoord(np.asarray(a["RA"],dtype=float),np.asarray(a["DEC"],dtype=float),unit="rad")
                coords=np.column_stack(((coord.ra.deg-center.ra.deg)*3600*cosine,
                                        (coord.dec.deg-center.dec.deg)*3600))
                valid=np.isfinite(coords).all(axis=1)&np.isfinite(flux)&(flux>0)
                magnitude=ext.header["MAGZPT"]-ext.header["APCOR3"]-2.5*np.log10(np.where(valid,flux,1)/h["EXPTIME"])
                field=(coords[:,0]>-900)&(coords[:,0]<900)&(coords[:,1]>-900)&(coords[:,1]<900)
                stars=valid&field&np.isin(a["Classification"],(-1,-2))&(magnitude<=19.5)
                saturated=valid&field&(a["Peak_height"]>=.8*ext.header["SATURATE"])
                templates.extend(coords[stars])
                peaks.extend(coords[saturated])
                metadata[str(ccd)]=dict(stellarMaskedCandidates=int(stars.sum()),saturatedCandidates=int(saturated.sum()))
        need(len(templates)>4000 and len(peaks)>0,"STAR_CANDIDATES")
        x=(sky.ra.deg-center.ra.deg)*3600*cosine
        y=(sky.dec.deg-center.dec.deg)*3600

        def distance(candidates, radius):
            stars=np.asarray(candidates)
            stars=stars[np.argsort(stars[:,0],kind="stable")]
            xx=x.ravel()
            yy=y.ravel()
            lo=np.searchsorted(stars[:,0],xx-radius,side="left")
            hi=np.searchsorted(stars[:,0],xx+radius,side="right")
            nearest=np.full(len(xx),np.inf)
            for k,(a,b) in enumerate(zip(lo,hi,strict=True)):
                if a<b:
                    ds=(stars[a:b,0]-xx[k])**2+(stars[a:b,1]-yy[k])**2
                    nearest[k]=np.sqrt(ds.min())
            return nearest.reshape(x.shape)

        nearest=distance(templates,max(protocol["radiiArcseconds"]))
        saturated=distance(peaks,protocol["saturatedRadiusArcseconds"])
        measured["catalogue"]=metadata
        return {r:(nearest>r)&(saturated>protocol["saturatedRadiusArcseconds"])
                for r in protocol["radiiArcseconds"]}

    start=source.index("        usable=selected.sum(axis=1)>=20")
    end=source.index("\n    def swap",start)
    body=source[start:end]
    body=body.replace("        usable=selected.sum(axis=1)>=20\n","",1)
    body=body.replace('        need(800 <= int(usable.sum()) <= previous["result"]["quality"]["90"]["strictZtfAndPs1Cells"],"TRIPLET_SUPPORT")\n',"",1)
    body=body.replace('        need(len(slots)>=250,"COARSE_SHASSA_SUPPORT")',
        '''        if len(slots) < mask_protocol["minCoarsePixelsToFit"]:
            return dict(status="INSUFFICIENT_COARSE_SUPPORT", shassaPixels=len(slots), threeBandCells=int(usable.sum()))''')
    body=body.replace('        panels={}',
        '''        if min(np.bincount(groups,minlength=4))<3:
            return dict(status="INSUFFICIENT_QUADRANT_SUPPORT",shassaPixels=len(slots),threeBandCells=int(usable.sum()))
        panels={}''')
    body=body.replace('        result.update(','        return dict(',1)
    prefix='        def evaluate(selected,usable):\n'
    after="""
        base_usable=selected.sum(axis=1)>=20
        need(800<=int(base_usable.sum())<=previous["result"]["quality"]["90"]["strictZtfAndPs1Cells"],"TRIPLET_SUPPORT")
        result.update(evaluate(selected,base_usable))
        for radius,accepted in stellar_masks(np,tools,sky).items():
            masked=selected & accepted
            usable=masked.sum(axis=1)>=mask_protocol["minCommonSamplesPerCell"]
            mask_results[str(radius)]=dict(
                originalQualifiedCells=int(base_usable.sum()),retainedCells=int(usable.sum()),
                originalSamplesOnRetainedCells=int(selected[usable].sum()),
                maskedSamplesOnRetainedCells=int(masked[usable].sum()),
                allRejectedSamples=int((selected & ~accepted).sum()),
                masked=evaluate(masked,usable),
                sameCellsUnmasked=evaluate(selected,usable))
"""
    source=source[:start]+prefix+indent(body,"    ")+after+source[end:]
    scope=dict(__name__="m20_vphas_mask",__file__=str(driver),
               stellar_masks=masks,mask_results=measured,mask_protocol=protocol)
    exec(compile(source,str(driver),"exec"),scope)
    actual=scope["main"](root,work,assets)
    need(actual==prior and set(measured)=={"catalogue","1","2","4"},"PARENT_REPLAY_OR_ROSTER")
    for radius in ("1","2","4"):
        row=measured[radius]
        need(row["masked"]["threeBandCells"]==row["sameCellsUnmasked"]["threeBandCells"]==row["retainedCells"]
             and row["masked"]["shassaPixels"]==row["sameCellsUnmasked"]["shassaPixels"],"MATCHED_CONTROL_SUPPORT")
    return dict(schema="BKL046_M20_VPHAS_FIXED_STELLAR_MASK_V1",pins=PINS,protocol=protocol,result=measured,
                completeRemovalOfStellarHalosVerified=False,calibratedDiffuseContinuum=False,
                scientificClosures=0,nativeExecutions=0)


if __name__=="__main__":
    report=main(Path(sys.argv[1]),Path(sys.argv[2]),Path(sys.argv[3]))
    with Path(sys.argv[4]).open("x",encoding="utf-8",newline="\n") as stream:
        json.dump(report,stream,sort_keys=True,indent=2,allow_nan=False)
        stream.write("\n")
