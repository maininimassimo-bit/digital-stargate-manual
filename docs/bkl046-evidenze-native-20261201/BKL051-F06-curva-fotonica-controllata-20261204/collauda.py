from contextlib import contextmanager
import json
from pathlib import Path
import runpy
import sys


sys.path.insert(0,"O:/BKL046-ACS-WFC-runtime-7.2.0")
import numpy as np


M = runpy.run_path(str(Path(__file__).with_name("curva.py")))
MEASURE = M["measure_session"]
COMPARE = M["compare_sessions"]
DURATIONS = (1,2,3,4,5,6)
FIT = (0,1,2,3,4,5)
RAILS = (0,65535)


@contextmanager
def rejected(reason):
    try:
        yield
    except ValueError as exc:
        assert str(exc) == reason, str(exc)
    else:
        raise AssertionError(reason)


def generate(seed, gain, rate, *, curvature=0):
    """Sample Poisson shot noise and a normal additive sensor noise floor."""
    rng = np.random.default_rng(seed)
    shape = (1024,1024)
    baseline = 2000.0
    read_noise_e = 6.0

    def frame(seconds, light_e):
        photon = rng.poisson(light_e, size=shape) if light_e else 0
        dark = rng.poisson(1.7*seconds, size=shape)
        noise = rng.normal(0,read_noise_e,size=shape)
        return np.rint(baseline+gain*(photon+dark+noise)).astype(np.uint16)

    return [dict(seconds=t, flat=[(frame(t,rate*t+curvature*t*t),frame(t,rate*t+curvature*t*t))],
                 dark=[(frame(t,0),frame(t,0))]) for t in DURATIONS]


def main():
    report=Path(sys.argv[1])
    rate=1750
    gain=1.6
    first=MEASURE(generate(94572,gain,rate), fit_indices=FIT,np=np,rails=RAILS)
    second=MEASURE(generate(91054,gain,rate), fit_indices=FIT,np=np,rails=RAILS)
    comparison=COMPARE(first,second)
    nonlinear=MEASURE(generate(13844,gain,rate,curvature=128),fit_indices=FIT,np=np,rails=RAILS)
    for result in (first,second):
        assert abs(result["gainADUPerElectron"]-gain)<.025
        assert abs(result["signalVsTime"]["slope"]-rate*gain)<2
        assert result["maxFitLinearityResidualPercentOfSpan"]<.05
        assert abs(result["extrapolatedZeroExposureNoiseIncludingQuantizationElectrons"]-6)<.2
        assert all(not row["flat"]["upperFraction"] and not row["dark"]["lowerFraction"] for row in result["rows"])
    assert comparison["gainDifferenceSymmetricPercent"]<2.0
    assert nonlinear["maxFitLinearityResidualPercentOfSpan"]>1.0
    assert abs(nonlinear["gainADUPerElectron"]-gain)<.03
    assert M["paired"](np.array([[0,65535]],dtype=np.uint16),
                       np.array([[0,65535]],dtype=np.uint16),np,RAILS)["upperCount"]==2
    with rejected("F06_FIT_RANGE"):
        MEASURE([],fit_indices=(0,1),np=np,rails=RAILS)
    with rejected("F06_DURATION_ORDER"):
        levels=generate(513,gain,rate)
        levels[2]["seconds"]=2
        MEASURE(levels,fit_indices=FIT,np=np,rails=RAILS)
    with rejected("F06_SESSION_SCHEDULE"):
        COMPARE(first,dict(second,fitIndices=[0,1,2]))
    evidence = dict(schema="BKL051_F06_PHOTON_TRANSFER_NUMERIC_REHEARSAL_V1", inputs="simulated raw arrays",
                    truth=dict(gainADUPerElectron=gain, readNoiseElectrons=6, rateElectronsPerSecond=rate),
                    sessions=[first,second], comparison=comparison, nonlinear=nonlinear,
                    clippingCountsChecked=True, invalidCasesRejected=3, nativePixInsightExecuted=False,
                    physicalCameraQualified=False)
    with report.open("x",encoding="utf-8") as file:
        json.dump(evidence,file,sort_keys=True,indent=2,allow_nan=False)
        file.write("\n")
    print(first["gainADUPerElectron"],second["gainADUPerElectron"],
          nonlinear["maxFitLinearityResidualPercentOfSpan"])


if __name__=="__main__":
    main()
