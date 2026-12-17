"""Apply the DeMCELS continuum equation to the fixed N11 stellar cohort."""
import argparse
import ast
from hashlib import sha256
import json
from pathlib import Path
import statistics

from astropy.coordinates import SkyCoord
from astropy.wcs.utils import proj_plane_pixel_scales
import numpy as np


def pinned(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"{path.name}: source digest differs")
    return raw


def load(path, digest):
    return json.loads(pinned(path, digest))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    base = args.archive
    old = base / "BKL046-30Dor-DeMCELS-formula-residui-stellari-20261205"
    signed = base / "BKL046-N11-DeMCELS-residui-gaia-flusso-20261205"
    raw = base / "BKL046-N11-DeMCELS-trasferimento-20261203"
    narrow = base / "BKL046-N11-DeMCELS-formula-continuo-20261203"
    pins = dict(
        representativeMethods="c9df9dfde9846a74e0041c05cacd07fcde763254583715026bc05b4d1bdc6560",
        amplitude="36e13e46e69073ea1d4e419bee03bbcd7c451d694b16f7beb2b70fb99fe610b3",
        signed="0059f47fdfcebcdec63cf5df1227c5cece47a047759d5a498ffb833ed967133a",
        images="3961adb4f36fed41bcee6328b2e2eaafa1c44d5ba02f460bad2393cef19c0531",
        n673="dad3ede5a795e791a72a43d9a79f65f9c61410d834f332249353a38a5502263c",
        gaia="65572322909103b63d28d3cfd90e1af1760112a7ef29be948d3b4e3f4f651ea7",
    )
    verified = pinned(old/"verifica.py", pins["representativeMethods"])
    model = pinned(base/"BKL046-30Dor-residui-stellari-firmati-20261204"/"verifica.py",pins["amplitude"])
    module = {}
    exec(compile(verified, "<30-Doradus-verified-method>", "exec"), module)
    fit = [n for n in ast.parse(model).body if isinstance(n, ast.FunctionDef) and n.name == "amplitude"]
    if len(fit) != 1:
        raise ValueError("Missing stellar amplitude method")
    exec(compile(ast.Module(body=fit, type_ignores=[]), "<frozen-amplitude>", "exec"), module)
    n11 = load(signed/"riscontro.json",pins["signed"])["signedMeasurements"]
    raw_manifest = load(raw/"acquisizione.json", pins["images"])
    sii_manifest = load(narrow/"sii-acquisizione.json", pins["n673"])
    gaia = load(raw/"gaia.json", pins["gaia"])
    measured = []
    combinations = [(r, s) for r in ("r.t008","r.t060") for s in ("simple","N673.t060","N673.t800")]
    for field,tile in sorted({(x["field"],x["tile"]) for x in n11}):
        rows = [x for x in n11 if (x["field"],x["tile"]) == (field,tile)]
        asset = gaia[field]
        stars = {str(r["source_id"]): r for r in load(raw/asset["file"],asset["sha256"])["data"]}
        targets = [stars[row["gaiaId"]] for row in rows]
        sky = SkyCoord([s["ra"] for s in targets], [s["dec"] for s in targets], unit="deg")
        entries = [(r["kind"],raw,dict(r,name=r["filename"])) for r in raw_manifest if (r["field"],r["tile"]) == (field,tile)]
        entries += [(r["exposure"],narrow,r) for r in sii_manifest if (r["field"],r["tile"]) == (field,tile)]
        data,wcs = module["load_products"](entries)
        modes = {"ha_sub_r","N662.t030","r.t008","r.t060","N673.t060","N673.t800"}
        if set(data) != modes or len(entries) != len(modes):
            raise ValueError("Unexpected band inventory")
        x,y = wcs["ha_sub_r"].world_to_pixel(sky)
        for key in sorted(modes-{"ha_sub_r"}):
            bx,by = wcs[key].world_to_pixel(sky)
            if np.max(np.hypot(x-bx,y-by)) >= 0.001:
                raise ValueError("Band mismatch on stellar pixel grid")
        scale = float(np.sqrt(np.prod(proj_plane_pixel_scales(wcs["ha_sub_r"])))) * 3600
        valid = np.logical_and.reduce([np.isfinite(data[key]) for key in sorted(modes)])
        ha = data["N662.t030"]
        variants = {"published": np.where(valid,data["ha_sub_r"],np.nan)}
        for red,sii in combinations:
            rr = data[red]
            continuum = rr if sii == "simple" else (1480*rr-160*ha-100*data[sii])/1220
            variants[f"{red}/{sii}"] = np.where(valid,ha-continuum,np.nan)
        for index,row in enumerate(rows):
            values = {k:module["amplitude"](a,(x[index],y[index]),scale,row["n662FwhmArcsec"],np)
                      for k,a in variants.items()}
            if any(v is None or not np.isfinite(v) for v in values.values()):
                raise ValueError("Frozen cohort fit escaped its common mask")
            if abs(values["published"]-row["signedDn"]) > 1e-8:
                raise ValueError("Published N11 amplitude differs")
            measured.append(dict(field=field,tile=tile,gaiaId=row["gaiaId"],amplitudesDn=values))
    ids = {x["gaiaId"] for x in measured}
    if (len(measured),len(ids)) != (8,5):
        raise ValueError("Unexpected cohort size")
    summary = {}
    for red,sii in combinations:
        name = f"{red}/{sii}"
        errors = {identity: [] for identity in ids}
        sign_count = 0
        for row in measured:
            values = row["amplitudesDn"]
            errors[row["gaiaId"]].append(abs(values[name]-values["published"]))
            sign_count += int(np.sign(values[name]) == np.sign(values["published"]))
        summary[name] = dict(signAgreement=sign_count,
                             equalStarMedianAbsoluteErrorDn=statistics.median(statistics.median(v) for v in errors.values()))
    report = dict(schema="BKL046_N11_DEMCELS_CONTINUUM_FORMULA_STELLAR_RESIDUALS_V1",
                  measuredStellarTilePairs=len(measured),distinctStars=len(ids),sources=pins,
                  sameCommonFiniteSupport=True,summary=summary,rows=measured,
                  lineProductPsfQualified=False,scientificClosuresAdded=0)
    payload = json.dumps(report,indent=2,allow_nan=False)+"\n"
    with args.output.open("x",encoding="utf-8",newline="\n") as out:
        out.write(payload)


if __name__ == "__main__":
    main()
