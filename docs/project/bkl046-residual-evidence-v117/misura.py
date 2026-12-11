"""Measure how unknown profile and width affect centering under mixed noise."""
from hashlib import sha256
from itertools import product
import json
from math import log, pi, sqrt
from pathlib import Path
import sys

import numpy as np
from numpy.polynomial.legendre import leggauss

PLAN="dab757b8274ca4d2a8aea160cd1b1ab62e7ef8c6ad459314ab85c41077af7cf2"


def pin(raw):
    return sha256(raw).hexdigest()


def fractions(profile,width,x,y,centers,order):
    nodes,weights=leggauss(order)
    coordinates=np.asarray(centers)[:,None]+nodes[None,:]/2
    dx=(coordinates-x)**2
    dy=(coordinates-y)**2
    if profile=="gaussian":
        sigma=width/(2*sqrt(2*log(2)))
        one=weights/(sqrt(2*pi)*sigma*2)
        return np.outer(np.exp(-dy/(2*sigma*sigma))@one,np.exp(-dx/(2*sigma*sigma))@one).ravel()
    beta=float(profile.split("-")[1])
    scale=width/(2*sqrt(2**(1/beta)-1))
    norm=(beta-1)/(pi*scale*scale)
    radius=(dy[:,:,None,None]+dx[None,None,:,:])/(scale*scale)
    values=norm*(1+radius)**(-beta)
    return np.einsum("iajb,a,b->ij",values,weights,weights).ravel()/4


def fit(data,templates,read_variance):
    # Profile out the intercept and source amplitude. Clip negative amplitude to zero.
    weights=1/(np.maximum(data,0)+read_variance)
    sw=weights.sum(axis=1,keepdims=True)
    wy=weights*data
    sy=wy.sum(axis=1,keepdims=True)
    s=weights@templates.T
    ss=weights@(templates*templates).T
    ys=wy@templates.T
    variance=ss-s*s/sw
    assert (variance>0).all()
    covariance=ys-s*sy/sw
    gain=np.maximum(covariance,0)**2/variance
    best=np.argmax(gain,axis=1)
    rows=np.arange(len(data))
    flux=np.maximum(covariance[rows,best],0)/variance[rows,best]
    return best,flux


def stats(values):
    return dict(median=float(np.median(values)),p90=float(np.quantile(values,.9)),
                maximum=float(np.max(values)))


def report(cases,best,flux,truth,phase,source):
    picked=[cases[index] for index in best]
    position=np.array([(row[2],row[3]) for row in picked])
    errors=np.linalg.norm(position-np.asarray(phase),axis=1)
    flux_err=np.abs(flux/source-1)
    return dict(centroidErrorPixels=stats(errors),integratedFluxAbsoluteFraction=stats(flux_err),
                correctProfile=sum(row[0]==truth[0] for row in picked),
                correctWidth=sum(row[1]==truth[1] for row in picked),
                positionBoundary=int(np.count_nonzero(np.max(np.abs(position),axis=1)==.5)),
                withinPointOnePixel=int(np.count_nonzero(errors<=.10000000001)))


def write(path,value):
    raw=(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    with path.open("xb") as output:
        output.write(raw)
    assert path.read_bytes()==raw
    return pin(raw)


def main(plan_path,out):
    raw=plan_path.read_bytes()
    assert pin(raw)==PLAN
    plan=json.loads(raw)
    assert np.__version__=="2.3.5"
    centers=plan["pixelCenters"]
    locations=[v/10 for v in plan["gridPositionTenths"]]
    combos=list(product(plan["profiles"],plan["widthsPixels"],locations,locations))
    coarse,fine=plan["quadratureOrders"]
    bank=np.array([fractions(*case,centers,coarse) for case in combos])
    assert len(bank)==2178 and (bank>0).all() and (bank.sum(axis=1)<=1+1e-10).all()
    rng=np.random.Generator(np.random.PCG64(plan["seed"]))
    output=[]
    rows=[]
    n=plan["replicatesPerScene"]
    sigma=plan["readNoiseElectronsRms"]
    background=plan["backgroundElectronsPerPixel"]
    for profile,width,phase,flux in product(plan["truthProfiles"],plan["truthWidths"],
                                          plan["truthPhases"],plan["sourceElectrons"]):
        exact=fractions(profile,width,*phase,centers,fine)
        discrepancy=float(np.max(np.abs(exact-fractions(profile,width,*phase,centers,coarse))))
        assert discrepancy<=plan["perPixelIntegralTolerance"]
        data=rng.poisson(background+flux*exact,(n,len(exact)))+rng.normal(0,sigma,(n,len(exact)))
        shared={"profile":profile,"width":width,"phase":phase,"sourceElectrons":flux,
                "integrationMaximumPerPixelError":discrepancy}
        modes={}
        for mode in ("fixed","free"):
            indices=np.array([i for i,c in enumerate(combos) if c[:2]==(profile,width)]) if mode=="fixed" else np.arange(len(bank))
            best,predicted=fit(data,bank[indices],sigma*sigma)
            chosen=indices[best]
            modes[mode]=report(combos,chosen,predicted,(profile,width),phase,flux)
            rows.append(dict(shared,mode=mode,candidateIndices=chosen.tolist(),fluxEstimates=predicted.tolist()))
        output.append(dict(shared,**modes))
    assert len(output)==24 and len(rows)==48
    detail=write(out/"stima.json",rows)
    result=dict(schema=plan["schema"],protocolSha256=PLAN,detailsSha256=detail,
                scenes=len(output),replicatesPerScene=n,templates=len(combos),results=output,
                independentAstronomicalCases=0,pixInsightStarted=False,scientificClosure=False)
    print(write(out/"riepilogo.json",result))


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
