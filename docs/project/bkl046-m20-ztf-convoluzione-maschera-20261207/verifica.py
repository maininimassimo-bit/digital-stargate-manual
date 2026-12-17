"""Use ZTF kernel mass and synthetic mode error to control masked convolution."""
from hashlib import sha256
import json
from pathlib import Path
import sys


DRIVER="BKL046-M20-ZTF-VPHAS-PSF-Commune-20261207/confronta.py"
PIN="b271676c5c05e7efd5f3c36df1ce40c12a767a8cc7fb471025dae9cda10fdddc"
MIN_MASS=.95
MAX_MODE_ERROR=.05
WAVELENGTHS=(6.,16.)
DIRECTIONS=((1.,0.),(0.,1.),(2**-.5,2**-.5))


def make_sampler(original,diagnostics):
    def sample(np,image,quality,x,y,inside,scale,native_sigma,threshold=None):
        if threshold is not None:
            return original(np,image,quality,x,y,inside,scale,native_sigma,threshold)
        sigma2=(5./2.3548200450309493/scale)**2-native_sigma**2
        if sigma2<=0:
            raise ValueError("TARGET_SIGMA")
        sigma=np.sqrt(sigma2)
        radius=int(np.ceil(4*sigma))
        offsets=np.arange(-radius,radius+1)
        kernel=np.exp(-0.5*(offsets/sigma)**2)
        kernel/=kernel.sum()

        def apply(a):
            first=np.apply_along_axis(np.convolve,1,a,kernel,"same")
            return np.apply_along_axis(np.convolve,0,first,kernel,"same")

        output=np.full(x.shape,np.nan)
        inside=inside&(x>=radius)&(y>=radius)&(x<image.shape[1]-radius)&(y<image.shape[0]-radius)
        chosen=np.flatnonzero(inside)
        if not len(chosen):
            raise ValueError("NO_ZTF_PROJECTED_CENTERS")
        u,v=x.flat[chosen],y.flat[chosen]
        left,top=int(u.min()-radius),int(v.min()-radius)
        data=np.asarray(image[top:int(v.max()+radius+1),left:int(u.max()+radius+1)],dtype=float)
        dq=quality[top:top+data.shape[0],left:left+data.shape[1]]
        valid=(dq==0)&np.isfinite(data)
        u,v=u-left,v-top
        occupied=valid[v,u]
        mass=apply(valid.astype(float))[v,u]
        candidate=occupied&(mass>=MIN_MASS)
        mode_error=np.zeros(len(u))
        mode_summary={}
        col=np.arange(data.shape[1])
        row=np.arange(data.shape[0])
        for wavelength in WAVELENGTHS:
            for a,b in DIRECTIONS:
                wa,wb=np.array([a,b])*(2*np.pi*scale/wavelength)
                phase=np.exp(1j*wb*row)[:,None]*np.exp(1j*wa*col)[None,:]
                ideal=phase[v,u]*(kernel@np.cos(wa*offsets))*(kernel@np.cos(wb*offsets))
                measured=apply(valid*phase)[v,u]
                normalized=np.divide(measured,mass,out=np.zeros_like(measured),where=mass>0)
                setback=np.abs(normalized-ideal)
                mode_error=np.maximum(mode_error,setback)
                mode_summary[f"{wavelength:g}arcsec/{a:.3f},{b:.3f}"]=(
                    np.percentile(setback[candidate],[50,90,99]).tolist() if candidate.any() else None)
        accepted=candidate&(mode_error<=MAX_MODE_ERROR)
        signal=apply(np.where(valid,data,0.))[v,u]
        output.flat[chosen[accepted]]=signal[accepted]/mass[accepted]
        diagnostics.append(dict(projected=int(len(chosen)),centerValid=int(occupied.sum()),
            countsByMass={str(t):int((occupied&(mass>=t)).sum()) for t in (.90,.95,.99)},
            acceptedAfterSyntheticGate=int(accepted.sum()),
            failedSyntheticGate=int((candidate&~accepted).sum()),syntheticAbsErrorPercentiles=mode_summary))
        return output
    return sample


def main(root,work,assets):
    raw=(root/DRIVER).read_bytes()
    if sha256(raw).hexdigest()!=PIN:
        raise ValueError("SOURCE_DRIVER_HASH")
    source=raw.decode("utf-8-sig")
    scope=dict(__name__="m20_masked",__file__=str(root/DRIVER))
    exec(compile(source,str(root/DRIVER),"exec"),scope)
    diagnostics=[]
    scope["sample"]=make_sampler(scope["sample"],diagnostics)
    report=scope["main"](root,work,assets)
    days=[label.split("/")[1] for label in report["measuredWidthsAndPixelScales"] if label.startswith("ZTF/")]
    if len(days)!=4 or len(diagnostics)!=len(days):
        raise ValueError("ZTF_CASE_ROSTER")
    report.update(schema="BKL046_M20_MASKED_ZTF_CONVOLUTION_SYNTHETIC_GUARD_V1",
                  driverSha256=PIN,ztfCoverageByVisit=dict(zip(days,diagnostics,strict=True)),
                  minKernelMass=MIN_MASS,maxSyntheticModeErrorFraction=MAX_MODE_ERROR,
                  syntheticWavelengthsArcsec=WAVELENGTHS,syntheticDirections=DIRECTIONS)
    return report


if __name__=="__main__":
    report=main(Path(sys.argv[1]),Path(sys.argv[2]),Path(sys.argv[3]))
    with Path(sys.argv[4]).open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")
