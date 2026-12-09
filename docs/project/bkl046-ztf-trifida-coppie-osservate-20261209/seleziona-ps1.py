"""Freeze a separate list of resolved PS1 pairs, reporting Gaia support for each component."""
import csv
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import runpy
import sys
from zipfile import ZipFile

from astropy.time import Time
import numpy as np
from scipy.spatial import cKDTree


HERE=Path(__file__).resolve().parent
BASE_PIN="292c8f46802a80f3e211590a95f4a89dbd336c402508e2097caf9418b6e1c98f"


def main(root):
    source=HERE/"seleziona.py"
    if sha256(source.read_bytes()).hexdigest()!=BASE_PIN:
        raise ValueError("Frozen cohort selector differs")
    api=runpy.run_path(str(source))
    archive=root/"DSG-Shared-BKL046-M20-DECam-Gaia-registro-d5965b4af272"/"BKL046-M20-DECam-Gaia-registro-v1.zip"
    if sha256(archive.read_bytes()).hexdigest()!="d5965b4af272cfd04d9cffc1c79ce0eed26dacbd377bfba203ceefd99d3192dd":
        raise ValueError("Unexpected Gaia archive")
    with ZipFile(archive) as z:
        gaia=z.read("catalog.csv")
    ps1=(HERE.parent/"BKL046-ZTF-Trifida-ZeroPoint-20261209"/"ps1-dr2.csv").read_bytes()
    if sha256(gaia).hexdigest()!=api["CATALOG_PIN"] or sha256(ps1).hexdigest()!=api["PS1_PIN"]:
        raise ValueError("Unexpected Gaia or PS1 table")
    sky=[]
    for row in csv.DictReader(StringIO(gaia.decode("utf-8-sig"))):
        ra,dec,epoch=map(float,(row["ra"],row["dec"],row["ref_epoch"]))
        xy=api["planar"](ra,dec)
        if max(abs(xy))>450:
            continue
        pm=np.asarray([float(row[k] or 0) for k in ("pmra","pmdec")])/1000
        sky.append((row["source_id"],xy,pm,epoch,float(row["phot_g_mean_mag"] or "inf")))
    tree=cKDTree([row[1] for row in sky])
    valid=[]
    for row in csv.DictReader(StringIO(ps1.decode("utf-8"))):
        ra,dec,g,r,eg,er=map(float,(row["raMean"],row["decMean"],row["gMeanPSFMag"],row["rMeanPSFMag"],
                                  row["gMeanPSFMagErr"],row["rMeanPSFMagErr"]))
        xy=api["planar"](ra,dec)
        if max(abs(xy))>434 or min(int(row["ng"]),int(row["nr"]))<3 or not (0<eg<.1 and 0<er<.1 and
                13.5<=r<=18.5 and -.5<g-r<3):
            continue
        valid.append(dict(ps1=row["objID"],ps1epoch=float(row["epochMean"]),ra=ra,dec=dec,ps1r=r,ps1g=g,xy=xy))
    epochs=Time([row["ps1epoch"] for row in valid],format="mjd",scale="utc").jyear
    ps_tree=cKDTree([row["xy"] for row in valid])
    candidates=[]
    for i,j in sorted(ps_tree.query_pairs(4.0)):
        a,b=valid[i],valid[j]
        sep=float(np.linalg.norm(a["xy"]-b["xy"]))
        if sep<1.15 or max(max(abs(x["xy"])) for x in (a,b))>425 or abs(a["ps1r"]-b["ps1r"])>1.75:
            continue
        # A third PS1 source is diagnosed independently from a Gaia counterpart.
        others=(set(ps_tree.query_ball_point(a["xy"],7))|set(ps_tree.query_ball_point(b["xy"],7)))-{i,j}
        if others:
            continue
        components=[]
        for index in (i,j):
            photo=valid[index]
            near=tree.query_ball_point(photo["xy"],3)
            matched=[sky[k] for k in near if np.linalg.norm(sky[k][1]+(epochs[index]-sky[k][3])*sky[k][2]-photo["xy"])<.85]
            stars=[entry[0] for entry in matched]
            components.append({key:val for key,val in photo.items() if key!="xy"}|{"gaiaCandidates":stars})
        p,s=sorted(components,key=lambda row:row["ps1r"])
        if not p["gaiaCandidates"] or len(p["gaiaCandidates"])!=1 or len(s["gaiaCandidates"])>1:
            continue
        if p["gaiaCandidates"]==s["gaiaCandidates"]:
            continue
        candidates.append(dict(primary=p,secondary=s,separationArcsec=sep,rFluxRatio=float(10**(-.4*(s["ps1r"]-p["ps1r"])))))
    return dict(schema="BKL046_TRIFID_RESOLVED_PS1_PAIR_CONTROL_PLAN_V1",gaiaSha256=api["CATALOG_PIN"],
        ps1Sha256=api["PS1_PIN"],separationBoundsArcsec=[1.15,4.0],maxContrastMag=1.75,
        cohort=candidates,qualityFilteredPS1Sources=len(valid),primaryGaiaMatchRequired=True,
        secondaryGaiaMatchOptional=True,selectedFromImagePixels=False)


if __name__=="__main__":
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True,allow_nan=False))
