"""Check the RAW electronic level and replay the default-bias FLT arithmetic."""
import hashlib
import json
from pathlib import Path
import sys

INPUTS_V674 = "11147a1c0857531601531e843d3606b5037024b25123856ec9ac8929f7369295"
INPUTS_V667 = "df0fa293abbd1f63c9d1f3c1b3854f02ec129620350e900764a107be8c9702c9"
CTE_PLAN = "8b40d8bbd63711aac90f41933e00522e698f0c04469676d6267e973341e40a78"
CCDTAB = "4f688947f46e9109dfa150f29b1a5ee95ec2f6a28eaf56851285adf796fb84aa"
SCI = ("ibch01ttq","ibch01tvq","ibch01u9q")
BIAS = ("ib91jak3q","ib91j8d2q")
HX = slice(1044,2068)
HY = slice(1027,2051)
FLAT_X = slice(1019,2043)
FLAT_Y = slice(1027,2051)
CAL_SRC = "733bd3e2ff44ecab9721f33b52e7157a1f1eeca7"


def check(path, expected):
    with path.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != expected:
            raise ValueError(f"Hash mismatch: {path.name}")
    return path


def sci(hdus):
    matches = [hdu for hdu in hdus if hdu.name == "SCI" and hdu.header["CCDCHIP"] == 2]
    selected, = matches
    return selected


def config(image, table):
    h = image[0].header
    assert h["CCDTAB"].split("$")[-1] == "t291659mi_ccd.fits"
    s = sci(image).header
    bins = tuple(round(1 / s[f"LTM{i}_{i}"]) for i in (1, 2))
    names = tuple(f"CCDOFST{amp}" for amp in "ABCD")
    result, = [r for r in table if r["CCDAMP"].strip() == h["CCDAMP"]
               and (r["CCDCHIP"],r["CCDGAIN"]) == (2,h["CCDGAIN"])
               and (r["BINAXIS1"],r["BINAXIS2"]) == bins
               and all(r[k] == h[k] for k in names)]
    return float(result["CCDBIASC"]), float(result["ATODGNC"]), float(
        np.asarray([result[f"ATODGN{amp}"] for amp in "ABCD"], dtype=np.float64).mean())


def quantile(values, q=(.05,.5,.95)):
    return [float(v) for v in np.quantile(values, q)]


def read_reference(directory, files, name):
    with fits.open(check(directory/name, files[name]), memmap=False) as refs:
        h = sci(refs)
        if h.shape != (2051,4096) or any(h.header[k] != 0 for k in ("LTV1","LTV2")):
            raise ValueError(f"Unexpected reference geometry: {name}")
        return h.data[FLAT_Y,FLAT_X].astype(np.float64), h.header.get("BUNIT", refs[0].header.get("BUNIT"))


