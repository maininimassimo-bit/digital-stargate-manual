"""Exploratory symmetric blur control for fitted subpixel spectral shifts."""
from hashlib import sha256
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).parent))
from misura import PIN, continuum_subtracted, read, score


def main(runtime, spectra_path, fits_path, output):
    sys.path.insert(0,str(runtime))
    import numpy as np
    policy=read(Path(__file__).with_name("protocollo.json"),PIN)
    fits=read(fits_path,"fafb29f89063c50e1df3eca56b195906e556f94095fe0e7a4e237b8e6b9b76c3")
    spectra=read(spectra_path,fits["pairedSpectraSha256"])
    assert spectra["protocolSha256"]==fits["protocolSha256"]==PIN
    wave=np.array(spectra["wave"])
    step=wave[1]-wave[0]
    assert np.all(np.diff(wave)==step)
    line_mask=np.logical_or.reduce([abs(wave-ui)<=policy["lineHalfWidthAngstrom"]
                                    for ui in policy["wavelengthsAirAngstrom"]])
    assert not (line_mask[0] or line_mask[-1])
    rows=[]
    for pair,fitted in zip(spectra["pairs"],fits["pairs"],strict=True):
        assert (pair["left"],pair["right"])==(fitted["left"],fitted["right"])
        for grid,result in zip(pair["grids"],fitted["grids"],strict=True):
            assert grid["phaseArcsec"]==result["phaseArcsec"]
            loc={tuple(block["cell"]):i for i,block in enumerate(grid["rows"])}
            left,right=[continuum_subtracted(np,np.array([row[key] for row in grid["rows"]]),wave,
                        policy["continuumWindowsAirAngstrom"]) for key in ("left","right")]
            for fold in result["folds"]:
                if fold["status"]!="EVALUATED":
                    continue
                held=[loc[tuple(cell)] for cell in fold["held"]]
                delta=fold["joint"]["shift"]["shiftAngstrom"]
                fraction=(delta/step)%1
                variance=fraction*(1-fraction)
                sample=left[held]
                candidate=sample.copy()
                candidate[:,1:-1]=(1-variance)*sample[:,1:-1]+(variance/2)*(sample[:,:-2]+sample[:,2:])
                blur_stats=score(np,candidate,right[held],sample,line_mask)
                shift_stats=fold["joint"]["shift"]["held"]["allLines"]
                rows.append(dict(left=pair["left"],right=pair["right"],phaseArcsec=grid["phaseArcsec"],
                                 axis=fold["axis"],trainingDirection=fold["trainingDirection"],
                                 fittedShiftAngstrom=delta,symmetricKernelVariancePixel2=variance,
                                 blurRmsRatio=blur_stats["rmsRatioToIdentity"],
                                 shiftRmsRatio=shift_stats["rmsRatioToIdentity"]))
    assert len(rows)==8
    report=dict(schema="BKL046_M8_MUSE_SPECTRAL_SHIFT_BLUR_CONTROL_V1",rows=rows,
                exploratory=True, blurFittedToHeldData=False, protocolSha256=PIN,
                pairedSpectraSha256=fits["pairedSpectraSha256"], spectrumStepAngstrom=step,
                effectiveLineSpreadFunctionMeasured=False, scientificClosures=0,nativeExecutions=0)
    with output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(report,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    main(*(Path(x) for x in sys.argv[1:]))