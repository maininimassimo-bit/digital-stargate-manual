"""Compare nested circular and elliptic templates on off-grid truth."""
from hashlib import sha256
from itertools import product
import json
from math import cos, log, pi, radians, sin, sqrt
from pathlib import Path
import sys

import numpy as np
from numpy.polynomial.legendre import leggauss

PLAN="9e9a45c4e6f8ddf6e8b9890d2a690304c936310b0acc68a3c94a0e02eb9fcc88"


def pin(raw):
    return sha256(raw).hexdigest()


def fractions(profile,width,aspect,theta,x,y,quadrature):
    coordinates,weights=quadrature
    dx=coordinates[None,None,:,:]-x
    dy=coordinates[:,:,None,None]-y
    angle=radians(theta)
    major=cos(angle)*dx+sin(angle)*dy
    minor=(-sin(angle)*dx+cos(angle)*dy)/aspect
    radius=major*major+minor*minor
    if profile=="gaussian":
        sigma=width/(2*sqrt(2*log(2)))
        density=np.exp(-radius/(2*sigma*sigma))/(2*pi*sigma*sigma*aspect)
    else:
        beta=float(profile.removeprefix("moffat-"))
        scale=width/(2*sqrt(2**(1/beta)-1))
        density=(beta-1)*(1+radius/(scale*scale))**(-beta)/(pi*scale*scale*aspect)
    return (np.einsum("iajb,a,b->ij",density,weights,weights)/4).ravel()


def stats(values):
    return dict(median=float(np.median(values)),p90=float(np.quantile(values,.9)),
                maximum=float(np.max(values)))


def main(root,plan_path,fitter_path):
    raw=plan_path.read_bytes()
    assert pin(raw)==PLAN and np.__version__=="2.3.5"
    plan=json.loads(raw)
    fitter=fitter_path.read_bytes()
    assert pin(fitter)==plan["fitterSha256"]
    prior={"__name__":"pinned_fit"}
    exec(compile(fitter,str(fitter_path),"exec"),prior)
    locations=[value/10 for value in plan["gridPositionTenths"]]
    shapes=[(1.,0.),*product(plan["templateAspects"],plan["templateOrientationsDegrees"])]
    grid=[(p,w,q,t,x,y) for p,w,(q,t),x,y in product(
        plan["profiles"],plan["widthsPixels"],shapes,locations,locations)]
    probe={}
    for order in plan["quadratureOrders"]:
        nodes,weights=leggauss(order)
        probe[order]=(np.asarray(plan["pixelCenters"])[:,None]+nodes[None,:]/2,weights)
    coarse,fine=plan["quadratureOrders"]
    precision=plan["perPixelIntegralTolerance"]
    for profile in plan["profiles"]:
        aligned=(profile,.55,1.,0.,.1,-.2)
        original=prior["fractions"](profile,.55,.1,-.2,plan["pixelCenters"],coarse)
        assert np.max(np.abs(fractions(*aligned,probe[coarse])-original))<1e-12
        for x,y in ((0.,0.),(.1,.1),(.4,-.4),(-.5,-.5)):
            compact=(profile,.55,.65,45,x,y)
            assert np.max(np.abs(fractions(*compact,probe[coarse])-fractions(*compact,probe[fine])))<=precision
    templates=np.array([fractions(*case,probe[coarse]) for case in grid])
    assert templates.shape==(13068,49) and (templates>0).all()
    assert (templates.sum(axis=1)<=1+precision).all()
    circular=np.array([i for i,case in enumerate(grid) if case[2]==1])
    rng=np.random.Generator(np.random.PCG64(plan["seed"]))
    n=plan["replicatesPerScene"]
    read_noise=plan["readNoiseElectronsRms"]
    output=[]
    details=[]
    for profile,geometry,phase,flux in product(plan["truthProfiles"],plan["truthGeometry"],
                                              plan["truthPhases"],plan["sourceElectrons"]):
        truth=(profile,geometry["majorFwhm"],geometry["aspect"],geometry["orientationDegrees"],*phase)
        reference=fractions(*truth,probe[fine])
        error=float(np.max(np.abs(reference-fractions(*truth,probe[coarse]))))
        assert error<=precision
        assert truth not in grid and all(axis not in locations for axis in phase)
        data=rng.poisson(plan["backgroundElectronsPerPixel"]+flux*reference,(n,len(reference)))
        data=data+rng.normal(0,read_noise,(n,len(reference)))
        info=dict(truthProfile=profile,truthGeometry=geometry,phase=phase,sourceElectrons=flux,
                  quadratureMaximumError=error)
        results={}
        for mode,allowed in (("circular",circular),("elliptic",np.arange(len(grid)))):
            best,amplitude=prior["fit"](data,templates[allowed],read_noise*read_noise)
            indices=allowed[best]
            cases=[grid[index] for index in indices]
            positions=np.array([case[-2:] for case in cases])
            errors=np.linalg.norm(positions-np.asarray(phase),axis=1)
            fractional=np.abs(amplitude/flux-1)
            results[mode]=dict(centroidErrorPixels=stats(errors),integratedFluxAbsoluteFraction=stats(fractional),
                usesNonCircularTemplate=sum(case[2]<1 for case in cases),
                correctProfile=sum(case[0]==profile for case in cases))
            details.append(dict(info,mode=mode,candidateIndices=indices.tolist(),fluxEstimates=amplitude.tolist()))
        output.append(dict(info,**results))
    assert len(output)==24 and len(details)==48
    data=prior["write"](root/"stima.json",details)
    report=dict(schema=plan["schema"],protocolSha256=PLAN,detailsSha256=data,
                templates=len(grid),circularTemplates=len(circular),scenes=len(output),
                replicatesPerScene=n,results=output,independentAstronomicalCases=0,
                pixInsightStarted=False,scientificClosure=False)
    print(prior["write"](root/"riepilogo.json",report))


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
