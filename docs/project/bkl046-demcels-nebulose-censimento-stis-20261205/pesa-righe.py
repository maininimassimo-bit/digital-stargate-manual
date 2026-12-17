"""Project a relative STIS H-alpha + [N II] response into the DECam band."""
from hashlib import sha256
import io
import json
from pathlib import Path
import runpy
import sys

from astropy.io import fits
import numpy as np


PINS={
    "doppietto-verificato.json":"db4c0f011f32812df0969fd25ccc5e1c710a59a2e2eda38218ee11fcdb90fdbc",
    "profili-stis.json":"192e9da2a7fdc15069ee8b684ce230c56b6f166aae9b1c09d8dabc68825651a0",
    "confronto.json":"e2ddfca672280170b96964f00bc2d5d6825e7dae28b13a5eb7f95cba08e7c70f",
    "estendi-griglia.py":"17d0dfe37ce223c632bc664786640ad27b3427c18606ab98fd431f50388daec6",
    "95118575o_pht.fits":"5822f0f32019acf0597568e267926f2d358fd125f204c22fa32278296d6a4c2b",
    "y2r1559to_apt.fits":"c4f9b04d14b80e0462a11753f17a5a88239308f6a76e910a10806141d5d3aa94",
    "n662.txt":"5e47fc9e5674e00861e941bd106fab202dd47379f81a84761248e3ef5aa77ee6",
    "orig_n662.txt":"74df5f621ef323defacfec46e2ec08c28019682e42496a80055d97244d73b92e",
}
LINES=("Halpha","NII6548","NII6584")
AIR=np.array((6562.801,6548.05,6583.45))
VACUUM=np.array((6564.614,6549.86,6585.27))


def pin(path):
    raw=path.read_bytes()
    assert sha256(raw).hexdigest()==PINS[path.name],path
    return raw


def response(root, filters):
    with fits.open(io.BytesIO(pin(root/"95118575o_pht.fits"))) as f:
        row,=[r for r in f["PHT"].data if r["OPT_ELEM"]=="G750M" and r["CENWAVE"]==6581 and r["SPORDER"]==1]
        w,qe=(row[k][:row["NELEM"]].astype(float) for k in ("WAVELENGTH","THROUGHPUT"))
    with fits.open(io.BytesIO(pin(root/"y2r1559to_apt.fits"))) as f:
        row,=[r for r in f["APT"].data if r["APERTURE"]=="50CCD"]
        aw,apt=(row[k][:row["NELEM"]].astype(float) for k in ("WAVELENGTH","THROUGHPUT"))
    filtered=np.loadtxt(io.BytesIO(pin(filters/"n662.txt")),skiprows=2)
    original=np.loadtxt(io.BytesIO(pin(filters/"orig_n662.txt")))
    xs={key:[] for key in ("air","vacuum")}
    for velocity in (150,250,400):
        hst_wave=VACUUM*(1+velocity/299792.458)
        hst_response=np.interp(hst_wave,w,qe)*np.interp(hst_wave,aw,apt)
        for key,source in (("air",AIR),("vacuum",VACUUM)):
            decam_wave=source*(1+velocity/299792.458)
            band=np.interp(decam_wave,filtered[:,0],filtered[:,1])
            assert np.allclose(band,np.interp(decam_wave,original[:,0]*10,original[:,1]),rtol=0,atol=1e-10)
            weights=band/hst_response
            xs[key].append(dict(velocityKmS=velocity,weights=(weights/weights[0]).tolist()))
    return xs


def profile_bank(engine, basis, rows, counts, x, widths, shifts):
    nominal=round(basis["directXY"][1])
    search=np.abs(rows-nominal)<=12
    peak=int(rows[np.argmax(np.where(search,counts,-np.inf))])
    model=dict(arcsecPerRow=basis["profiles"][0]["arcsecPerRow"],
               windows=[dict(rows=rows.tolist(),shape=dict(peakRow=peak),
                             countsPerSecondPerRow=counts.tolist())])
    return engine["scan_model"](model,x,widths,shifts)


def main(root,output):
    here=Path(__file__).parent
    response_rows=response(here,root/"BKL046-30Dor-passabande-N662-F656N-20261203")
    profiles={v["target"]:v for v in json.loads(pin(here/"profili-stis.json"))["targets"]}
    departures=json.loads(pin(here/"doppietto-verificato.json"))
    old=json.loads(pin(here/"confronto.json"))
    helper=here/"estendi-griglia.py"
    pin(helper)
    engine=runpy.run_path(str(helper))
    widths=np.arange(19,302,2)
    shifts=np.arange(-240,241,2)
    output_rows=[]
    for group in departures["rows"]:
        target=group["target"]
        if target=="LMC-SMP-18":
            continue
        tests=[row for row in old["rows"] if row["target"]==target and row["tile"]!="LMC_c38_T04"]
        x=np.array(tests[0]["positionArcsec"])
        for exp in group["spectra"]:
            y=np.array(exp["detectorRows"])
            trial,=[v for v in exp["trials"] if v["halfWindowAngstrom"]==5.5 and v["shortExcursionMaskUsed"]]
            lines=np.array([trial["lines"][line]["profileCountsPerSecond"] for line in LINES])
            for scenario, weights in (
                ("HalphaOnly", np.array((1.,0.,0.))),
                ("detectorCountMixture",np.ones(3)),
                *((f"filter_{key}",np.array(next(r["weights"] for r in entries if r["velocityKmS"]==250)))
                  for key,entries in response_rows.items())):
                spectrum=weights@lines
                bank=profile_bank(engine,profiles[target],y,spectrum,x,widths,shifts)
                for case in tests:
                    assert np.array_equal(x,case["positionArcsec"])
                    fit=engine["fit"](x,np.array(case["deMcelsProfile"]),bank,widths,shifts,1.4)
                    assert (fit["status"]=="FIT" and not fit["widthAtSearchBoundary"]
                            and not fit["shiftAtSearchBoundary"] and fit["fullWingRangeSampled"])
                    output_rows.append(dict(target=target,tile=case["tile"],stis=exp["file"],scenario=scenario,
                        halfProjectionWidthArcsec=case["halfProjectionWidthArcsec"],
                        backgroundRingArcsec=case["backgroundRingArcsec"],fit=fit))
    assert len(output_rows)==96
    content=dict(schema="BKL046_N662_STIS_WEIGHTED_LINE_PROFILES_V1",pins=PINS,
                 relativeResponseByConventionAndVelocity=response_rows, lineOrder=LINES,
                 assumedVelocityUsedInFitKmS=250, twoWavelengthConventionTests=True,
                 smp18MixtureExcludedBecauseShortSpectrumDoesNotConfirm=True,
                 relativeThroughputOnly=True, decamDetectorAndAtmosphereIncluded=False,
                 timeDependentStisResponseCorrected=False, fluxCalibrated=False,
                 absolutePsfQualified=False, rows=output_rows)
    with output.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(content,f,indent=2,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
