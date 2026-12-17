"""Held-quadrant tests of equal-variance Gaussian wing mixtures on four M20 visits."""

from hashlib import sha256
import json
from pathlib import Path
import sys


SOURCE = "BKL046-ZTF-M20-PS1-PSF-Pixel-20261207/misura.py"
PIN = "c9229015ec8e124e7ff21325092977c6cf1af5f794e42da98d7a703dfb830450"


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def trial(np, stars, stamps, xy, groups, nights):
    FWHM = 2.3548200450309493
    def convolve_axis(array, kernel, axis):
        return np.apply_along_axis(np.convolve,axis,array,kernel,"same")

    modes = [(1., 1., 0.)]
    for core in (0.65, 0.8):
        for wing in (1.4, 1.8):
            weight = (1-core**2)/(wing**2-core**2)
            assert abs((1-weight)*core**2+weight*wing**2-1)<1e-14
            modes.append((core,wing,weight))

    def bilinear(data, x, y):
        xi, yi = np.floor(x).astype(int), np.floor(y).astype(int)
        if ((xi<0)|(yi<0)|(xi+1>=data.shape[1])|(yi+1>=data.shape[0])).any():
            raise ValueError("WCS sample outside stamp")
        a,b = x-xi,y-yi
        return ((1-a)*(1-b)*data[yi,xi]+a*(1-b)*data[yi,xi+1]
                +(1-a)*b*data[yi+1,xi]+a*b*data[yi+1,xi+1])

    sub = (np.arange(5)+0.5)/5-0.5
    ox,oy = [v.ravel() for v in np.meshgrid(sub,sub)]

    def prediction(source, target, delta, projected):
        data,mask,scale,pswcs,psx,psy,px0,py0,_ = source
        _,valid,_,zwcs,_,_,x0,y0,weights = target
        yy,xx=np.nonzero(valid & (weights[-1]>0))
        aperture=np.array([weight[yy,xx] for weight in weights])
        center_x,center_y=pswcs.world_to_pixel(zwcs.pixel_to_world(*projected))
        wx,wy=pswcs.world_to_pixel(zwcs.pixel_to_world(xx[:,None]+x0+ox,yy[:,None]+y0+oy))
        wx,wy=wx+psx-center_x-px0,wy+psy-center_y-py0
        packed=np.stack((np.where(mask,data,0),mask.astype(float)))
        sigma=np.sqrt(delta)/scale
        convolutions={}
        for factor in sorted({factor for core,wing,_ in modes for factor in (core,wing)}):
            width=sigma*factor
            radius=int(np.ceil(4*width))
            grid=np.arange(-radius,radius+1)
            kernel=np.exp(-0.5*(grid/width)**2)
            kernel/=kernel.sum()
            need(len(kernel)<=min(packed.shape[1:]),"KERNEL_EXCEEDS_STAMP")
            result=convolve_axis(convolve_axis(packed,kernel,1),kernel,2)
            convolutions[factor]=np.array([bilinear(item,wx,wy) for item in result])
        output=np.full((len(modes),3),np.nan)
        for j,(core,wing,weight) in enumerate(modes):
            intensity,coverage=(1-weight)*convolutions[core]+weight*convolutions[wing]
            if np.min(coverage)<0.99:
                continue
            flux=aperture @ np.mean(intensity/coverage,axis=1)
            if flux[-1]>0 and np.isfinite(flux).all():
                output[j]=flux[:-1]/flux[-1]
        return output

    pswidth=np.array([row["ps1"]["momentGaussianEquivalentFwhmArcsec"] for row in stars])
    results={}
    for night in nights:
        obs=np.array([row["night"][night]["enclosedFractionArcsec"] for row in stars])
        zwidth=np.array([row["night"][night]["momentGaussianEquivalentFwhmArcsec"] for row in stars])
        deltas=(zwidth**2-pswidth**2)/FWHM**2
        targets=[stamps[row["id"],night] for row in stars]
        sources=[stamps[row["id"],"PS1"] for row in stars]
        observed=np.array([[target[4],target[5]] for target in targets])
        ideal=np.array([target[3].world_to_pixel(source[3].pixel_to_world(source[4],source[5]))
                        for source,target in zip(sources,targets,strict=True)])
        difference=observed-ideal
        errors=np.full((len(stars),len(modes),3),np.nan)
        selected=np.full((len(stars),3),np.nan)
        folds=[]
        for g in range(4):
            training=groups!=g
            delta=np.median(deltas[training])
            need(delta>0,"TRAINING_KERNEL")
            projected=ideal+np.median(difference[training],axis=0)
            predictions=np.array([prediction(source,target,delta,point)
                                  for source,target,point in zip(sources,targets,projected,strict=True)])
            residuals=predictions-obs[:,None,:]
            common=np.isfinite(residuals).all(axis=(1,2))
            train=training & common
            test=(~training) & common
            need(train.sum()>=30 and test.sum()>=4,"FIXED_COMMON_SUPPORT")
            # Mean over the two predefined aperture losses, with no tuning on held data.
            loss=np.mean(np.abs(residuals[train,:,1:]),axis=(0,2))
            best=int(np.argmin(loss))
            errors[test]=residuals[test]
            selected[test]=residuals[test,best]
            folds.append(dict(quadrant=g,training=int(train.sum()),held=int(test.sum()),
                              selectedModel=best,trainingMeanAbsAt2and3=loss.tolist()))
        paired=np.isfinite(selected).all(axis=1)
        need(paired.sum()>=24,"JOINT_HELD_SUPPORT")
        baseline_errors=errors[paired,0]
        selected_errors=selected[paired]
        def metrics(residual):
            return dict(medianAbs=np.median(np.abs(residual),axis=0).tolist(),
                        p90Abs=np.percentile(np.abs(residual),90,axis=0).tolist(),
                        meanAbs=np.mean(np.abs(residual),axis=0).tolist())
        results[night]=dict(paired=int(paired.sum()), folds=folds, selected=metrics(selected_errors),
            models=[metrics(errors[paired,i]) for i in range(len(modes))],
            improvedFraction=np.mean(np.abs(selected_errors)<np.abs(baseline_errors),axis=0).tolist())
    return dict(models=[dict(core=core,wing=wing,wingWeight=weight) for core,wing,weight in modes],visits=results)


def main(root,work):
    raw=(root/SOURCE).read_bytes()
    if sha256(raw).hexdigest()!=PIN:
        raise ValueError("Unexpected pixel transfer driver")
    source=raw.decode("utf-8-sig")
    start=source.index("def trial(")
    end=source.index("def main(",start)
    scope=dict(__name__="m20_profile_wings",trial=trial)
    exec(compile(source[:start]+source[end:],str(root/SOURCE),"exec"),scope)
    report=scope["main"](root,work)
    return {**report,"schema":"BKL046_M20_HELD_STELLAR_PSF_WINGS_V1",
            "sourcePixelTransferSha256":PIN,"subsamplesPerAxis":[5],
            "comparison":"sample-matched single Gaussian and training-selected equal-continuous-variance mixture",
            "sourceCentroidsMeasuredInEachSurvey":None,"targetOffsetsFitExcludingEachHeldQuadrant":True}


if __name__=="__main__":
    report=main(Path(sys.argv[1]),Path(sys.argv[2]))
    with Path(sys.argv[3]).open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")