"""Compare seasonal survey images on the IC1805 background grid."""
from hashlib import sha256
import json
from pathlib import Path
import sys


def read(path, expected):
    raw=path.read_bytes()
    assert sha256(raw).hexdigest()==expected,path
    return raw


def rank(np, cells, values, fraction):
    order=np.lexsort((cells,-values))
    return set(map(int,cells[order[:int(np.ceil(len(cells)*fraction))]]))


def edges(np, keep, grid):
    x,y=grid.T
    return {k:int((keep&f).sum()) for k,f in
            (("left",x<2),("right",x>=14),("top",y<2),("bottom",y>=10))}


def main():
    root,volume,deps,output=map(Path,sys.argv[1:])
    sys.path.insert(0,str(root))
    from seleziona import geometry,check
    scope,ctx=geometry(volume,deps)
    np,fits,WCS=(scope[key] for key in ("np","fits","WCS"))
    pp=root/"protocollo.json"
    p=json.loads(pp.read_bytes())
    selection=read(root/"selezione.json",p["selection"])
    receipt=json.loads(read(root/"acquisizione.json",p["receipt"]))
    assert receipt["selectionSha256"]==sha256(selection).hexdigest()
    inputs={role:root/info["file"] for role,info in receipt["sources"].items()}
    for role,path in inputs.items():
        record=receipt["sources"][role]
        assert path.stat().st_size==record["bytes"]
        check(path,record["sha256"])
    sky=ctx["sample_sky"].icrs
    grid=ctx["grid"]
    with fits.open(inputs["Calibrated"]) as a, fits.open(inputs["Star-Removed"]) as b:
        assert len(a)==1 and len(b)==2
        ax,bx=a[0],b[0]
        assert ax.header["BUNIT"]==bx.header["BUNIT"]=="Jy"
        assert ax.header["FILTER"]==bx.header["FILTER"]
        assert ax.shape==bx.shape==b[1].shape==(4000,4000)
        wa,wb=(WCS(h.header,naxis=2) for h in (ax,bx))
        coords=np.column_stack(wa.world_to_pixel(sky))
        assert np.array_equal(coords,np.column_stack(wb.world_to_pixel(sky)))
        pixels=np.rint(coords).astype(int)
        assert (pixels>=0).all() and (pixels<4000).all()
        x,y=pixels.T
        raw,img,flag=ax.data[y,x],bx.data[y,x],b[1].data[y,x]
        assert set(np.unique(flag))=={0.,1.}
        finite=np.isfinite(raw)&np.isfinite(img)
        common=finite & (flag==0)
        altered=(raw!=img)&finite
        assert not (altered & (flag==0)).any()
        scale=float(np.sqrt(abs(np.linalg.det(wa.pixel_scale_matrix)))*3600)
        used=(int(ax.header["NCOMBINE"]),int(bx.header["NCOMBINE"]))
        assert used[0]==used[1]
    limits=p["minimumSites"]
    gather=lambda z:z.reshape(len(grid),-1)
    raw,img,finite,common=map(gather,(raw,img,finite,common))
    supported=common.sum(axis=1)>=limits
    sampled=np.flatnonzero(supported)
    cells=[]
    for i,(x,y) in enumerate(grid):
        if supported[i]:
            mask=common[i]
            measure=float(np.median(raw[i,mask]))
            assert measure==float(np.median(img[i,mask]))
            filled=float(np.median(img[i,finite[i]]))
            unfiltered=float(np.median(raw[i,finite[i]]))
            cells.append(dict(index=i,x=int(x),y=int(y),unfilledSites=int(mask.sum()),
                              unfilledJy=measure,filledJy=filled,calibratedJy=unfiltered))
    mask_modes={}
    ranks={}
    for mode in ("unfilledJy","filledJy","calibratedJy"):
        brightness=np.array([cell[mode] for cell in cells])
        ranks[mode]=rank(np,sampled,brightness,p["upperFraction"])
        kept=supported.copy()
        kept[list(ranks[mode])]=False
        edge=edges(np,kept,grid)
        mask_modes[mode]=dict(excluded=len(ranks[mode]),free=int(kept.sum()),edges=edge,
                              sufficient=all(n>=p["minimumCellsPerEdge"] for n in edge.values()))
    for mode in ("filledJy","calibratedJy"):
        one,two=ranks[mode],ranks["unfilledJy"]
        mask_modes[mode]["changedAgainstUnfilled"]=len(one^two)
    comparisons=[]
    lookup={c["index"]:c["unfilledJy"] for c in cells}
    for spec in p["igaps"]:
        data=json.loads(read(volume/spec["folder"]/"riepilogo.json",spec["sha"]))
        parts=data["exposures"] if spec["version"]==155 else data["traces"]
        for label,part in parts.items():
            rows=part["modes"]["halpha"]["samplesByCell"] if spec["version"]==155 else part["cellsByCoordinate"]
            ids=np.array([x["x"]+16*x["y"] for x in rows if x["x"]+16*x["y"] in lookup],dtype=int)
            if len(ids)<p["minimumComparisonCells"]:
                comparisons.append(dict(version=spec["version"],pair=label,cells=len(ids),state="LOW_COUNTS"))
                continue
            picked=set(map(int,ids))
            rows=[r for r in rows if r["x"]+16*r["y"] in picked]
            mdw=rank(np,ids,np.asarray([lookup[i] for i in ids]),p["upperFraction"])
            views=[rank(np,ids,np.asarray([(row["values"] if spec["version"]==155 else
                     row["observedHalpha"])[i] for row in rows]),p["upperFraction"]) for i in range(2)]
            jaccard=[len(mdw&side)/len(mdw|side) for side in views]
            comparisons.append(dict(version=spec["version"],pair=label,cells=len(ids),
                                    state="MEASURED",jaccardByView=jaccard))
    result=dict(schema=p["schema"],protocolSha256=sha256(pp.read_bytes()).hexdigest(),
                pixelScaleArcsec=scale,contributorsPerStack=list(used),finiteSites=int(finite.sum()),
                nonFilledSites=int(common.sum()),editedSites=int(altered.sum()),
                coveredCells=int(supported.sum()),unmaskedEdges=edges(np,supported,grid),
                masks=mask_modes,pairedIGAPSComparisons=comparisons,cells=cells,
                scienceClosures=0,nativeExecutions=0)
    with output.open("x",encoding="utf-8",newline="\n") as stream:
        json.dump(result,stream,indent=2,sort_keys=True,allow_nan=False)
        stream.write("\n")
    print(json.dumps({k:v for k,v in result.items() if k!="cells"}))


if __name__=="__main__":
    main()
