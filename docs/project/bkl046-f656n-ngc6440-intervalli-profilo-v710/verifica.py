"""Transfer the frozen 30 Dor profile-interval calibrations to NGC 6440."""
import hashlib
import json
from pathlib import Path
import runpy
import sys
import warnings

sys.path.insert(0,sys.argv[2])
from astropy.io import fits
from astropy.time import Time
from astropy.wcs import FITSFixedWarning,WCS
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial import cKDTree

PROTOCOL="cc09fc6c1b1923c6047379e3ebc10724494a197bf7d592b97bdab41931a10817"
V709_CODE="ace5b8e640b2cb5156fff0c1c7a8baed9ecfc3171c113fd03c8c52b322cd9cad"
V709_RESULT="8cfde1b1a76c246ecdea0fe8e285fd6db9f6f765ef33058e82ae87fb850101eb"

def pinned(path,sha):
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=sha:
        raise ValueError(f"Digest mismatch: {path.name}")
    return raw

def catalogue(path,digest):
    raw=json.loads(pinned(path,digest))
    rows=raw["data"]
    if raw["status"]!="COMPLETE" or not 0<len(rows)<30000:
        raise ValueError("Incomplete Gaia query")
    if len({r["source_id"] for r in rows})!=len(rows):
        raise ValueError("Repeated Gaia source")
    keys=("ra","dec","pmra","pmdec","phot_g_mean_mag","ruwe")
    tracks=np.array([[r[k] if r[k] is not None else np.nan for k in keys] for r in rows])
    ra,dec=np.deg2rad(tracks[:,:2].T)
    positions=np.column_stack((np.cos(dec)*np.cos(ra),np.cos(dec)*np.sin(ra),np.sin(dec)))
    tree=cKDTree(positions)
    valid=np.isfinite(tracks).all(axis=1)&(tracks[:,4]>=14)&(tracks[:,4]<=20)&(tracks[:,5]<=1.4)
    threshold=2*np.sin(np.deg2rad(.7/3600)/2)
    selected=[]
    for i in np.flatnonzero(valid):
        neighbours=tree.query_ball_point(positions[i],threshold)
        if not any(j!=i and tracks[j,4]<=tracks[i,4]+2.5 for j in neighbours):
            selected.append(i)
    return [str(rows[i]["source_id"]) for i in selected],tracks[selected],len(rows)

def main(root,folder):
    protocol=json.loads(pinned(folder/"protocollo.json",PROTOCOL))
    old=root/"BKL046-F656N-30Dor-intervalli-profilo-v709"
    pinned(old/"verifica.py",V709_CODE)
    method=runpy.run_path(str(old/"verifica.py"))
    calibration=json.loads(pinned(old/"riscontro.json",V709_RESULT))
    profile=root/"BKL046-F656N-30Dor-profilo-stellare-v707/profili.py"
    pinned(profile,method["PINS"]["profili.py"])
    p=runpy.run_path(str(profile),init_globals=dict(np=np,fits=fits,WCS=WCS,Time=Time,
                                                   cKDTree=cKDTree,least_squares=least_squares))
    ns=p["namespace"]
    aper=ns(root/"BKL046-F656N-30Dor-apertura-frazionaria-v704/apertura.py",p["APERTURE"])
    vis=root/"BKL046-F656N-verifica-visite-30Dor-v702"
    ref=ns(vis/"verifica.py",aper["ANALYSIS"])
    selector=ns(vis/"seleziona.py",ref["SELECTION"])
    prior_ids,_=selector["catalogue"](vis/"gaia-mast-response.json")
    manifest=json.loads((folder/"ingressi.json").read_bytes())
    ids,tracks,catalogue_count=catalogue(folder/"gaia-response.json",manifest["gaiaSha256"])
    if set(ids)&set(prior_ids):
        raise ValueError("Calibration and verification share Gaia IDs")
    engine=ns(root/"BKL046-NGC1850-F656N-flussi-ripetuti-v699/misura-flussi.py",p["ENGINE"])
    pam=fits.getdata(engine["checked"](root/"BKL046-SPCC-NGC1850-fotometria-v669/UVIS2wfc3_map.fits",p["PAM"]))
    engine["photometry"]=p["aperture"](aper["photocall"](engine["photometry"]),aper["fractions"])
    all_ids=[i for pair in protocol["pairs"] for i in pair]
    if len(set(all_ids))!=4 or sorted(all_ids)!=sorted(row["root"] for row in manifest["files"]):
        raise ValueError("Unexpected exposure manifest")
    engine["FITS"]={row["root"]:(row["file"],row["sha256"]) for row in manifest["files"]}
    headers,photos={},{}
    for row in manifest["files"]:
        key=row["root"]
        if row["file"]!=f"{key}-flc.fits" or (folder/row["file"]).stat().st_size!=row["bytes"]:
            raise ValueError("Invalid FITS location or size")
        head=fits.getheader(folder/row["file"])
        if (head["ROOTNAME"].lower()!=key or int(head["PROPOSID"])!=protocol["program"]
                or head["FILTER"]!="F656N"):
            raise ValueError(f"Unexpected FITS metadata for {key}")
        headers[key]=dict(date=head["DATE-OBS"],time=head["TIME-OBS"],seconds=head["EXPTIME"])
        photos[key]=engine["load"](folder,key,ids,tracks,pam)[1]
    if len({row["date"] for row in headers.values()})!=4:
        raise ValueError("Visits are not disjoint by date")
    results,verification_ids=[],[]
    for left,right in protocol["pairs"]:
        a,b=photos[left],photos[right]
        common=a.keys()&b.keys()
        result=dict(exposures=[left,right],common=len(common))
        by_block=[0,0,0]
        for sid in common:
            if all("stamp" in cat[sid][3] for cat in (a,b)):
                by_block[p["split"](b[sid][3]["xy"])]+=1
        result["sourcesBeforeProfileByBlock"]=by_block
        try:
            rows,counts=method["residuals"](a,b,p)
        except ValueError as exc:
            if str(exc) not in ("Insufficient profile-training support","Insufficient zero-point or residual support"):
                raise
            result.update(status="insufficient_support",reason=str(exc))
            verification_ids.append(set())
        else:
            result.update(status="evaluated",counts=counts,models=method["evaluate"](rows,calibration["parameters"]))
            verification_ids.append(set(rows))
        results.append(result)
    print(json.dumps(dict(schema=protocol["schema"],protocolSha256=PROTOCOL,calibrationSha256=V709_RESULT,
                          gaiaSources=catalogue_count,gaiaEligible=len(ids),sharedGaiaWith30Dor=0,
                          headers=headers,results=results,sharedVerificationStars=len(verification_ids[0]&verification_ids[1]),
                          scientificClosures=0),indent=2,allow_nan=False))

if __name__=="__main__":
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    main(Path(sys.argv[1]),Path(__file__).parent)