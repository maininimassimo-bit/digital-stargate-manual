"""Run the frozen WFC3 photometry on the completed UVIS2 census."""
import ast
import hashlib
from itertools import combinations
import json
from pathlib import Path
import runpy
import sys
import warnings

HERE = Path(__file__).parent
ROOT = HERE.parent
CENSUS = ROOT / "BKL046-F656N-SN1987A-UVIS2-censimento-completo-20261205"
WCS_CHECK = ROOT / "BKL046-F656N-SN1987A-UVIS2-astrometria-Gaia-20261205" / "riscontro-deboli.json"
GAIA = ROOT / "BKL046-F656N-SN1987A-parallelo-20261205" / "gaia-response.json"
BASE_METHOD = ROOT / "BKL046-F656N-NGC6440-intervalli-profilo-v710" / "verifica.py"
ENGINE = ROOT / "BKL046-NGC1850-F656N-flussi-ripetuti-v699" / "misura-flussi.py"
CALIBRATION = ROOT / "BKL046-F656N-30Dor-intervalli-profilo-v709"
PINS = {
    "protocol": "61cfd4ca395542f6f3e670a64b61b0972b8ee592bd29ea65c0866907b0a751d9",
    "inputs": "742225e0ab15abd2946007790b4c54df7f7c498a4bbe8634f7897e94e7ea1496",
    "astrometry": "ae55fdbdd092e0b136c2d99e3ed54d589c3146f84b6669f12a18831473a9e5a3",
    "gaia": "631a1e1f9bd6a017e7682883be38f85c881a29b4c86123bf1196003c5fc69f63",
    "base": "2af43348cecc078b1badbf2161b20a1f8826ae0a8699802b48672c22fd286206",
    "engine": "bd7d62f868ae30fe90f17fa3df8c9595c8a013958a25c49dd3370d6a8abaad50",
}


def pinned(path, digest):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f"Pin differs: {path.name}")
    return data


def append_positions(engine, shifts):
    code = pinned(ENGINE,PINS["engine"]).decode()
    func, = (n for n in ast.parse(code).body if isinstance(n,ast.FunctionDef) and n.name == "load")
    source = ast.get_source_segment(code,func)
    anchor = "        xy=wcs.all_world2pix(positions,0,quiet=True)"
    if source.count(anchor) != 1:
        raise ValueError("Unexpected WCS loader structure")
    source = source.replace(anchor,anchor+"\n        xy += validated_shifts.get(label,[0.0,0.0])",1)
    g = engine["load"].__globals__
    g["validated_shifts"] = shifts
    exec(compile(source,str(ENGINE),"exec"),g)
    engine["load"] = g["load"]


