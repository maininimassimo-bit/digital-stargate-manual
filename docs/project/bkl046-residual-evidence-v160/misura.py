"""Compare MDW with the clean VTSS part of the Finkbeiner composite at 6 arcmin."""
from collections import Counter
from hashlib import sha256
import json
from math import sqrt, log
from pathlib import Path
import sys
import warnings


def read(path, expected):
    raw=path.read_bytes()
    assert sha256(raw).hexdigest()==expected,path
    return raw


def rank(np, values, ids):
    ordered=np.lexsort((ids,values))
    inverse=np.empty(len(values),dtype=float)
    inverse[ordered]=np.arange(len(values))
    return inverse


def smooth(np, data, mask, xy, scale, policy):
    sigma=(policy["beamFwhmArcsec"]/scale)/sqrt(8*log(2))
    step=policy["gridStepPx"]
    radii=np.arange(-policy["halfWidthSteps"],policy["halfWidthSteps"]+1)*step
    dx,dy=np.meshgrid(radii,radii)
    dx,dy=dx.ravel(),dy.ravel()
    weights=np.exp(-(dx**2+dy**2)/(2*sigma**2))
    estimates=[]
    support=[]
    for start in range(0,len(xy),128):
        px,py=xy[start:start+128].T
        x=px[:,None]+dx
        y=py[:,None]+dy
        inside=(x>=0)&(x<data.shape[1])&(y>=0)&(y<data.shape[0])
        x=np.clip(x,0,data.shape[1]-1)
        y=np.clip(y,0,data.shape[0]-1)
        flux=data[y,x]
        good=inside&(mask[y,x]==0)&np.isfinite(flux)
        mass=good@weights
        values=np.where(good,flux,0)@weights
        estimates.extend(np.divide(values,mass,out=np.zeros_like(values),where=mass>0))
        support.extend(mass/weights.sum())
    return np.asarray(estimates),np.asarray(support)


