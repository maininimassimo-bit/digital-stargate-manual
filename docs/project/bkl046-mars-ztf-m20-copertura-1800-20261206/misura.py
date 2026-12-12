"""Check M20 on an enlarged footprint while keeping the pixel/control domain bound."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
import warnings

from astropy.io.fits import getheader
from astropy.wcs import FITSFixedWarning, WCS
import numpy as np

PINS = {
    "piano.json":"9422952a2c0294e89d41ab314014a5947218a6d06ffd029686d58a63e859e4e6",
    "acquisizioni-v2.json":"0c0a8fab0a56832bf4b4c2038607cf7d46686811216e9165c946957af2999a41",
    "misura-coppie.py":"75e79687302283d579180bdedb930390640b411573480cb69c71461cea9bc78d",
    "previousResults":"9a8328322bfe1db17a3a8766b88b96d2b2d4a0d9d7371a09b0180bc3f5df6486",
    "previousAcquisition":"89d7b856c9d2c24017503382e4aa2102ae81da54da2e4b3d4f5131100e70254a",
}


def pinned(path,digest):
    assert sha256(path.read_bytes()).hexdigest() == digest, path
    return path


def overlap(small,wide):
    height,width=small[0].shape
    grid=np.array([[0,0],[width-1,0],[0,height-1],[width-1,height-1],[width//2,height//2]])
    theta=small[2].all_pix2world(grid,0)
    target=wide[2].all_world2pix(theta,0)
    offset=np.rint(target[0]).astype(int)
    wcs_error=float(np.max(np.abs(target-grid-offset)))
    assert wcs_error < 1e-3
    x0,y0=offset
    assert min(x0,y0)>=0 and x0+width<=wide[0].shape[1] and y0+height<=wide[0].shape[0]
    inside=np.s_[y0:y0+height,x0:x0+width]
    assert np.array_equal(small[0],wide[0][inside],equal_nan=True)
    assert np.array_equal(small[1],wide[1][inside])
    return {"offsetPixelsXY":offset.tolist(),"smallShapeYX":[height,width],
            "matchedScienceAndMaskPixels":height*width,"wcsMaxErrorPixels":wcs_error}


def run(root, folder, output):
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    prior=root/"BKL046-MARS-ZTF-notti-indipendenti-20261206"
    engine=runpy.run_path(str(pinned(prior/"misura-coppie.py",PINS["misura-coppie.py"])))
    prior_data=json.loads(pinned(prior/"riscontro.json",PINS["previousResults"]).read_bytes())
    prior_receipt=json.loads(pinned(prior/"acquisizione-v3.json",PINS["previousAcquisition"]).read_bytes())
    old_files={(r["referenceId"],r["role"]):r for r in prior_receipt["inputs"] if r["field"]=="M20"}
    plan=json.loads(pinned(folder/"piano.json",PINS["piano.json"]).read_bytes())
    receipt=json.loads(pinned(folder/"acquisizioni-v2.json",PINS["acquisizioni-v2.json"]).read_bytes())
    assert len(receipt["completeExposures"])==4 and receipt["planSha256"]==PINS["piano.json"]
    files={(r["referenceId"],r["role"]):r for r in receipt["inputs"]}
    assert len(files)==8
    root_replay=root/"BKL046-MARS-ZTF-epoche-riproduzione-pubblica-20261206"
    oldref=root_replay/"scaricati-irsa"/"BKL046-MARS-ZTF-coppia-continua-v1-input"
    expected=engine["PINS"]
    seeing=runpy.run_path(str(pinned(root/"BKL046-MARS-ZTF-seeing-appaiato-20261206"/"confronta-seeing.py",
                                   expected["confronta-seeing.py"])))
    moment=runpy.run_path(str(pinned(root/"BKL046-MARS-ZTF-momenti-stellari-20261206"/"misura-momenti.py",
                                   expected["misura-momenti.py"])))
    shape=runpy.run_path(str(pinned(root/"BKL046-MARS-ZTF-kernel-empirico-20261206"/"collauda-flusso.py",
                                  expected["collauda-flusso.py"])))
    sources=seeing["SOURCES"]
    core=runpy.run_path(str(pinned(root/"BKL046-MARS-ZTF-epoche-controllo-20261206"/"misura-ripetibilita.py",
                                 sources["misura-ripetibilita.py"])))
    aperture=runpy.run_path(str(pinned(root_replay/"aperture.py",sources["aperture.py"])))
    roster=json.loads(pinned(root_replay/"stelle.json",sources["stelle.json"]).read_bytes())
    references=json.loads(pinned(root_replay/"riferimenti.json",sources["riferimenti.json"]).read_bytes())
    geom=WCS(getheader(pinned(oldref/"M20-sci.fits",references["fields"]["M20"]["science"]["sha256"]))).celestial
    before,=[r["pairs"] for r in prior_data["fields"] if r["field"]=="M20"]
    field,=plan["fields"]

    def load(fits_folder,lookup,id_):
        paths=[pinned(fits_folder/r["path"],r["sha256"]) for r in (lookup[id_,role] for role in ("science","mask"))]
        return seeing["read_epoch"](*paths,core)

    report=[]
    for pair,baseline in zip(field["pairs"],before,strict=True):
        ids=[row["filefracday"] for row in pair]
        assert baseline["referenceIds"] == ids
        observations=[]
        evidence=[]
        for id_ in ids:
            narrow=load(prior/"ritagli",old_files,id_)
            wide=load(folder/"ritagli",files,id_)
            evidence.append(overlap(narrow,wide))
            observations.append(wide)
            del narrow
        result=engine["measure_pair"](ids,*observations,roster["fields"]["M20"],geom,core,aperture,moment,shape)
        report.append({"referenceIds":ids,"smallFootprintPairedStars":baseline["pairedStars"],
                       "smallFootprintState":baseline["state"],"pixelOverlap":evidence,"wideFootprint":result})
        del observations
    with output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump({"schema":"BKL046_M20_FOOTPRINT_SENSITIVITY_EVIDENCE_V1","pins":PINS,
                   "oldExposurePixelsReusedAsCrossCheckOnly": True,"independentNewExposures":False,
                   "nativePixInsightExecution":False,"pairs":report},f,separators=(",",":"),allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    run(*map(Path,sys.argv[1:]))
