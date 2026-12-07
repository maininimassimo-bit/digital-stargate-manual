"""Transfer PS1 stellar stamps to the four ZTF visits, with held quadrants."""
from hashlib import sha256
import json
from pathlib import Path
import sys


SOURCE="BKL046-ZTF-M20-PS1-PSF-20261207/misura.py"
PIN="3b8631cbc9c986ec55d6db4dcd4bb630a5f3c335f459ace806d43da28c7ccce6"
RADII=(1.,2.,3.,5.)
GAUSSIAN_FWHM=2.3548200450309493


def trial(np, stars, stamps, xy, design, groups, nights):
    def separable(values, kernel):
        along=lambda image: np.apply_along_axis(np.convolve,1,image,kernel,"same")
        return along(along(values).T).T

    def growth(stamp, sigma):
        data,valid,scale,weights=stamp
        radius=int(np.ceil(4*sigma))
        grid=np.arange(-radius,radius+1)
        kernel=np.exp(-0.5*(grid/sigma)**2)
        kernel/=kernel.sum()
        coverage=separable(valid.astype(float),kernel)
        smooth=separable(np.where(valid,data,0),kernel)
        near=weights[-1]>0
        if not (coverage[near]>=0.99).all():
            return None
        flux=np.array([np.sum(smooth[near]*weight[near]/coverage[near]) for weight in weights])
        if flux[-1]<=0 or not np.isfinite(flux).all():
            return None
        return flux[:-1]/flux[-1]

    def metrics(errors):
        return dict(medianAbs=np.median(np.abs(errors),axis=0).tolist(),
                    p90Abs=np.percentile(np.abs(errors),90,axis=0).tolist(),
                    medianSigned=np.median(errors,axis=0).tolist())

    assert len(stamps)>=len(stars) and len(xy)==len(stars)
    ps1_fwhm=np.array([row["ps1"]["momentGaussianEquivalentFwhmArcsec"] for row in stars])
    results={}
    for night in nights:
        obs=np.array([row["night"][night]["enclosedFractionArcsec"] for row in stars])
        raw=np.array([row["ps1"]["enclosedFractionArcsec"] for row in stars])
        ztf_fwhm=np.array([row["night"][night]["momentGaussianEquivalentFwhmArcsec"] for row in stars])
        # These truncated moment differences are predictors tested on held stars.
        variance_delta=(ztf_fwhm**2-ps1_fwhm**2)/GAUSSIAN_FWHM**2
        constant=np.full_like(raw,np.nan)
        spatial=np.full_like(raw,np.nan)
        for group in range(4):
            train=groups!=group
            assert np.linalg.matrix_rank(design[train])==3 and (~train).sum()>=8
            constant_delta=np.median(variance_delta[train])
            coef=np.linalg.lstsq(design[train],variance_delta[train],rcond=None)[0]
            for i in np.flatnonzero(~train):
                stamp=stamps[stars[i]["id"]]
                scale=stamp[2]
                for out,delta in ((constant,constant_delta),(spatial,design[i]@coef)):
                    if delta>0:
                        values=growth(stamp,np.sqrt(delta)/scale)
                        if values is not None:
                            out[i]=values
        paired=np.isfinite(constant).all(axis=1)&np.isfinite(spatial).all(axis=1)
        if paired.sum()<24:
            raise ValueError(f"COMMON_SUPPORT {night} {paired.sum()}")
        for group in range(4):
            if (paired&(groups==group)).sum()<4:
                raise ValueError(f"HELD_SUPPORT {night} {group}")
        results[night]=dict(paired=int(paired.sum()),excluded=int((~paired).sum()),
                            groups=[int((paired&(groups==g)).sum()) for g in range(4)],
                            native=metrics(raw[paired]-obs[paired]),
                            constant=metrics(constant[paired]-obs[paired]),
                            plane=metrics(spatial[paired]-obs[paired]))
    return results


def main(root,work):
    raw=(root/SOURCE).read_bytes()
    if sha256(raw).hexdigest()!=PIN:
        raise ValueError("STELLAR_DRIVER_HASH")
    source=raw.decode("utf-8-sig")
    replacements={
        "    record={}":"    record={}\n    stamps={}",
        "def shape(image,wcs,sky,valid_at):":"def shape(image,wcs,sky,valid_at,star_id=None):",
        '            return dict(\n                momentGaussianEquivalentFwhmArcsec':
            '            if star_id is not None:\n'
            '                weights=[aperture_fraction(sx,sy,r/scale) for r in (1.,2.,3.,5.)]\n'
            '                stamps[star_id]=(data,valid,scale,weights)\n'
            '            return dict(\n                momentGaussianEquivalentFwhmArcsec',
        'shape(ps_image,ps_wcs,coord,ps_valid)':'shape(ps_image,ps_wcs,coord,ps_valid,star["objID"])',
        "        ps1_width=":
            '        record["kernelTransfer"]=trial(np,by_star,stamps,xy,plane,groups,nights)\n        ps1_width=',
    }
    for old,new in replacements.items():
        if source.count(old)!=1:
            raise ValueError("STELLAR_DRIVER_INTERFACE")
        source=source.replace(old,new)
    scope=dict(__name__="m20_kernel",trial=trial)
    exec(compile(source,str(root/SOURCE),"exec"),scope)
    parent=scope["main"](root,work)
    return dict(schema="BKL046_M20_HELD_STELLAR_KERNEL_TRANSFER_V1",driverSha256=PIN,
                parentPins=parent["pins"],aperturesArcsec=RADII,
                support=dict(coverage=.99,sharedByAllMethods=True,annulusArcsec=[6.5,9]),
                results=parent["result"]["kernelTransfer"],
                explicitZtfPixelResampling=False,diffuseTransferQualified=False,
                scientificClosures=0,nativeExecutions=0)


if __name__=="__main__":
    report=main(Path(sys.argv[1]),Path(sys.argv[2]))
    with Path(sys.argv[3]).open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")