def main():
    astropy, scipy, output = sys.argv[1:]
    sys.path.insert(0,scipy)
    sys.argv = [str(BASE_METHOD),str(ROOT),astropy]
    pinned(BASE_METHOD,PINS["base"])
    base = runpy.run_path(str(BASE_METHOD))
    fits, Time, WCS, np = (base[k] for k in ("fits","Time","WCS","np"))
    warnings.filterwarnings("ignore",category=base["FITSFixedWarning"])
    plan = json.loads(pinned(CENSUS/"protocollo.json",PINS["protocol"]))
    manifest = json.loads(pinned(CENSUS/"ingressi.json",PINS["inputs"]))
    visual = json.loads(pinned(WCS_CHECK,PINS["astrometry"]))
    by_root = {item["root"]:item for item in visual["results"]}
    chosen = [item["root"] for item in plan["observations"]]
    if manifest["selectionSha256"] != PINS["protocol"] or [r["root"] for r in manifest["files"]] != chosen \
            or set(by_root) != set(chosen) or visual["pins"]["inputs"] != PINS["inputs"]:
        raise ValueError("Astrometry does not bind to the frozen census")
    if any(v["decision"] not in ("retain_wcs","frozen_translation_confirmed") for v in by_root.values()):
        raise ValueError("Unsupported astrometric decision")
    shifts = {k:v["displacementXY"] for k,v in by_root.items() if v["decision"] == "frozen_translation_confirmed"}
    if set(shifts) != {"icd602d1q","icd602doq"}:
        raise ValueError("Verified translation scope differs")

    pinned(CALIBRATION/"verifica.py",base["V709_CODE"])
    method = runpy.run_path(str(CALIBRATION/"verifica.py"))
    calibration = json.loads(pinned(CALIBRATION/"riscontro.json",base["V709_RESULT"]))
    profile = ROOT/"BKL046-F656N-30Dor-profilo-stellare-v707/profili.py"
    pinned(profile,method["PINS"]["profili.py"])
    p = runpy.run_path(str(profile),init_globals=dict(np=np,fits=fits,WCS=WCS,Time=Time,
                      cKDTree=base["cKDTree"],least_squares=base["least_squares"]))
    ns = p["namespace"]
    aper = ns(ROOT/"BKL046-F656N-30Dor-apertura-frazionaria-v704/apertura.py",p["APERTURE"])
    vis = ROOT/"BKL046-F656N-verifica-visite-30Dor-v702"
    ref = ns(vis/"verifica.py",aper["ANALYSIS"])
    selector = ns(vis/"seleziona.py",ref["SELECTION"])
    prior_ids,_ = selector["catalogue"](vis/"gaia-mast-response.json")
    ids,tracks,catalogue_count = base["catalogue"](GAIA,PINS["gaia"])
    if set(ids) & set(prior_ids):
        raise ValueError("Calibration and verification share Gaia IDs")
    engine = ns(ENGINE,p["ENGINE"])
    pam = fits.getdata(engine["checked"](ROOT/"BKL046-SPCC-NGC1850-fotometria-v669/UVIS2wfc3_map.fits",p["PAM"]))
    engine["photometry"] = p["aperture"](aper["photocall"](engine["photometry"]),aper["fractions"])
    append_positions(engine,shifts)
    engine["FITS"] = {r["root"]:(f'{r["folder"]}/{r["root"]}-flc.fits',r["sha256"]) for r in manifest["files"]}
    dates,photos = {},{}
    for r in manifest["files"]:
        key = r["root"]
        path = ROOT/engine["FITS"][key][0]
        if path.stat().st_size != r["bytes"]:
            raise ValueError(f"Length differs: {key}")
        head = fits.getheader(path)
        if head["ROOTNAME"].lower() != key or int(head["PROPOSID"]) != plan["program"] or head["FILTER"] != "F656N":
            raise ValueError(f"Unexpected exposure identity: {key}")
        dates[key] = head["DATE-OBS"]
        photos[key] = engine["load"](ROOT,key,ids,tracks,pam)[1]
        print(key,len(photos[key]),flush=True)

    results = []
    for left,right in combinations(chosen,2):
        a,b = photos[left],photos[right]
        common = a.keys() & b.keys()
        stamped = sorted(sid for sid in common if all("stamp" in cat[sid][3] for cat in (a,b)))
        blocks = {sid:p["split"](b[sid][3]["xy"]) for sid in stamped}
        counts = [sum(block==index for block in blocks.values()) for index in (0,1,2)]
        training = sum(blocks[sid]==1 and all(cat[sid][3]["rate"]/np.sqrt(cat[sid][3]["variance"]) >= 20
                                             for cat in (a,b)) for sid in stamped)
        row = dict(exposures=[left,right],dates=[dates[left],dates[right]],common=len(common),
                   sourcesBeforeProfileByBlock=counts,profileTrainingSNR20=training)
        if dates[left] == dates[right]:
            row["status"] = "excluded_same_utc_date"
        elif training < 20:
            row["status"] = "insufficient_profile_training"
        elif min(counts[0],counts[2]) < 20:
            row["status"] = "insufficient_zero_point_or_validation_upper_bound"
        else:
            try:
                values, fit_counts = method["residuals"](a,b,p)
            except ValueError as exc:
                if str(exc) != "Insufficient zero-point or residual support":
                    raise
                row["status"] = "insufficient_zero_point_or_validation_after_fit"
            else:
                row.update(status="evaluated_exploratory", counts=fit_counts,
                           models=method["evaluate"](values,calibration["parameters"]))
        results.append(row)

    with Path(output).open("x",encoding="utf-8",newline="\n") as out:
        json.dump(dict(schema="BKL046_SN1987A_F656N_UVIS2_FIXED_PUBLIC_PHOTOMETRY_V1",pins=PINS,
                       appliedTranslationsXY=shifts,gaiaSources=catalogue_count,gaiaEligible=len(ids),
                       sameFieldPairsOutsideOriginalProtocol=True,frozenPhotometryRules=True,
                       calibrationSha256=base["V709_RESULT"],results=results,scientificClosures=0),
                  out,indent=2,sort_keys=True,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    main()