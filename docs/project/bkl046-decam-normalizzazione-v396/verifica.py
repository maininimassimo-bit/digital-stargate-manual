from hashlib import sha256
from itertools import product
import json
from math import isclose, isfinite, log10
from pathlib import Path
import sys

HERE=Path(__file__).parent
PLAN="740c21d93fad4c226cae9571d38901c2af88437de08847af232dea00ecae9563"
G=HERE.parent/"BKL046-DECam-coppie-g-r-FITS-v324"
R=Path("U:/coordinatore-r4-bkl046/BKL046-DECam-90s-FITS-v1")
sys.path.insert(0,str(HERE.parent/"BKL046-ACS-WFC-runtime-7.2.0"))
from astropy.io import fits


def read(path,pin):
    blob=path.read_bytes()
    if sha256(blob).hexdigest()!=pin:
        raise ValueError(f"Pin differs: {path.name}")
    return blob


def load(path,pin):
    return json.loads(read(path,pin))


plan=load(HERE/"protocollo.json",PLAN)
pairs=load(G/"riscontro.json",plan["v324"])["pairs"]
previous=load(HERE.parent/"BKL046-DECam-XP-g-r-v327/riscontro.json",plan["v327"])
metadata={(row["field"],row["ccd"]):row["header"] for row in previous["pairs"]}
archive={"g":(G,load(G/"acquisizione.json",plan["gInputs"])),
         "r":(R,load(R/"acquisizione-parziale.json",plan["rInputs"])["visits"])}
apertures=load(HERE.parent/"BKL046-DECam-apertura-estesa-v395/riscontro-definitivo.json",plan["v395"])
values={}
errors=[]
for pair in pairs:
    field,ccd=pair["field"],pair["ccd"]
    by_band={}
    for band,(base,tickets) in archive.items():
        pin=tickets[pair[band]]["sci"]
        with fits.HDUList.fromstring(read(base/pin["file"],pin["sha256"])) as image:
            prime,science=image[0].header,image[ccd].header
            row={key:prime[key] for key in ("EXPNUM","MAGZERO","MAGZPT","EXPTIME","PLVER","PHOTREF")}
            expected=metadata[field,ccd][band]
            assert all(row[k]==expected[k] for k in ("EXPNUM","MAGZERO","MAGZPT","EXPTIME","PHOTREF"))
            row["unit"]=science.get("BUNIT",prime.get("BUNIT"))
            row["amplifierGain"]=[science[key] for key in ("GAINA","GAINB")]
            assert all(isfinite(x) and x>0 for x in row["amplifierGain"])
            errors.append(abs(row["MAGZERO"]-row["MAGZPT"]-2.5*log10(row["EXPTIME"])))
            by_band[band]=row
    assert {row["EXPTIME"] for row in by_band.values()}=={90.0}
    zero=by_band["g"]["MAGZERO"]-by_band["r"]["MAGZERO"]
    rate=by_band["g"]["MAGZPT"]-by_band["r"]["MAGZPT"]
    assert isclose(zero,rate,abs_tol=.002)
    gain_terms=[2.5*log10(g/r) for g,r in product(by_band["g"]["amplifierGain"],by_band["r"]["amplifierGain"])]
    values[field,ccd]=dict(field=field,ccd=ccd,bands=by_band,
                           headerColor=zero,headerColorRate=rate,gainColorTerms=gain_terms)

[target]=[value for key,value in values.items() if key[0]=="NGC253"]
checks=[]
for match in apertures["contrasts"]:
    if match["radius"]!=12:
        continue
    anchor=values["NGC1291",match["ngc1291Ccd"]]
    color_difference=target["headerColor"]-anchor["headerColor"]
    remainder=match["after"]-color_difference
    gain_bound=max(abs(a-b) for a,b in product(target["gainColorTerms"],anchor["gainColorTerms"]))
    checks.append(dict(ccd=match["ngc1291Ccd"],annulus=match["annulus"],
                       contrast=match["after"],headerZeroPointTerm=color_difference,
                       remainder=remainder,headerTermFraction=color_difference/match["after"],
                       sharedGainConventionMaxChange=gain_bound))
assert len(checks)==6 and max(errors)<.002
result=dict(schema="BKL046_DECAM_COLOR_ZERO_POINT_DECOMPOSITION_RESULT_V1",planSha256=PLAN,
            headers=list(values.values()),comparisons=checks,exposureNormalizationMaxError=max(errors),
            repeated90SecondExposures=True,unitEstablishedForAllFrames=False,gainApplied=False,
            causalAttribution=False,zeroPointFit=False,nativeStarted=False,scientificClosures=0)
with Path(sys.argv[1]).open("x",encoding="utf-8",newline="\n") as out:
    json.dump(result,out,sort_keys=True,indent=2,allow_nan=False)
    out.write("\n")