def main(root, work):
    rawdir = root/"BKL046-SPCC-NGC1850-ibrido-cte-v674"
    fltdir = root/"BKL046-SPCC-WFC3-conteggi-v667"
    ctedir = root/"BKL046-SPCC-NGC1850-CTE-v670"
    inputs = json.loads(check(rawdir/"ingressi.json", INPUTS_V674).read_text(encoding="utf-8"))["sha256"]
    flt_inputs = json.loads(check(fltdir/"acquisizione-fits.json", INPUTS_V667).read_text(encoding="utf-8"))
    flt_sha = {item["name"]:item["sha256"] for item in flt_inputs}
    cte_inputs = json.loads(check(ctedir/"protocollo.json", CTE_PLAN).read_text(encoding="utf-8"))["files"]
    darkname = "55515589i_drk.fits"
    dark, darkunit = read_reference(ctedir, cte_inputs, darkname)
    with fits.open(check(rawdir/"1681903ii_bia.fits",inputs["1681903ii_bia.fits"])) as ref:
        bias_ref = sci(ref).data[HY,HX].astype(np.float64)
    with fits.open(check(work/"t291659mi_ccd.fits",CCDTAB)) as ccdtab, fits.open(
            check(rawdir/"q911321oi_osc.fits",inputs["q911321oi_osc.fits"])) as osctab:
        table = ccdtab[1].data
        osc, = [r for r in osctab[1].data if r["CCDAMP"].strip() == "ABCD"
                and (r["CCDCHIP"],r["BINX"],r["BINY"],r["NX"],r["NY"]) == (2,1,1,4206,2070)]
        serial = {}
        for label in "AC":
            x1,x2 = (int(osc[f"BIASSECT{label}{i}"]) for i in (1,2))
            serial[label] = (x1,x2)
        comparisons = []
        for source in SCI:
            old, new = source+"-raw.fits", source+"_flt.fits"
            with fits.open(check(rawdir/old,inputs[old]), memmap=False) as raw, fits.open(
                    check(fltdir/new,flt_sha[new]), memmap=False) as flt:
                h = flt[0].header
                i = sci(flt)
                default, gain_c, mean_gain = config(raw,table)
                if h["PCTECORR"] != "OMIT" or abs(default-h["BIASLEVC"]) > 0.001:
                    raise ValueError("Unexpected archival calibration")
                if abs(gain_c-h["ATODGNC"]) > 1e-6 or h["DARKFILE"].split("$")[-1] != darkname:
                    raise ValueError("Unexpected gain or dark")
                flatname = h["PFLTFILE"].split("$")[-1]
                flat, flatunit = read_reference(ctedir,cte_inputs,flatname)
                raw_data = sci(raw).data.astype(np.float64)
                observed = i.data.astype(np.float64)
                dq = flt["DQ",i.header["EXTVER"]].data
                clean = (dq == 0) & np.isfinite(observed) & np.isfinite(flat) & (flat > 0)
                outcomes = {}
                for tag, dark_time, scale in (("primary",h["EXPTIME"],mean_gain),
                                              ("alternateDarkTime",h["DARKTIME"],mean_gain),
                                              ("alternateSingleAmpGain",h["EXPTIME"],gain_c)):
                    modeled = (raw_data-bias_ref-default-dark*dark_time/gain_c)*scale*h["PHTRATIO"]/flat
                    residual = modeled[clean]-observed[clean]
                    outcomes[tag] = dict(percentiles05_50_95Electrons=quantile(residual),
                                         p99AbsElectrons=float(np.quantile(np.abs(residual),.99)))
                comparisons.append(dict(root=source,filter=h["FILTER"],cleanPixels=int(clean.sum()),
                                        defaultBiasDN=default, gainC=gain_c, meanGain=mean_gain,
                                        flatUnit=flatunit,darkUnit=darkunit, branches=outcomes))
        bias_offsets = []
        for source in BIAS:
            name=source+"-raw.fits"
            with fits.open(check(rawdir/name,inputs[name]),memmap=False) as img:
                default,gain_c,_ = config(img,table)
                array = sci(img).data
                readout = {}
                for label,(x1,x2) in serial.items():
                    med = np.median(array[HY,x1-1:x2],axis=1)
                    readout[label] = dict(colsFits=[x1,x2], medianDN=float(np.median(med)),
                                          rowP05P50P95DN=quantile(med),
                                          offsetToDefaultDN=float(np.median(med)-default),
                                          offsetToDefaultElectrons=float((np.median(med)-default)*gain_c))
                bias_offsets.append(dict(root=source, serialChannels=readout,
                                         insertionMedianRawDN=float(np.median(array[HY,HX]))))
    print(json.dumps(dict(schema="BKL046-NGC1850-raw-bias-v675",calwf3SourceCommit=CAL_SRC,
                          replay=comparisons,biasFrames=bias_offsets,
                          serialMediansAreDiagnosticOnly=True,cteExecuted=False,scientificClosures=0),
                     indent=2, allow_nan=False))


if __name__ == "__main__":
    sys.path.insert(0,sys.argv[3])
    import numpy as np
    from astropy.io import fits
    main(Path(sys.argv[1]),Path(sys.argv[2]))
