"""Freeze a separate crowded-field cohort with explicit Gaia neighbours."""
import csv
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import sys
from zipfile import ZipFile

from astropy.time import Time
import numpy as np
from scipy.spatial import cKDTree


HERE=Path(__file__).resolve().parent
CENTER=(270.675,-22.971666666666668)
SCALE=np.cos(np.deg2rad(CENTER[1]))
EPOCH=2025.4
CATALOG_PIN="cd8dc97c2e478235c1ec0b9b642ac1f9e6e923e77a89282d6490b29db2d85b8d"
PS1_PIN="76ce2d3153f798fcb183ae43f60e70b155d1b40ada7ab25fa03e3df20b89070e"


def sha(raw):
    return sha256(raw).hexdigest()


def planar(ra,dec):
    return np.asarray(((ra-CENTER[0])*3600*SCALE,(dec-CENTER[1])*3600))


def main(root):
    archive_path=root/"DSG-Shared-BKL046-M20-DECam-Gaia-registro-d5965b4af272"/"BKL046-M20-DECam-Gaia-registro-v1.zip"
    if sha(archive_path.read_bytes())!="d5965b4af272cfd04d9cffc1c79ce0eed26dacbd377bfba203ceefd99d3192dd":
        raise ValueError("Unexpected Gaia archive")
    with ZipFile(archive_path) as archive:
        gaia=archive.read("catalog.csv")
    ps1=(HERE.parent/"BKL046-ZTF-Trifida-ZeroPoint-20261209"/"ps1-dr2.csv").read_bytes()
    if sha(gaia)!=CATALOG_PIN or sha(ps1)!=PS1_PIN:
        raise ValueError("Unexpected Gaia or PS1 table")
    rows=[]
    for row in csv.DictReader(StringIO(gaia.decode("utf-8-sig"))):
        ra,dec,epoch=map(float,(row["ra"],row["dec"],row["ref_epoch"]))
        if np.max(np.abs(planar(ra,dec)))>450:
            continue
        pm=np.asarray([float(row[key] or 0) for key in ("pmra","pmdec")])/1000
        pos=planar(ra,dec)
        at=pos+(EPOCH-epoch)*pm
        rows.append(dict(gaia=row["source_id"],g=float(row["phot_g_mean_mag"] or "inf"),
                         base=pos,xy=at,pm=pm,epoch=epoch))
    cat=list(csv.DictReader(StringIO(ps1.decode("utf-8"))))
    pspos=np.asarray([planar(float(row["raMean"]),float(row["decMean"])) for row in cat])
    pstree=cKDTree(pspos)
    ps_epochs=Time([float(row["epochMean"]) for row in cat],format="mjd",scale="utc").jyear
    gaia_tree=cKDTree([row["xy"] for row in rows])
    candidates=[]
    counts=dict(crowdedGaiaPairs=0,ambiguousOrMissingPS1=0,outsidePS1FluxDomain=0)

    def match(row):
        vicinity=pstree.query_ball_point(row["base"],r=4+12*np.linalg.norm(row["pm"]))
        matches=[]
        for idx in vicinity:
            offset=pspos[idx]-row["base"]-(ps_epochs[idx]-row["epoch"])*row["pm"]
            if np.linalg.norm(offset)<.85:
                matches.append(idx)
        if len(matches)!=1:
            return None
        obj=cat[matches[0]]
        values=dict(ps1=obj["objID"],ps1r=float(obj["rMeanPSFMag"]),ps1g=float(obj["gMeanPSFMag"]),
                    er=float(obj["rMeanPSFMagErr"]),eg=float(obj["gMeanPSFMagErr"]))
        if min(int(obj["ng"]),int(obj["nr"]))<3 or not 0<values["er"]<.1 or not 0<values["eg"]<.1:
            return None
        return dict(gaia=row["gaia"],ra=float(CENTER[0]+row["xy"][0]/(3600*SCALE)),
                    dec=float(CENTER[1]+row["xy"][1]/3600),**values)

    for i,j in sorted(gaia_tree.query_pairs(4.0)):
        a,b=rows[i],rows[j]
        sep=float(np.linalg.norm(a["xy"]-b["xy"]))
        if sep<1.15 or max(np.max(abs(a["xy"])),np.max(abs(b["xy"])))>425 or not all(13.5<row["g"]<20 for row in (a,b)):
            continue
        neighbours=set(gaia_tree.query_ball_point(a["xy"],7))|set(gaia_tree.query_ball_point(b["xy"],7))
        others=[rows[index] for index in sorted(neighbours-{i,j}) if rows[index]["g"]<20.5]
        if not others:
            continue
        counts["crowdedGaiaPairs"]+=1
        found=[match(row) for row in (a,b)]
        if None in found or found[0]["ps1"]==found[1]["ps1"]:
            counts["ambiguousOrMissingPS1"]+=1
            continue
        p,s=sorted(found,key=lambda row:row["ps1r"])
        if not (13.5<=p["ps1r"]<=18.5 and 13.5<=s["ps1r"]<=18.5
                and s["ps1r"]-p["ps1r"]<=1.75 and all(-.5<r["ps1g"]-r["ps1r"]<3 for r in (p,s))):
            counts["outsidePS1FluxDomain"]+=1
            continue
        neighbours_fixed=[dict(gaia=r["gaia"],ra=float(CENTER[0]+r["xy"][0]/(3600*SCALE)),
            dec=float(CENTER[1]+r["xy"][1]/3600), g=r["g"]) for r in others]
        candidates.append(dict(primary=p,secondary=s,separationArcsec=sep,neighbours=neighbours_fixed,
            ps1FluxRatio=float(10**(-.4*(s["ps1r"]-p["ps1r"])))))
    return dict(schema="BKL046_TRIFID_CROWDED_PAIR_CATALOG_PLAN_V1",gaiaSha256=CATALOG_PIN,ps1Sha256=PS1_PIN,
        properMotionEpoch=EPOCH,footprintHalfWidthArcsec=425,separationBoundsArcsec=[1.15,4.0],
        modelsGaiaNeighboursWithinArcsec=7,thirdSourceLimitG=20.5,ps1CrossmatchRadiusArcsec=.85,
        maximumPS1MagnitudeDifference=1.75,counts=counts,cohort=candidates,imagePixelsUsedForSelection=False)


if __name__=="__main__":
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True,allow_nan=False))
