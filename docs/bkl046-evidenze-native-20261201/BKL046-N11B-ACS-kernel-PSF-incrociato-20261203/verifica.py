from hashlib import sha256
import json
from pathlib import Path
import sys


SOURCES=("4662155977262804480","4662155977262805504","4662155977299073920")


def main():
    directory,runtime,support=map(Path,sys.argv[1:])
    sys.path.insert(0,str(support))
    sys.path.insert(0,str(runtime))
    import numpy as np
    from scipy.optimize import minimize
    from scipy.signal import convolve2d

    iy,ix=np.mgrid[-11:12,-11:12]
    radius2=ix*ix+iy*iy
    target_core=radius2<=9
    reference=radius2<=25
    plane_basis=np.stack([np.ones_like(ix),ix,iy],axis=-1)
    ky,kx=np.mgrid[-2:3,-2:3]
    rings=kx*kx+ky*ky
    ring_radii=np.array([0.,1.,2.,4.])
    basis=[(rings==r).astype(float)/(rings==r).sum() for r in ring_radii]
    identity=np.asarray([1.,0.,0.,0.])

    def prep(image,valid):
        if image.shape!=radius2.shape or valid.shape!=image.shape or not valid[reference].all():
            raise ValueError("Both input exposures must cover every reference pixel")
        if not np.isfinite(image[valid]).all():
            raise ValueError("Nonfinite covered input")
        outer=(radius2>=36)&(radius2<=100)&valid
        if outer.sum()<30:
            raise ValueError("Insufficient background support")
        xy=plane_basis[outer]
        first=np.linalg.lstsq(xy,image[outer],rcond=None)[0]
        errors=image[outer]-xy@first
        med=np.median(errors)
        mad=1.4826*np.median(np.abs(errors-med))
        accept=np.abs(errors-med)<=3*mad if mad>0 else np.ones(len(errors),dtype=bool)
        if accept.sum()<30:
            raise ValueError("Insufficient valid background data")
        plane=plane_basis@np.linalg.lstsq(xy[accept],image[outer][accept],rcond=None)[0]
        signal=np.where(valid,image-plane,0)
        norm=signal[reference].sum()
        if norm<=0:
            raise ValueError("Nonpositive flux")
        return signal/norm

    def design(image):
        return np.stack([convolve2d(image,kernel,mode="same",boundary="fill")[target_core] for kernel in basis],axis=1)

    def loss(model,target):
        return float(np.linalg.norm(model-target)/np.linalg.norm(target))

    def train(inputs,targets):
        def objective(weights):
            return sum(loss(matrix@weights,desired)**2 for matrix,desired in zip(inputs,targets,strict=True))
        result=minimize(objective,identity,method="SLSQP",bounds=[(0.,1.)]*len(basis),
                        constraints={"type":"eq","fun":lambda weights:float(weights.sum()-1)},
                        options={"ftol":1e-13,"maxiter":500})
        if not result.success or result.x.min()<-1e-8 or abs(result.x.sum()-1)>1e-8:
            raise ValueError(f"Kernel fit failed: {result.message}")
        return result.x

    narrow=np.exp(-.5*((ix-.16)**2+(iy+.27)**2)/.8**2)
    raw=design(narrow)
    optimum=np.asarray([.54,.29,.12,.05])
    recovered=train([raw],[raw@optimum])
    np.testing.assert_allclose(recovered,optimum,atol=5e-5,rtol=0)
    np.testing.assert_allclose(train([raw],[raw@identity]),identity,atol=5e-5,rtol=0)

    arrays={}
    pins={}
    for source in SOURCES:
        name=f"immagini-{source}.npz"
        path=directory/name
        pins[name]=sha256(path.read_bytes()).hexdigest()
        with np.load(path,allow_pickle=False) as doc:
            arrays[source]={key:prep(doc[key],doc[key+"_valid"]) for key in doc.files if not key.endswith("_valid")}

    rows=[]
    for band in ("f658n","f660n"):
        for alignment in ("gaia","centered"):
            model=[design(arrays[source][f"{band}_{alignment}_02"]) for source in SOURCES]
            target=[arrays[source][f"{band}_{alignment}_01"][target_core] for source in SOURCES]
            for i,heldout in enumerate(SOURCES):
                others=[j for j in range(len(SOURCES)) if j!=i]
                fit=train([model[j] for j in others],[target[j] for j in others])
                base=loss(model[i]@identity,target[i])
                trained=loss(model[i]@fit,target[i])
                rows.append(dict(filter=band,alignment=alignment,heldOutSourceId=heldout,
                                 splitTrainingSourceIds=[SOURCES[j] for j in others],
                                 kernelWeightByRing=fit.tolist(),kernelRmsArcsec=float(.05*np.sqrt(np.dot(fit,ring_radii))),
                                 identityRelativeResidual=base,heldOutRelativeResidual=trained,
                                 improvedAtLeastFivePercent=trained<=.95*base))
    result=dict(schema="BKL046_N11B_ACS_PSF_KERNEL_HELDOUT_V1",arrayPins=pins,trainingSourcesPerFold=2,
                supportRadiiSquaredPixels=ring_radii.tolist(),syntheticIdentityAndKnownKernelRecovered=True,
                allHeldOutImproved=all(row["improvedAtLeastFivePercent"] for row in rows),
                rows=rows,empiricalPsfQualified=False,scienceFluxQualified=False,nativeExecutions=0)
    with (directory/"riscontro.json").open("x",encoding="utf-8",newline="\n") as out:
        json.dump(result,out,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    main()