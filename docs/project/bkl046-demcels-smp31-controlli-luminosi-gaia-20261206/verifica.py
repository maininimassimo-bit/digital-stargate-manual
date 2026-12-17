"""Identify the four bright SMP31 controls with epoch-propagated Gaia positions."""
from csv import DictReader
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import sys

from astropy.coordinates import SkyCoord
from astropy import units as u
from astropy.time import Time
import numpy as np

HERE=Path(__file__).parent
PRIOR=HERE.parent/"BKL046-DeMCELS-SMP31-controlli-luminosi-S1-20261206/riscontro.json"
PRIOR_SHA="16061e18bba702828931e70890e96b30c335eb65df066655ad177ca3b66f4089"
FILES={
    "gaia-esa.csv":"da9d385155a664d18e74f8e60e736b3ed395c5dd542fc022d81d17316ce3fc07",
    "gaia-dr3lite.csv":"f259c5baeebb093086edb7b3bb6627d8236a696d4a8ead1c1e7bb9c9f1f1566f",
    "gaia-dr4-ari.csv":"899ce64a60a6b1cf5659a1b2c706919c6c2465ac88785cae4cf48bd5a0e16fed",
}
EPOCH=Time("2019-01-08T08:03:40",scale="utc").jyear


def raw(path,pin):
    content=path.read_bytes()
    if sha256(content).hexdigest()!=pin:
        raise ValueError(f"{path.name}: fingerprint differs")
    return content


def position(row):
    pos=SkyCoord(float(row["ra"]),float(row["dec"]),unit="deg")
    if row["pmra"] and row["pmdec"]:
        offset=EPOCH-float(row["ref_epoch"])
        return pos.spherical_offsets_by(offset*float(row["pmra"])*u.mas,offset*float(row["pmdec"])*u.mas),True
    return pos,False


def identify(point,catalog):
    order=[]
    for row in catalog:
        where,moved=position(row)
        order.append((float(point.separation(where).arcsec),row,moved))
    order.sort(key=lambda t:(t[0],t[1]["source_id"]))
    sep,ref,moved=order[0]
    if sep>=1. or order[1][0]<1.:
        raise ValueError("No unique Gaia match within one arcsecond")
    other=[(d,r) for d,r,m in order[1:] if d<5.]
    mag=float(ref["phot_g_mean_mag"])
    return {"sourceId":ref["source_id"],"matchArcsec":sep,"properMotionApplied":moved,
            "photGMeanMag":mag,"photVariableFlag":ref["phot_variable_flag"],
            "variabilityBestClass":ref.get("phot_variable_best_class") or None,
            "parallaxMas":float(ref["parallax"]) if ref["parallax"] else None,
            "ruwe":float(ref["ruwe"]) if ref.get("ruwe") else None,
            "nextSourceArcsec":min((d for d,r in other),default=None),
            "neighborsWithinAperture":[{"sourceId":r["source_id"],"separationArcsec":d,
                                      "deltaGaiaGMag":float(r["phot_g_mean_mag"])-mag}
                                       for d,r in other if d<=2.5 and r["phot_g_mean_mag"]]}


def run():
    data={name:list(DictReader(StringIO(raw(HERE/name,pin).decode("utf-8-sig"))))
          for name,pin in FILES.items()}
    a=data["gaia-esa.csv"]
    mirror={r["source_id"]:r for r in data["gaia-dr3lite.csv"]}
    assert len(a)==len(mirror)==17
    for row in a:
        assert all(float(row[k])==float(mirror[row["source_id"]][k]) for k in ("ra","dec","phot_g_mean_mag"))
    input_data=json.loads(raw(PRIOR,PRIOR_SHA))
    found=[]
    for candidate in input_data["candidates"]:
        if not candidate.get("detectedInBothPoses"):
            continue
        point=SkyCoord(*candidate["skyDegrees"],unit="deg")
        dr3=identify(point,a)
        dr4=identify(point,data["gaia-dr4-ari.csv"])
        if dr3["sourceId"]!=dr4["sourceId"] or (candidate["gaiaSourceId"] and candidate["gaiaSourceId"]!=dr3["sourceId"]):
            raise ValueError("Catalog identities differ")
        found.append({"rawXY1Based":candidate["rawXY1Based"],
                      "peakFractionOfRawThreshold":candidate["fractionOfThreshold"],
                      "relativeFluxDifferenceFromFaintStarScale":candidate["fractionalDifferenceFromFaintStarScale"],
                      "dr3":dr3,"dr4":dr4})
    assert len(found)==4
    return {"schema":"BKL046_SMP31_NEAR_THRESHOLD_GAIA_IDENTITIES_V1",
            "sourceCandidatesSha256":PRIOR_SHA,"sourceCatalogSha256":FILES,"observedEpochJulianYear":EPOCH,
            "dr3AstrometryAndPhotometryMatchedIndependentMirror":True,
            "linearProperMotionAppliedWhereAvailable":True,"parallaxCorrectionApplied":False,
            "catalogNeighborFluxInN662Quantified":False,"absoluteLinearityQualified":False,
            "scientificClosure":False,"sources":found}


if __name__=="__main__":
    with Path(sys.argv[1]).open("x", encoding="utf-8",newline="\n") as out:
        json.dump(run(),out,indent=2,allow_nan=False)
        out.write("\n")
