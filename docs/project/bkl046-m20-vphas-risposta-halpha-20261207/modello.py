"""Sensitivity of the VPHAS+ r subtraction to H-alpha and [N II] line leakage."""
from hashlib import sha256
from io import BytesIO
from itertools import product
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET


HERE = Path(__file__).resolve().parent
PINS = {
    "Halpha.xml": "2375e56b51171fc33f1c8285f98ab3147b156c1d8935297c68bef62220d569e7",
    "r_SDSS.xml": "90d955118eca352468cf463ed7f215535c343af7c62db1f0c2a2528c630630e6",
    "vega.fits": "7201cd8566d53d384430c3d5fd2ae8d8122e9a7f765711748b49336f63237672",
    "contrasti.json": "d07ed57e8a741aaa43bb0fe02e50864a3defbcad9b49bdfe8cf0385d705b64c2",
    "cutout.json": "d65db236b044fa45a7e7824dc4c4e52d984a10790e1375d0013c5f57f2f9e0e4",
}
LINES = (6548.05, 6562.8, 6583.45)


def read(name, expected):
    data = (HERE / name).read_bytes()
    if sha256(data).hexdigest() != expected:
        raise ValueError(f"{name}: fingerprint mismatch")
    return data


def main(runtime):
    sys.path.insert(0, str(runtime))
    import numpy as np
    from astropy.io import fits

    def profile(name, detector):
        leaf = name + ".xml"
        table = ET.fromstring(read(leaf,PINS[leaf])).find(".//{*}TABLE")
        metadata = {p.get("name"): p.get("value") for p in table.findall("{*}PARAM")}
        fields = [(f.get("name"), f.get("unit") or "") for f in table.findall("{*}FIELD")]
        if (fields != [("Wavelength","Angstrom"),("Transmission","")]
                or metadata["filterID"] != "Paranal/OmegaCAM."+name
                or metadata["DetectorType"] != str(detector)):
            raise ValueError("unexpected passband metadata")
        samples = np.asarray([[float(value.text) for value in row]
                              for row in table.findall(".//{*}TABLEDATA/{*}TR")])
        x, y = samples.T
        if not (np.isfinite(samples).all() and (np.diff(x) > 0).all() and (y >= 0).all()):
            raise ValueError("invalid passband grid")
        return (x,y), {key:metadata[key] for key in ("filterID","DetectorType","components","ProfileReference")}

    ha, ha_params = profile("Halpha", 0)
    red, red_params = profile("r_SDSS", 1)
    with fits.open(BytesIO(read("vega.fits", PINS["vega.fits"])), memmap=False) as h:
        spectrum = h[1].data
        vg_x = np.asarray(spectrum["WAVELENGTH"],dtype=float)
        vg_y = np.asarray(spectrum["FLUX"],dtype=float)
        if not ((np.diff(vg_x) > 0).all() and np.isfinite(vg_y).all()
                and h[1].columns["FLUX"].unit == "FLAM"):
            raise ValueError("invalid CALSPEC flux")
    observed = json.loads(read("contrasti.json", PINS["contrasti.json"]))
    cutout = json.loads(read("cutout.json", PINS["cutout.json"]))
    zeropoints = {name: v["magZeroPoint"] + 2.5 * np.log10(v["exposureSeconds"])
                  for name,v in cutout["samples"].items()}
    reference_gain = 10 ** (0.4 * (zeropoints["ha"] - zeropoints["r"]))
    slopes = observed["measurements"]["90"]["nativeNbPerRSlopesByHeldQuadrant"]

    def characterize(curve, shift, exponent, alpha, velocity, nii, spacing):
        x, y = curve
        x = x + shift
        if not vg_x[0] < x[0] < x[-1] < vg_x[-1]:
            raise ValueError("insufficient CALSPEC support")
        grid = np.linspace(x[0],x[-1], int(np.ceil((x[-1]-x[0])/spacing))+1)
        support = np.unique(np.concatenate((grid, x, vg_x[(vg_x > x[0]) & (vg_x < x[-1])])))
        response = np.interp(support,x,y)*support**exponent
        vega = np.trapezoid(response*np.interp(support,vg_x,vg_y), support)
        continuum = np.trapezoid(response*(support/6562.8)**alpha,support)
        lines = np.asarray(LINES)*(1+velocity/299792.458)
        line = float(np.dot(np.interp(lines,x,y,left=0,right=0)*lines**exponent,(nii/3,1,nii)))
        if min(vega, continuum, line) <= 0:
            raise ValueError("degenerate response")
        return np.array([continuum/vega,line/vega,line/continuum])

    rows = []
    for mode, shift, alpha, velocity, nii in product(("photonBoth","svoMetadata"),
                        (-10,0,10), (-2,0,2), (-100,0,100), (0,.3,1)):
        exponent = 1 if mode == "photonBoth" else 0
        h = characterize(ha,shift,exponent,alpha,velocity,nii,.25)
        b = characterize(red,0,1,alpha,velocity,nii,.25)
        h2 = characterize(ha,shift,exponent,alpha,velocity,nii,.125)
        b2 = characterize(red,0,1,alpha,velocity,nii,.125)
        if not (np.allclose(h,h2,rtol=1e-5,atol=0) and np.allclose(b,b2,rtol=1e-5,atol=0)):
            raise ValueError("integration refinement")
        continuum_gain = reference_gain*h2[0]/b2[0]
        line_gain = reference_gain*h2[1]/b2[1]
        rows.append(dict(mode=mode, narrowBandShiftAngstrom=shift,slopeF_lambda=alpha,
                         velocityKmS=velocity, nii6583ToHalpha=nii,
                         relativeLinePerEquivalentWidth={"ha":float(h2[2]),"r":float(b2[2])},
                         modeledNbPerRContinuum=float(continuum_gain),
                         fractionLineRemovedByContinuumMatchedScaling=float(continuum_gain/line_gain),
                         fractionsLineRemovedByObservedSlopes=[float(s/line_gain) for s in slopes]))
    return dict(schema="BKL046_VPHAS_H_ALPHA_R_LEAKAGE_V1",
                pins=PINS, profiles={"ha":ha_params,"r":red_params},
                headerVegaZeropoints=zeropoints, observedSlopes=slopes, rows=rows,
                calibratedDiffuseFlux=False, measuredExposurePassband=False,
                scientificClosures=0,nativeExecutions=0)


if __name__ == "__main__":
    result = main(Path(sys.argv[1]))
    print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False))
