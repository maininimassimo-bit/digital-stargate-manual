from hashlib import sha256
import json
from pathlib import Path
import sys
from xml.etree import ElementTree

sys.path.insert(0,sys.argv.pop(1))
import numpy as np
from astropy.io import fits,votable

SOURCES = {
    "r": ("IPHAS-gR.xml", "12f1d13f16b0cbbd781a129edb4d2525700f1bd073bdbd1207b34f064eaa736f",
          "https://svo2.cab.inta-csic.es/theory/fps/fps.php?ID=INT%2FIPHAS.gR"),
    "halpha": ("IPHAS-Ha.xml", "df2940cacdd5da38e416b92e35bcb4d7d18978e3745594a43ba8a34da56b3c5a",
               "https://svo2.cab.inta-csic.es/theory/fps/fps.php?ID=INT%2FIPHAS.Ha"),
    "vega": ("alpha_lyr_stis_012.fits", "7201cd8566d53d384430c3d5fd2ae8d8122e9a7f765711748b49336f63237672",
             "https://archive.stsci.edu/hlsps/reference-atlases/cdbs/current_calspec/alpha_lyr_stis_012.fits")
}
FIT_HASH = "abc3f03b4db0c72b418758ced3acc93a7a1a693df5f9ecffad64bd952948e2e2"
SEAM_HASH = "16066c5ebab6e1e16e9f2c77561ca6fc98d95bde2246abed78ef39466d48a254"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def seal(path,value):
    data=(json.dumps(value,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
    if path.exists():
        if path.read_bytes()!=data:
            raise ValueError(f"Replay differs: {path}")
    else:
        with path.open("xb") as out:
            out.write(data)


def band(path):
    root = ElementTree.parse(path).getroot()
    comp = [n.get("value") for n in root.findall(".//{*}PARAM") if n.get("name")=="components"]
    if comp != ["Filter"]:
        raise ValueError(f"Unexpected filter provenance: {path}")
    table = votable.parse_single_table(path).to_table()
    if str(table["Wavelength"].unit) != "Angstrom":
        raise ValueError("Unexpected wavelength unit")
    w,t = (np.asarray(table[name],dtype=float) for name in ("Wavelength","Transmission"))
    if not (np.all(np.diff(w)>0) and np.isfinite(t).all() and np.all((t>=0)&(t<=1))):
        raise ValueError("Invalid throughput profile")
    return w,t


def bound(values):
    return dict(min=float(np.min(values)),max=float(np.max(values)))


def main():
    base, fit, seam = map(Path,sys.argv[1:])
    if digest(fit)!=FIT_HASH or digest(seam)!=SEAM_HASH:
        raise ValueError("IC 1805 upstream evidence differs")
    coefficients=json.loads(fit.read_bytes())["coefficients"]
    previous=json.loads(seam.read_bytes())
    edge = max(s["rFraction"] for t in previous["trials"] for r in t["results"]
               for s in r.get("signal",[]))
    inputs={}
    for key,(name,expected,source) in SOURCES.items():
        p=base/name
        if digest(p)!=expected:
            raise ValueError(f"Pinned spectrum or filter differs: {p}")
        inputs[key]=dict(file=name,sha256=expected,url=source)
    protocol=dict(schema="BKL046_IC1805_IGAPS_LINE_LEAKAGE_SENSITIVITY_V1",
        axes=["DIFFUSE_BACKGROUND/1","DIFFUSE_BACKGROUND/3"], sources=inputs,
        velocitySpanKmS=[-150,150], velocityStepKmS=10,
        listedWavelengthsAngstrom={"air":{"NII6548":6548.05,"Halpha":6562.80,"NII6583":6583.45},
                                   "vacuum":{"NII6548":6549.86,"Halpha":6564.61,"NII6583":6585.27}},
        assumedVegaMagnitudes={"r":.023,"halpha":.045},
        igapsSystemMoments={"r":{"meanFlam":2.44e-9,"ewAngstrom":745.3,"meanAngstrom":6224},
           "halpha":{"meanFlam":1.79e-9,"ewAngstrom":57.1,"meanAngstrom":6568}},
        systemMomentsReference="https://arxiv.org/abs/2002.05157 (Table 2, rounded values)",
        simulatedNarrowBandOffsetAngstrom=[-4.,0.,4.],
        mixturesNII6583ToHalpha=[0.,.25,1.], NII6548To6583=1/3,
        previousMaxRFraction=edge, previousFitSha256=FIT_HASH, previousSeamSha256=SEAM_HASH,
        scope="Synthetic line response under documented nominal passbands and assumed shifts; no field velocity, response map or absolute sky flux inferred.")
    seal(base/"protocollo.json",protocol)

    curves={k:band(base/SOURCES[k][0]) for k in ("r","halpha")}
    with fits.open(base/SOURCES["vega"][0],memmap=False) as hdus:
        tab=hdus[1].data
        if hdus[1].columns["WAVELENGTH"].unit!="ANGSTROMS" or hdus[1].columns["FLUX"].unit!="FLAM":
            raise ValueError("Unexpected CALSPEC units")
        wv,flux=(np.asarray(tab[n],dtype=float) for n in ("WAVELENGTH","FLUX"))
        if not np.all(np.diff(wv)>0):
            raise ValueError("CALSPEC wavelength order differs")
    def response(f,w,shift=0.):
        wave,tr=curves[f]
        return np.interp(w-shift,wave,tr,left=0.,right=0.)
    def area(f,shift,step,photon=True):
        wave=curves[f][0]+shift
        x=np.linspace(wave[0],wave[-1],round((wave[-1]-wave[0])/step)+1)
        return float(np.trapezoid(np.interp(x,wv,flux)*response(f,x,shift)*(x if photon else 1.),x))
    shifts=protocol["simulatedNarrowBandOffsetAngstrom"]
    raw_int={(band,shift):area(band,shift,.1) for band,shifts_per_band in (
        ("r",[0.]),("halpha",shifts)) for shift in shifts_per_band}
    for (f,s),v in raw_int.items():
        if abs(area(f,s,.25)/v-1)>1e-4:
            raise ValueError("Photon-weighted integral changed with integration step")
    sys_int={key:float(np.prod(list(val.values()))) for key,val in protocol["igapsSystemMoments"].items()}
    zp=10**(-.4*(.023-.045))
    velocities=np.arange(-150,151,10)
    records=[]
    for convention, lines in protocol["listedWavelengthsAngstrom"].items():
        lambdas=np.array([lines[k] for k in ("NII6548","Halpha","NII6583")])[None,:]*(
            1+velocities[:,None]/299792.458)
        for shift in shifts:
            for mode,integral_ratio in (
                ("CALSPECFilterOnly",raw_int["halpha",shift]/raw_int["r",0.]),
                ("IGAPSRoundedSystemMoments",sys_int["halpha"]/sys_int["r"])):
                # For the same optics at a single wavelength, common QE and atmosphere cancel
                # in the filter response ratio, but still enter the broadband Vega integrals.
                broad=lambdas*response("r",lambdas)
                narrow=lambdas*response("halpha",lambdas,shift)
                if not (np.all(broad>0) and np.all(narrow>0)):
                    raise ValueError("The line grid is outside the passband")
                for nii in protocol["mixturesNII6583ToHalpha"]:
                    mix=np.array([nii/3,1.,nii])
                    q=zp*integral_ratio*((broad@mix)/(narrow@mix))
                    for i,(v,r) in enumerate(zip(velocities,q,strict=True)):
                        records.append(dict(convention=convention,velocityKmS=int(v),narrowShiftAngstrom=shift,
                            normalization=mode,NII6583ToHalpha=nii,rToHalpha=float(r),
                            retained={name:1-k*float(r) for name,k in coefficients.items()}))
    pure=[r for r in records if r["NII6583ToHalpha"]==0]
    summary={}
    for mode in sorted({r["normalization"] for r in pure}):
        rows=[r for r in pure if r["normalization"]==mode]
        nominal=next(r for r in rows if r["convention"]=="air" and r["velocityKmS"]==0 and r["narrowShiftAngstrom"]==0)
        summary[mode]=dict(nominal=nominal,qRange=bound([r["rToHalpha"] for r in rows]),
            removalRange=bound([1-x for r in rows for x in r["retained"].values()]),
            priorBracketExceeded=sum(r["rToHalpha"]>edge for r in rows),
            leakageAboveFivePercent=sum(any(x<.95 for x in r["retained"].values()) for r in rows),
            rows=len(rows))
    mixtures={str(n):bound([r["rToHalpha"] for r in records if r["NII6583ToHalpha"]==n])
              for n in protocol["mixturesNII6583ToHalpha"]}
    report=dict(schema=protocol["schema"],protocolSha256=digest(base/"protocollo.json"),
        physicalScope="Surface brightness in line blends before any continuum correction; relative loss from the linear term k*r.",
        vegaFilterOnlyEnergyIntegralHa=area("halpha",0.,.1,photon=False),
        previousMaxRFraction=edge,coefficients=coefficients,HalphaOnly=summary,lineMixtureRanges=mixtures,
        records=records,nativeExecutions=0,scienceClosures=0)
    seal(base/"riscontro.json",report)
    print(json.dumps(dict(HalphaOnly=summary, mixtures=mixtures,energy=report["vegaFilterOnlyEnergyIntegralHa"])))


if __name__=="__main__":
    main()
