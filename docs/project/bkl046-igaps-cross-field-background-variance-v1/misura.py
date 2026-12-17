from hashlib import sha256
import json
from pathlib import Path
import sys

PARENT = "144fd2e87075904dd07cbaa2fbd4c301d2b0c2b575d995204343c26cc7503172"
SCORER = "5d33a02922c273c07931acc0d82e950787cf24c9dd7c90a89744c6ce51982045"
ROOT = Path("O:/")
PREVIOUS = ROOT / "BKL046-IC1805-IGAPS-rumore-pose-appaiate-v1"
TRANSFER = ROOT / "BKL046-IC1805-IGAPS-varianza-indipendente-v1"
EXTRA = ROOT / "BKL046-IC1805-IGAPS-campi-riservati-v1"
EXTRA_SHA = "e7beee0580fefd2e2c2099cf53c2959c062b71f2eb8efc53c7c05f8f81fccf1d"
FIELDS = [
    ("0834-2003", 373926, 373929, 0, 1),
    ("0834-2013", 1027135, 1027138, 0, 1),
    ("0857-2003", 374622, 374625, 2, 2),
    ("0872-2003", 375000, 375003, 2, 2),
]
PADDING = .05


def reuse(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"Module hash differs: {path}")
    scope = {"__name__": "pinned_analysis"}
    exec(compile(raw,str(path),"exec"),scope)
    return scope


def overlaps(ra, dec, boxes):
    return any(ra+PADDING >= a and ra-PADDING <= b and
               dec+PADDING >= c and dec-PADDING <= d for a,b,c,d in boxes)


def main():
    m = reuse(PREVIOUS/"misura.py", PARENT)
    q = reuse(TRANSFER/"misura.py", SCORER)
    out = Path(sys.argv[1])
    seal = m["seal"]
    # Resolve the offset run by its pinned survey field, which is unique.
    bases = m["BASES"]+[EXTRA]
    digests = m["PINS"][:2]+[EXTRA_SHA]
    rows = [json.loads(m["checked"](b/"acquisizione.json",d).read_bytes())
            for b,d in zip(bases,digests,strict=True)]
    offset, = {r["run"] for r in rows[0] if r["field"]=="0842o_nov2013" and r["band"]=="r_i"}
    fields = FIELDS+[("0842-2013", 1027162, offset, 2, 0)]
    maps = json.loads(m["checked"](m["MAP"]/"acquisizione-confmap.json",m["PINS"][2]).read_bytes())
    seal(out/"protocollo-finale.json",dict(schema="BKL046_IGAPS_FIELD_TRANSFER_V1",
        axis="NOISE_FLUX/3", pinnedModules=[PARENT,SCORER], frameInventoryDigests=digests,
        confidenceInventoryDigest=m["PINS"][2], fields=fields,
        masking="Uniform no-catalog selection in every field. Applies fixed detector QC, plane removal, and 15 robust sigma rejection to both images. Residual sources can remain.",
        spatialGuard="Reject target centers inside either source pointing CCD receipt rectangle padded by 0.05 degrees on each axis.",
        comparisons="Train all three predictors on 0834 of matching survey year only. Nights differ for some fields. Compare target-local band holdout with the same 512 pixel bands and adjacent band exclusion.",
        scoring="Median absolute relative error, median ratio, within factor two. Target-local and transferred results scored on identical target tiles."))
    results = {}
    empty_catalog = [m["np"].array([],dtype=float)]*5
    for field, r, s, u, v in fields:
        left = [row for row in rows[u] if row["run"]==r and row["band"]=="r_i"]
        right = [row for row in rows[v] if row["run"]==s and row["band"]=="r_i"]
        if not left or not right:
            raise ValueError(f"Missing exposure pair for {field}")
        others = [m["load"](bases[v],row,maps) for row in right]
        records, counts = [], {}
        for row in left:
            frame = m["load"](bases[u],row,maps)
            count, tiles = m["paired_tiles"](frame,others,empty_catalog)
            counts[row["ccd"]] = dict(count)
            for tile in tiles:
                sky = frame["wcs"].pixel_to_world(*tile["center"]).icrs
                tile["sky"] = [float(sky.ra.deg),float(sky.dec.deg)]
                records.append(tile)
        results[field] = dict(tiles=records, selection=counts, boxes=[r["bbox"] for r in left+right])
    summary, detail = [],[]
    for field in ("0857-2003","0872-2003","0842-2013"):
        ref = results["0834-"+field.split("-")[1]]
        target = results[field]["tiles"]
        disjoint = [t for t in target if not overlaps(*t["sky"],ref["boxes"])]
        eligible = [t for t in disjoint if sum(abs(v["center"][1]//512-t["center"][1]//512)>1
                                               for v in disjoint)>=8]
        for side in m["SIZES"]:
            score_rows = []
            global_fit = q["models"]([t["apertures"][side] for t in ref["tiles"]])
            for t in eligible:
                local = q["models"]([v["apertures"][side] for v in disjoint
                                     if abs(v["center"][1]//512-t["center"][1]//512)>1])
                pred = {f"source-{k}":v for k,v in global_fit.items()}
                pred.update({f"local-{k}":v for k,v in local.items()})
                score_rows.append(dict(ccd=t["ccd"],center=t["center"],sky=t["sky"],
                    prediction=pred,truth=t["apertures"][side]["difference"]))
            summary.append(dict(field=field,side=side,sourceCount=len(ref["tiles"]),
                regionalCount=len(target),disjointCount=len(disjoint),evaluated=len(eligible),
                scores=q["evaluate"](score_rows) if score_rows else {}))
            detail.append(dict(field=field,side=side,rows=score_rows))
    seal(out/"riscontro.json",dict(fieldMeasurements=results,validation=detail))
    seal(out/"riepilogo.json",dict(rows=summary,scientificClosure=False))


if __name__ == "__main__":
    main()
