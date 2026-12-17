"""Replay the comparison against the same ESO cube and exercise independent failures."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
import tempfile

ROOT=Path(__file__).parent.parent
FULL_SHA="c8c26b9698ad05b9aa9cf030da85e43c91c877dea4d75bf692b071263d3686a1"
WINDOW_SHA="cd2106b1eb54af94d1ade1faa26dc108a11a65bc4beb60aebd4d1bfbd25a7735"


def main(runtime,dst):
    sys.path.insert(0,str(runtime))
    import numpy as np
    from astropy.io import fits
    reader=Path(__file__).with_name("verifica.py")
    m=runpy.run_path(str(reader))
    full=ROOT/"BKL046-30Dor-MUSE-cubo-ESO-20261203/ADP.2016-07-14T14-17-17.826.fits"
    window=ROOT/"BKL046-30Dor-A826-finestra-combinazione-20261205/griglia-eso-verificata/eso-reference-window.fits"
    m["pin"](full,FULL_SHA)
    m["pin"](window,WINDOW_SHA)
    selfcheck=m["compare"](full,window,fits,np)
    assert selfcheck["dataStatAndSupportExactlyEqual"] and selfcheck["positiveFiniteSupportDifferences"]==0
    assert all(r["maxAbsoluteDifference"]==0 for r in selfcheck["controlContrastMeasures"].values())
    with tempfile.TemporaryDirectory(prefix="A826-window-fixture-",dir=dst.parent) as temp:
        t=Path(temp)

        def artifact(name, transform):
            where=t/name
            with fits.open(window,memmap=False) as b:
                transform(b)
                b.writeto(where)
            return where

        y,x = 288,224
        def changes(b):
            b["DATA"].data[5,y,x]+=7
            b["STAT"].data[5,y,x]+=np.float32(0.5*b["STAT"].data[5,y,x])
            b["STAT"].data[4,y-1,x]=np.nan
        mutated=artifact("numeric.fits",changes)
        after=m["compare"](full,mutated,fits,np)
        assert not after["dataStatAndSupportExactlyEqual"]
        assert after["individualPlaneMeasures"]["DATA"][2]["maxAbsoluteDifference"]==7
        assert after["individualPlaneMeasures"]["STAT"][2]["differingFiniteValues"]==1
        assert after["positiveFiniteSupportDifferences"]==1

        failures={}
        def reject(message,operation):
            try:
                operation()
            except ValueError as exc:
                assert message in str(exc),str(exc)
                failures[message]=True
            else:
                raise AssertionError(message)

        spatial=artifact("spatial.fits",lambda b:[b[h].header.set("CRPIX1",b[h].header["CRPIX1"]+.25)
                                                  for h in ("DATA","STAT")])
        spectral=artifact("spectral.fits",lambda b:[b[h].header.set("CRVAL3",b[h].header["CRVAL3"]+.05)
                                                    for h in ("DATA","STAT")])
        units=artifact("unit.fits",lambda b:b["STAT"].header.set("BUNIT","ADU2"))
        reject("Spatial WCS differs",lambda:m["compare"](full,spatial,fits,np))
        reject("Window spectral centers have no direct full match",lambda:m["compare"](full,spectral,fits,np))
        reject("STAT units differ",lambda:m["compare"](full,units,fits,np))
        reject("fingerprint differs",lambda:m["pin"](mutated,WINDOW_SHA))
    report={"schema":"BKL046_A826_FULL_VS_WINDOW_COMPARATOR_CONTROL_V1",
            "verifierSha256":sha256(reader.read_bytes()).hexdigest(),"fullSha256":FULL_SHA,
            "windowSha256":WINDOW_SHA,"historicalFullVsItsOwnSlice":selfcheck,"numericPerturbation":after,
            "rejections":failures,"regeneratedCubeUsed":False,"scientificClosure":False}
    with dst.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))