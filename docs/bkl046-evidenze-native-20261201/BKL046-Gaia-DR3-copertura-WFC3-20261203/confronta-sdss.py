import csv
from hashlib import sha256
from io import BytesIO, StringIO
import json
from pathlib import Path
import sys


PINS = {
    "u.dat":"f60f58b9058b0656b8541bf633acb7f8682527d351cc55cbccb8124813f3c33f",
    "g.dat":"238edfa6c0a4cb2f643621be2fb45488f15f92f626995469ac493ae44abca3f3",
    "r.dat":"088496c1c911b23897cd71e61c9f76bde15541bd65c0132c51baccd0e4170df4",
    "sdss-ugr.csv":"81250b1d5801a9a564e4e5099c6632989875e44fd687b8016510c4c5eb92f00b",
    "sdss-crossmatch.csv":"e9b2560606c3946668b8a16ca5819bdaf1f97ba142478a69adbf4c7ce53acdba",
}
XP_REPORT = "f9d4bfa59979286a7f77423a9a850ec0886d9148ab4acafd3c678b882d8c3023"
VETO = {"SATURATED", "SATUR_CENTER", "EDGE", "BADSKY", "BAD_COUNTS_ERROR", "INTERP_CENTER"}


def pinned(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"Frozen input differs: {path.name}")
    return raw


def table(root, name, key):
    raw = pinned(root / name, PINS[name]).decode()
    rows = list(csv.DictReader(StringIO("\n".join(line for line in raw.splitlines() if not line.startswith("#")))))
    result = {row[key]:row for row in rows}
    if len(result) != len(rows):
        raise ValueError("Duplicated catalogue identity")
    return result


def estimate(np, root, band, wave, spectrum):
    data = np.loadtxt(BytesIO(pinned(root / f"{band}.dat",PINS[f"{band}.dat"])))
    wavelength, transmission = data[:,0]/10, data[:,1]
    if np.any(np.diff(wavelength)<=0) or np.any(transmission<0):
        raise ValueError("Invalid SDSS curve")
    knots = np.union1d(wavelength,wave)
    grid = knots[(knots>=max(wave[0],wavelength[0])) & (knots<=min(wave[-1],wavelength[-1]))]

    def response(x):
        return np.interp(x,wavelength,transmission,left=0,right=0)

    def integral(x, fn):
        mid = (x[1:]+x[:-1])/2
        y = fn(x)
        return np.sum(np.diff(x)*(y[:-1]+4*fn(mid)+y[1:])/6)

    def ab_weight(x):
        y = response(x)
        dx = np.diff(x)
        slope = np.diff(y)/dx
        return np.sum(slope*dx+(y[:-1]-slope*x[:-1])*np.log1p(dx/x[:-1]))

    denominator = ab_weight(grid)
    absolute = ab_weight(wavelength)
    def photon(x,samples):
        return response(x)*x*np.interp(x,wave,samples)
    signed = integral(grid,lambda x:photon(x,spectrum))
    difference = integral(grid,lambda x:photon(x,np.maximum(0,-spectrum)))
    delta = -2.5*np.log10(1+difference/signed) if signed>0 else None
    return dict(abWeightCoverage=float(denominator/absolute),
                signedABProxy=float(signed/denominator), clippingDeltaMag=float(delta) if delta is not None else None)


def assess(np, root, upstream, specs, match, observed):
    s,r = specs["gaiaDr3SourceId"], specs["nativeRow"]
    link = match[s]
    row = observed[link["original_ext_source_id"]]
    raw = pinned(upstream/f"xp-{r:03}.tsv",specs["responseSha256"])
    samples=sorted((int(x[3]),float(x[4])) for line in raw.decode().splitlines()
                   if len(x:=line.split())==6 and x[0]==s)
    wave,y=np.array(samples).T
    if not np.array_equal(wave,np.arange(336,1021,2)) or not np.isfinite(y).all():
        raise ValueError("Incomplete spectrum")
    bands={band:estimate(np,root,band,wave,y) for band in "ugr"}
    reasons=[]
    if link["number_of_neighbours"]!="1" or link["number_of_mates"]!="0" or float(link["angular_distance"])>1:
        reasons.append("ambiguous association")
    if (row["clean"],row["mode"],row["type"])!=("1","1","6"):
        reasons.append("not clean primary star")
    for band in "gr":
        if set(row[f"flags{band.upper()}"].split()) & VETO or not 0<float(row[f"psfMagErr_{band}"])<=.05:
            reasons.append(f"{band} quality")
    diagnostic = None
    if not reasons:
        if min(bands[b]["signedABProxy"] for b in "gr") <=0:
            raise ValueError("Nonpositive synthetic G/R")
        signed=-2.5*np.log10(bands["g"]["signedABProxy"]/bands["r"]["signedABProxy"])
        delta=bands["g"]["clippingDeltaMag"]-bands["r"]["clippingDeltaMag"]
        gr=float(row["psfMag_g"])-float(row["psfMag_r"])
        diagnostic=dict(observedGR=gr,signedGR=float(signed),clippingDeltaGR=delta,
                        signedMinusObserved=float(signed-gr),clippedMinusObserved=float(signed+delta-gr),
                        quotedIndependentErrorsCombined=float(np.hypot(float(row["psfMagErr_g"]),float(row["psfMagErr_r"]))))
    return dict(nativeRow=r, gaiaDr3SourceId=s, objID=row["objID"], exclusions=reasons,
                bandSupport={key:val["abWeightCoverage"] for key,val in bands.items()},
                clippedShiftOnCoveredInterval={key:val["clippingDeltaMag"] for key,val in bands.items()},
                colorGR=diagnostic)


def main():
    root, upstream, packages=map(Path,sys.argv[1:])
    sys.path.insert(0,str(packages))
    import numpy as np
    reference=json.loads(pinned(upstream/"riscontro.json",XP_REPORT))
    match=table(root,"sdss-crossmatch.csv","source_id")
    observed=table(root,"sdss-ugr.csv","objID")
    rows=[assess(np,root,upstream,r,match,observed) for r in reference["matches"]]
    gr=[r["colorGR"] for r in rows if r["colorGR"] is not None]
    result=dict(schema="BKL046_SDSS_DR18_XP_NEGATIVE_CASES_COVERAGE_V1", inputs=PINS, allRows=len(rows),
                eligibleGR=len(gr), medianAbsSignedMinusObservedMag=float(np.median([abs(r["signedMinusObserved"]) for r in gr])),
                medianObservedQuotedErrorMag=float(np.median([r["quotedIndependentErrorsCombined"] for r in gr])),
                maxAbsClippingGRMag=max(abs(r["clippingDeltaGR"]) for r in gr),
                comparedFullUColor=False, rows=rows, scientificClosures=0)
    print(json.dumps(result,indent=2,allow_nan=False))


if __name__=="__main__":
    main()
