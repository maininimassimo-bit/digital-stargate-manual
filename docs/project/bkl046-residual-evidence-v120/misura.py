"""Validate core-derived PSF flux on GD153 observed wings and a spectral reference."""
from collections import defaultdict
from hashlib import sha256
from io import BytesIO
from itertools import product
import json
from pathlib import Path
import sys

PLAN="9e0a721b4cfadb0e8b3ea50424d0b8ab5b15a2a1f967b81e5469cc12b0897f74"
R10="local16to22:median:r10"


def pin(raw):
    return sha256(raw).hexdigest()


def raw(path,key):
    data=path.read_bytes()
    assert pin(data)==key,path
    return data


def obj(path,key):
    return json.loads(raw(path,key))


def dump(path,value):
    data=(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    with path.open("xb") as stream:
        stream.write(data)
    assert path.read_bytes()==data
    return pin(data)


def main(root,deps,science,apertures,spectra,model):
    sys.path.insert(0,str(deps))
    import numpy as np
    from astropy.io import fits
    from numpy.polynomial.legendre import leggauss

    p=obj(root/"protocollo.json",PLAN)
    index=obj(science/"protocollo.json",p["acquisitionSha256"])
    phot=obj(apertures/"riscontro-verificato.json",p["apertureReportSha256"])
    reference=obj(spectra/"riscontro.json",p["spectralReportSha256"])
    assert reference["observationsSha256"]==p["apertureReportSha256"]
    selected=[row for row in phot["rows"] if R10 in row["measurements"]]
    assert len(selected)==len({row["file"] for row in selected})==20
    scope={"__name__":"pinned_model"}
    exec(compile(raw(model,p["modelSha256"]),str(model),"exec"),scope)
    fraction=scope["fractions"]
    nodes={}
    side=23
    centers=np.arange(-side//2+1,side//2+1)
    assert len(centers)==side and centers[side//2]==0
    for order in p["quadratureOrders"]:
        x,w=leggauss(order)
        nodes[order]=(centers[:,None]+x[None,:]/2,w)
    coarse,fine=p["quadratureOrders"]
    checks=[float(np.max(np.abs(fraction(f,.75,q,a,x,y,nodes[coarse])-
                 fraction(f,.75,q,a,x,y,nodes[fine]))))
            for f,q,a,x,y in product(p["modelFamilies"],(.7,1.),(0,45),(0.,.25),(-.5,.25))]
    assert max(checks)<2e-7
    shapes=[(1.,0.),*product(p["ellipticAspects"],p["ellipticAngles"])]
    pos=[value/4 for value in p["centroidOffsetQuarterPixels"]]
    specs=[(f,w,q,a,x,y) for f,w,(q,a),x,y in product(p["modelFamilies"],p["widths"],shapes,pos,pos)]
    bank=np.array([fraction(*row,nodes[coarse]) for row in specs])
    circular=np.array([i for i,row in enumerate(specs) if row[2]==1])
    modes=(("circular",circular),("elliptic",np.arange(len(bank))))
    pam_path=science/"source"/"UVIS1wfc3_map.fits"
    pam=fits.getdata(BytesIO(raw(pam_path,index["inputs"][pam_path.name]))).astype(float)
    output=[]
    details=[]
    bands=index["bands"]
    for row in selected:
        name=row["file"]
        file=science/"source"/name
        band=row["band"]
        recorded=row["measurements"][R10]
        center=np.asarray(row["center"])
        cx,cy=np.rint(center).astype(int)
        xx,yy=np.meshgrid(cx+centers,cy+centers)
        radii=(xx-center[0])**2+(yy-center[1])**2
        with fits.open(BytesIO(raw(file,index["inputs"][name])),memmap=False) as f:
            h=f[0].header
            s=f["SCI",1]
            assert h["TARGNAME"]=="GD153" and h["FILTER"]==band and h["PROPOSID"]==11450
            assert s.header["CCDCHIP"]==1 and s.header["BUNIT"]=="ELECTRONS"
            ox,oy=map(lambda k:abs(s.header[k]),("LTV1","LTV2"))
            assert ox==int(ox) and oy==int(oy)
            area=pam[yy+int(oy),xx+int(ox)]
            observed=(s.data[yy,xx].astype(float)*area-recorded["sky"]).ravel()
            err=(f["ERR",1].data[yy,xx].astype(float)*area).ravel()
            dq=f["DQ",1].data[yy,xx].ravel()
            seconds=float(h["EXPTIME"])
        rad=radii.ravel()
        all10=rad<=100
        fit=rad<=16
        wing=all10&~fit
        assert (dq[all10]==0).all() and np.isfinite(observed[all10]).all()
        assert np.isfinite(err[fit]).all() and (err[fit]>0).all()
        assert abs(observed[all10].sum()/seconds-recorded["rate"])<1e-7
        wing_rate=float(observed[wing].sum()/seconds)
        assert wing_rate>0
        spectral=reference["prediction"]["composite"]["bands"][band]["countRate"]
        ee=phot["eeFractions"]["10"][bands.index(band)]
        measured_total=recorded["rate"]/ee
        result=dict(file=name,visit=row["visit"],band=band,calSpecRate=spectral,
                    measuredWingRate=wing_rate,measuredR10Rate=recorded["rate"],
                    eeCorrectedR10RelativeToCalSpec=measured_total/spectral-1,
                    fitPixels=int(fit.sum()),wingPixels=int(wing.sum()))
        saved=dict(file=name,observedWingElectrons=observed[wing].tolist(),exposureSeconds=seconds)
        weights=1/err[fit]**2
        for role,ids in modes:
            wing_bank=bank[ids]
            design=wing_bank[:,fit]
            cross=design@(weights*observed[fit])
            square=(design*design)@weights
            assert (square>0).all()
            score=np.maximum(cross,0)**2/square
            pick=int(np.argmax(score))
            amplitude=float(cross[pick]/square[pick])
            assert amplitude>0
            prediction=amplitude*wing_bank[pick,wing]
            result[role]=dict(relativeWingFluxError=float(prediction.sum()/seconds/wing_rate-1),
                              totalRate=amplitude/seconds,relativeTotalToCalSpec=amplitude/seconds/spectral-1)
            saved[role]=dict(psf=list(specs[int(ids[pick])]),predictedWingElectrons=prediction.tolist())
        output.append(result)
        details.append(saved)
    group=defaultdict(list)
    for row in output:
        group[row["band"]].append(row)
    statistics={}
    for band,rows in group.items():
        scores={}
        for role in ("circular","elliptic"):
            scores[role]=dict(absWingMedian=float(np.median([abs(x[role]["relativeWingFluxError"]) for x in rows])),
                              absTotalCalSpecMedian=float(np.median([abs(x[role]["relativeTotalToCalSpec"]) for x in rows])))
        statistics[band]=dict(n=len(rows),**scores)
    details_pin=dump(root/"predizioni.json",details)
    result=dict(schema=p["schema"],protocolSha256=PLAN,detailsSha256=details_pin,rows=output,
                byBand=statistics,visits=len({row["visit"] for row in output}),selectedExposures=len(output),
                maximumConvergenceError=max(checks),referenceThroughputEpoch=reference["referenceThroughputEpoch"],
                absoluteCentroidTruth=False,fluxReference="CALSPEC conditional on pinned instrument response",
                nativeExecutions=0,scientificClosure=False)
    print(dump(root/"riepilogo.json",result),statistics)


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
