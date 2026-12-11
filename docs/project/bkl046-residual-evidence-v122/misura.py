"""Compare empirical WFC3 PSFs on the frozen GD153 wing mask."""
import ast
from collections import defaultdict
from hashlib import sha256
from io import BytesIO
from itertools import product
import json
from pathlib import Path
import sys

PLAN="00415efde15a9cb1acdae6d3c711c32e52e648d43cd04a338d5ecb24adfbc7e7"
R10="local16to22:median:r10"


def pin(raw):
    return sha256(raw).hexdigest()


def read(path,expected):
    raw=path.read_bytes()
    assert pin(raw)==expected,path
    return raw


def obj(path,expected):
    return json.loads(read(path,expected))


def dump(path,value):
    raw=(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    with path.open("xb") as stream:
        stream.write(raw)
    assert path.read_bytes()==raw
    return pin(raw)


def main(root,deps,previous,science,apertures,held,library):
    sys.path.insert(0,str(deps))
    import numpy as np
    from astropy.io import fits

    p=obj(root/"protocollo.json",PLAN)
    prior=obj(previous/"riepilogo.json",p["primaryReportSha256"])
    original={row["file"]:row for row in obj(previous/"predizioni.json",prior["detailsSha256"])}
    index=obj(science/"protocollo.json",p["acquisitionSha256"])
    aperture=obj(apertures/"riscontro-verificato.json",p["apertureReportSha256"])
    lib=obj(held/"protocollo.json",p["libraryPlanSha256"])
    loaded=ast.parse(read(held/"check_dither_gaps.py",p["libraryHelperSha256"]))
    requested={"primary","plane_index","sample"}
    functions=[node for node in loaded.body if isinstance(node,ast.FunctionDef) and node.name in requested]
    assert {node.name for node in functions}==requested
    helpers=dict(np=np,fits=fits,exact=read,p=lib)
    exec(compile(ast.Module(body=functions,type_ignores=[]),"pinned_empirical_psf","exec"),helpers)
    primary,node,sample=(helpers[key] for key in ("primary","plane_index","sample"))
    models={}
    for band,n in lib["focusPlanes"].items():
        models[band]=(primary(library/f"PSFSTD_WFC3UV_{band}.fits",(56,101,101)),
                      primary(library/f"STDPBF_WFC3UV_{band}.fits",(n,56,101,101)))
    pam_path=science/"source"/"UVIS1wfc3_map.fits"
    pam=fits.getdata(BytesIO(read(pam_path,index["inputs"][pam_path.name]))).astype(float)
    support=np.arange(-11,12)
    offsets=[x/4 for x in p["centerOffsetsQuarterPixels"]]
    by_file={row["file"]:row for row in aperture["rows"] if R10 in row["measurements"]}
    rows=[]
    details=[]
    for baseline in prior["rows"]:
        name=baseline["file"]
        target=by_file[name]
        band=target["band"]
        cx,cy=np.rint(target["center"]).astype(int)
        xx,yy=np.meshgrid(cx+support,cy+support)
        radius=(xx-target["center"][0])**2+(yy-target["center"][1])**2
        with fits.open(BytesIO(read(science/"source"/name,index["inputs"][name])),memmap=False) as h:
            sci=h["SCI",1]
            assert h[0].header["TARGNAME"]=="GD153" and h[0].header["FILTER"]==band and sci.header["CCDCHIP"]==1
            dx,dy=(abs(sci.header[k]) for k in ("LTV1","LTV2"))
            assert dx==int(dx) and dy==int(dy)
            area=pam[yy+int(dy),xx+int(dx)]
            obs=(sci.data[yy,xx].astype(float)*area-target["measurements"][R10]["sky"]).ravel()
            noise=(h["ERR",1].data[yy,xx].astype(float)*area).ravel()
            dq=h["DQ",1].data[yy,xx].ravel()
            seconds=float(h[0].header["EXPTIME"])
        fit=radius.ravel()<=16
        r10=radius.ravel()<=100
        wing=r10&~fit
        assert dq[r10].sum()==0 and np.isfinite(obs[r10]).all()
        assert (noise[fit]>0).all() and np.isfinite(noise[fit]).all()
        assert int(fit.sum())==baseline["fitPixels"] and int(wing.sum())==baseline["wingPixels"]
        assert obs[wing].tolist()==original[name]["observedWingElectrons"] and seconds==original[name]["exposureSeconds"]
        assert abs(float(obs[r10].sum()/seconds)-baseline["measuredR10Rate"])<1e-7
        detector=np.array(target["center"])+[dx,dy]
        (standard,grid_s),(focus,grid_f)=models[band]
        node_s=node(grid_s,detector,1)
        node_f=node(grid_f,detector,1)
        empirical=(("standard",[(-1,standard[node_s])]),
                   ("focus",[(i,focus[i,node_f]) for i in range(0,len(focus),2)]))
        weight=1/noise[fit]**2
        exposure=dict(file=name,band=band,visit=target["visit"],heldoutPixels=int(wing.sum()),
                      measuredWingRate=baseline["measuredWingRate"],catalogReferenceRate=baseline["calSpecRate"],
                      matchedAnalyticWing=dict(circular=baseline["circular"]["relativeWingFluxError"],
                                               elliptic=baseline["elliptic"]["relativeWingFluxError"]))
        raw=dict(file=name,measuredWingElectrons=obs[wing].tolist(),exposureSeconds=seconds)
        for role,pool in empirical:
            specs=[]
            bank=[]
            for (plane,template),x,y in product(pool,offsets,offsets):
                specs.append((plane,x,y))
                bank.append(sample(template,xx.ravel()-cx-x,yy.ravel()-cy-y))
            bank=np.asarray(bank)
            train=bank[:,fit]
            cross=train@(weight*obs[fit])
            variance=(train*train)@weight
            assert (variance>0).all()
            scores=np.maximum(cross,0)**2/variance
            chosen=int(np.argmax(scores))
            amplitude=float(cross[chosen]/variance[chosen])
            assert amplitude>0 and scores[chosen]>0
            pred=amplitude*bank[chosen]
            wing_rate=float(pred[wing].sum()/seconds)
            ee=aperture["eeFractions"]["10"][index["bands"].index(band)]
            r10_rate=float(pred[r10].sum()/seconds)
            exposure[role]=dict(plane=specs[chosen][0],offset=list(specs[chosen][1:]),
                detectorNode=node_s if role=="standard" else node_f,
                relativeWingFluxError=wing_rate/baseline["measuredWingRate"]-1,
                r10CorrectedRelativeToCalSpec=r10_rate/ee/baseline["calSpecRate"]-1)
            raw[role]=dict(wingElectrons=pred[wing].tolist(),r10Electrons=float(pred[r10].sum()))
        rows.append(exposure)
        details.append(raw)
    assert len(rows)==20 and sum(r["heldoutPixels"] for r in rows)==5272
    grouped=defaultdict(list)
    for row in rows:
        grouped[row["band"]].append(row)
    table={}
    for band,sample_rows in grouped.items():
        table[band]=dict(n=len(sample_rows))
        for role in ("standard","focus"):
            table[band][role]=dict(medianAbsWing=float(np.median(
                [abs(x[role]["relativeWingFluxError"]) for x in sample_rows])),
                medianAbsR10CalSpec=float(np.median(
                [abs(x[role]["r10CorrectedRelativeToCalSpec"]) for x in sample_rows])))
    details_pin=dump(root/"predizioni.json",details)
    answer=dict(schema=p["schema"],protocolSha256=PLAN,detailsSha256=details_pin,
                rows=rows,byBand=table,observations=20,visits=len({r["visit"] for r in rows}),
                absoluteCentroidTruth=False,nativeExecutions=0,scientificClosure=False)
    print(dump(root/"riepilogo.json",answer),table)


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
