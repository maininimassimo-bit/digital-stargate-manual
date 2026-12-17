"""Replay fixed v707 estimators on four previously reserved 30 Dor exposures."""
import json
from pathlib import Path
import runpy
import sys
import warnings

sys.path.insert(0, sys.argv[2])
from astropy import __version__ as astropy_version
from astropy.io import fits
from astropy.time import Time
from astropy.wcs import FITSFixedWarning, WCS
import numpy as np
import scipy
from scipy.optimize import least_squares
from scipy.spatial import cKDTree

PROFILE = "5add902b24675ee4077a90ba379e4436c70b2df4be1fc136f5f0a01f490e9659"
PROTOCOL = "9569f46c4f6ca9939f87819694738f62985ebf90f45f564265162cfd8c48ea2a"

def compare(left, right, functions):
    modes = ("aperture", *functions["MODELS"])
    split = functions["split"]
    ids = sorted(sid for sid in left.keys() & right.keys()
                 if all("stamp" in cat[sid][3] for cat in (left, right)))
    profile_ids = [sid for sid in ids if split(right[sid][3]["xy"]) == 1
                   and all(cat[sid][3]["rate"]/np.sqrt(cat[sid][3]["variance"]) >= 20
                           for cat in (left, right))]
    if len(profile_ids) < 20:
        return {"status": "insufficient_profile_training", "profileTraining": len(profile_ids)}, set()
    fits_by_frame = [{m: functions["shape"]([cat[sid][3]["stamp"] for sid in profile_ids], m)
                      for m in modes[1:]} for cat in (left, right)]
    train, test = {}, {}
    for sid in ids:
        bucket = split(right[sid][3]["xy"])
        if bucket == 1:
            continue
        records = []
        for cat, profile in zip((left, right), fits_by_frame, strict=True):
            obj = cat[sid][3]
            records.append(dict(aperture=obj["fractional"], **{
                m: functions["measure"](obj["stamp"], profile[m], m) for m in modes[1:]
            }))
        if not all(item for record in records for item in record.values()):
            continue
        target = train if bucket == 0 else test
        target[sid] = {}
        for m in modes:
            a, b = [record[m] for record in records]
            target[sid][m] = (float(np.log(a["rate"]/b["rate"])),
                             float(np.sqrt(a["variance"]/a["rate"]**2+b["variance"]/b["rate"]**2)))
    result = dict(profileTraining=len(profile_ids), estimation=len(train), verification=len(test))
    if min(len(train), len(test)) < 20:
        return dict(status="insufficient_matched_support", **result), set(test)
    result["fits"] = [{m: p.tolist() for m, p in profile.items()} for profile in fits_by_frame]
    result["models"] = {
        m: functions["metrics"]([row[m] for row in train.values()],
                               [row[m] for row in test.values()]) for m in modes
    }
    return dict(status="evaluated", **result), set(test)

def main(root, folder):
    from hashlib import sha256
    profile_path = root/"BKL046-F656N-30Dor-profilo-stellare-v707/profili.py"
    if sha256(profile_path.read_bytes()).hexdigest() != PROFILE:
        raise ValueError("Unexpected v707 implementation")
    shared = dict(np=np, fits=fits, WCS=WCS, Time=Time, cKDTree=cKDTree,
                  least_squares=least_squares)
    profile = runpy.run_path(str(profile_path), init_globals=shared)
    pin, namespace = profile["pinned"], profile["namespace"]
    frozen = json.loads(pin(folder/"protocollo.json", PROTOCOL))
    rows = json.loads((folder/"ingressi.json").read_bytes())
    all_ids = [i for pair in frozen["pairs"] for i in pair]
    if sorted(row["root"] for row in rows) != sorted(all_ids) or len(set(all_ids)) != 4:
        raise ValueError("Unexpected exposure manifest")
    previous = root/"BKL046-F656N-verifica-visite-30Dor-v702"
    base = namespace(root/"BKL046-F656N-30Dor-apertura-frazionaria-v704/apertura.py", profile["APERTURE"])
    prev = json.loads(pin(previous/"ingressi.json",base["MANIFEST"]))
    if set(all_ids) & {r["root"] for r in prev}:
        raise ValueError("Verification exposure overlaps v707")
    verify = namespace(previous/"verifica.py",base["ANALYSIS"])
    select = namespace(previous/"seleziona.py",verify["SELECTION"])
    ids, tracks = select["catalogue"](previous/"gaia-mast-response.json")
    engine = namespace(root/"BKL046-NGC1850-F656N-flussi-ripetuti-v699/misura-flussi.py",profile["ENGINE"])
    pam = fits.getdata(engine["checked"](root/"BKL046-SPCC-NGC1850-fotometria-v669/UVIS2wfc3_map.fits",profile["PAM"]))
    engine["FITS"] = {r["root"]: (r["file"], r["sha256"]) for r in rows}
    engine["photometry"] = profile["aperture"](base["photocall"](engine["photometry"]), base["fractions"])
    photos, headers = {}, {}
    for row in rows:
        key = row["root"]
        if row["file"] != f"{key}-flc.fits" or (folder/row["file"]).stat().st_size != row["bytes"]:
            raise ValueError(f"Unexpected FITS location or size for {key}")
        head = fits.getheader(folder/row["file"])
        if (head["ROOTNAME"].lower() != key or int(head["PROPOSID"]) != frozen["program"]
                or head["DATE-OBS"] != frozen["date"] or head["FILTER"] != "F656N"):
            raise ValueError(f"Unexpected FITS metadata for {key}")
        headers[key] = dict(time=head["TIME-OBS"], seconds=head["EXPTIME"])
        photos[key] = engine["load"](folder,key,ids,tracks,pam)[1]
    results, stars = [], []
    for left,right in frozen["pairs"]:
        result, selected = compare(photos[left],photos[right],profile)
        results.append(dict(exposures=[left,right],**result))
        stars.append(selected)
    directional = {
        m: all(r["status"]=="evaluated" and r["models"][m]["p90AbsLogFlux"] < r["models"]["aperture"]["p90AbsLogFlux"]
               for r in results) for m in profile["MODELS"]
    }
    print(json.dumps(dict(schema=frozen["schema"], protocolSha256=PROTOCOL, profileSha256=PROFILE,
                          runtime=dict(python=sys.version.split()[0],numpy=np.__version__,scipy=scipy.__version__,
                                       astropy=astropy_version), headers=headers,results=results,
                          sharedVerificationStars=len(stars[0]&stars[1]), lowerP90InBothPairs=directional,
                          scientificClosures=0),indent=2,allow_nan=False))

if __name__ == "__main__":
    warnings.filterwarnings("ignore", category=FITSFixedWarning)
    main(Path(sys.argv[1]),Path(__file__).parent)