def main():
    root,volume,deps,out=map(Path,sys.argv[1:])
    protocol_path=root/"protocollo.json"
    p=json.loads(protocol_path.read_bytes())
    mdw=volume/"BKL046-IC1805-MDW-referencia-v1"
    code=read(mdw/"seleziona.py",p["geometryScript"])
    local={"__name__":"verified_geometry"}
    exec(compile(code,str(mdw/"seleziona.py"),"exec"),local)
    scope,ctx=local["geometry"](volume,deps)
    np,fits,WCS=(scope[k] for k in ("np","fits","WCS"))
    from astropy import units as u
    from astropy.wcs import FITSFixedWarning
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    prior=json.loads(read(mdw/"riepilogo.json",p["mdwReport"]))
    for item in p["files"]:
        path=root/item["file"]
        assert path.stat().st_size==item["bytes"]
        local["check"](path,item["sha256"])
    mdw_path=mdw/"1816-star-removed.fits"
    local["check"](mdw_path,p["mdwAssetSha256"])
    sky=ctx["sample_sky"]
    gal=sky.galactic
    grid=ctx["grid"]
    with fits.open(root/"Halpha_map.fits") as data,fits.open(root/"Halpha_mask.fits") as mask:
        iv,mv=data[0],mask[0]
        assert iv.shape==mv.shape==(4320,8640)
        xy=np.column_stack(WCS(mv.header,naxis=2).world_to_pixel(gal))
        assert np.array_equal(xy,np.column_stack(WCS(iv.header,naxis=2).world_to_pixel(gal)))
        manual=np.column_stack((4319.5-24*gal.l.wrap_at(180*u.deg).deg,2159.5+24*gal.b.deg))
        assert float(np.max(abs(xy-manual)))<1e-6
        rounded=np.rint(xy).astype(int)
        x,y=rounded.T
        bits=mv.data[y,x]
        flags={str(int(v)):int(n) for v,n in zip(*np.unique(bits,return_counts=True),strict=True)}
        pix=np.floor(xy).astype(int)
        dx,dy=(xy-pix).T
        valid=np.ones(len(x),dtype=bool)
        composite=np.zeros(len(x))
        for i,wx in ((0,1-dx),(1,dx)):
            for j,wy in ((0,1-dy),(1,dy)):
                xx,yy=pix[:,0]+i,pix[:,1]+j
                flag=mv.data[yy,xx]
                values=iv.data[yy,xx]
                ok=((flag&2)!=0)&((flag&4)==0)&((flag&248)==0)&np.isfinite(values)
                valid &= ok
                composite += np.where(ok,values,0)*wx*wy
    with fits.open(mdw_path) as mf:
        h=mf[0]
        world=WCS(h.header,naxis=2)
        scale=float(np.sqrt(abs(np.linalg.det(world.pixel_scale_matrix)))*3600)
        assert abs(scale-prior["pixelScaleArcsec"])<1e-10
        pixels=np.rint(np.column_stack(world.world_to_pixel(sky.icrs))).astype(int)
        aux=np.zeros(len(xy))
        mass=np.zeros(len(xy))
        aux[valid],mass[valid]=smooth(np,h.data,mf[1].data,pixels[valid],scale,p["smoothing"])
    combined=(valid&(mass>=p["smoothing"]["minWeightFraction"])).reshape(192,-1)
    c=composite.reshape(192,-1)
    m=aux.reshape(192,-1)
    cells=[]
    baseline={v["index"]:v["unfilledJy"] for v in prior["cells"]}
    for i in np.flatnonzero(combined.sum(axis=1)>=p["minSitesPerCell"]):
        if int(i) not in baseline:
            continue
        mask=combined[i]
        cells.append(dict(cell=int(i),x=int(grid[i,0]),y=int(grid[i,1]), commonSites=int(mask.sum()),
                          compositeRayleigh=float(np.median(c[i,mask])),
                          mdwSmoothedJy=float(np.median(m[i,mask])),mdwRawJy=baseline[int(i)]))
    results={}
    if len(cells)>=p["minimumComparisonCells"]:
        ids=np.asarray([c["cell"] for c in cells])
        vectors={key:np.asarray([cell[key] for cell in cells])
                  for key in ("compositeRayleigh","mdwSmoothedJy","mdwRawJy")}
        truth=rank(np,vectors["compositeRayleigh"],ids)
        top=int(np.ceil(len(cells)*.25))
        brightest=set(ids[np.argpartition(truth,-top)[-top:]])
        for mode in ("mdwSmoothedJy","mdwRawJy"):
            ranks=rank(np,vectors[mode],ids)
            matched=set(ids[np.argpartition(ranks,-top)[-top:]])
            results[mode]=dict(spearmanRank=float(np.corrcoef(truth,ranks)[0,1]),
                               highestQuartileJaccard=len(brightest&matched)/len(brightest|matched),
                               quartileSize=top)
    geom_cells=valid.reshape(192,-1).sum(axis=1)>=p["minSitesPerCell"]
    report=dict(schema=p["schema"],protocolSha256=sha256(protocol_path.read_bytes()).hexdigest(),
                nearestMaskCounts=flags,bilinearAllCornersCleanVTSS=int(valid.sum()),
                cellsWithCleanVTSSGeometry=int(geom_cells.sum()),
                commonOpticalCells=len(cells),cells=cells,comparison=results,
                edgesWithIndependentSixArcminCoverage=dict(
                    left=int((geom_cells&(grid[:,0]<2)).sum()),
                    right=int((geom_cells&(grid[:,0]>=14)).sum()),
                    top=int((geom_cells&(grid[:,1]<2)).sum()),
                    bottom=int((geom_cells&(grid[:,1]>=10)).sum())),
                distinctSkyFields=1,absoluteFluxTransferValidated=False,
                scientificClosures=0,nativeExecutions=0)
    with out.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(report,f,indent=2,allow_nan=False,sort_keys=True)
        f.write("\n")
    print(json.dumps({k:v for k,v in report.items() if k!="cells"}))


if __name__=="__main__":
    main()
