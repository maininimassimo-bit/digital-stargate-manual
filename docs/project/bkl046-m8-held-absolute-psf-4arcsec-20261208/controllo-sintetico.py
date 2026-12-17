"""Verify aperture-response sensitivity on integrated Gaussian witnesses."""
import json
from hashlib import sha256
from math import erf,sqrt
from pathlib import Path
import runpy
import sys


def main(output):
    source=Path(__file__).with_name("verifica.py")
    lib=runpy.run_path(str(source))
    np=lib["np"]
    rows=[]
    for scale,native in ((.21,.45),(1.01,1.15)):
        for phase in ((.0,.0),(.15,.43),(.49,.49)):
            center=(180+phase[0],180+phase[1])
            grid=np.arange(361)
            def integrate(at,sigma):
                f=scale/(sqrt(2)*sigma)
                return .5*np.array([erf((p-at+.5)*f)-erf((p-at-.5)*f) for p in grid])
            for mode in ("matching","incorrect_kernel"):
                actual_sigma=native if mode=="matching" else 1.45
                claimed_sigma=native if mode=="matching" else .4
                image=100+1e6*integrate(center[1],actual_sigma)[:,None]*integrate(center[0],actual_sigma)[None,:]
                output_profile,reason=lib["profile"](image,lambda cut:np.ones_like(image[cut],dtype=bool),
                                                      center,scale,claimed_sigma)
                if reason is not None:
                    raise RuntimeError(reason)
                actual,ideal=output_profile
                maximum=float(np.max(np.abs(actual-ideal)))
                if not (maximum<.03 if mode=="matching" else maximum>.03):
                    raise RuntimeError("The diagnostic failed its response control")
                rows.append(dict(scaleArcsec=scale,subpixelPhase=phase,case=mode,
                                 actualNativeSigmaArcsec=actual_sigma,claimedNativeSigmaArcsec=claimed_sigma,
                                 maxAbsoluteFractionError=maximum))
    with output.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(dict(schema="BKL046_M8_4ARCSEC_SYNTHETIC_CONTROL_V1",
                       sourceSha256=sha256(source.read_bytes()).hexdigest(),cases=rows),
                  out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    main(Path(sys.argv[1]))
