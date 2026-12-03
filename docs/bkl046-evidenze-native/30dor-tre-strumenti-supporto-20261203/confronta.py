from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import sys


def pinned(path, expected):
    value = path.read_bytes()
    if sha256(value).hexdigest() != expected:
        raise ValueError(f"Different source {path.name}")
    return value


def main():
    directory, runtime, support, archive = map(Path, sys.argv[1:])
    sys.path.append(str(support))
    work = archive / "BKL046-30Dor-WFPC2-FITS-20261203"
    pc = work / "copertura.py"
    source = pinned(pc, "a0470962e1616767530d61e43911bf5f664dd815904d4fb7121207df9a5ba6a2").decode("utf-8")
    front, stop, _ = source.partition("    reports=[]")
    if not stop:
        raise ValueError("WFPC2 loader boundary absent")
    front = front.replace("plane = np.arange(-high, high+step/2, step)", "plane = np.arange(-16, 16+step/2, step)")
    front = front.replace("use = radius <= high", "use = np.ones(radius.shape, dtype=bool)")
    front = front.replace("(high+2)*u.arcsec", "24*u.arcsec")
    ns = {"__file__":str(pc)}
    exec(compile(front+"    return values, grids, x, y, radius\n",str(pc),"exec"), ns)
    args = sys.argv
    try:
        sys.argv = [str(pc),str(work),str(runtime),str(support),str(archive)]
        wfpc, pc_grids, wx, wy, _ = ns["main"]()
        fixed = archive / "BKL046-30Dor-coppie-hst-fisse-20261203" / "verifica.py"
        raw = pinned(fixed, "2a7048aa13e4a92d270b527920304da70667afb36826dec924aa57af88fc097d").decode()
        head, stop, _ = raw.partition("\nrows=[]")
        if not stop:
            raise ValueError("Fixed-pair loader boundary absent")
        muse = archive / "BKL046-30Dor-MUSE-cubo-ESO-20261203"
        proto = archive / "BKL046-30Dor-aperture-diffuse-HST-DeMCELS-20261203"
        hst = archive / "BKL046-F656N-30Dor-visite-riservate-v708"
        decam = archive / "BKL046-30Dor-DeMCELS-candidato-fondo-20261203"
        gaia = archive / "BKL046-F656N-verifica-visite-30Dor-v702" / "gaia-mast-response.json"
        sys.argv = [str(fixed),str(runtime),str(proto),str(muse),str(hst),str(decam),str(gaia),str(directory/"unused.json")]
        frozen = {"__file__":str(fixed)}
        exec(compile(head,str(fixed),"exec"),frozen)
    finally:
        sys.argv = args
    np,rad,smooth,clear=(frozen[k] for k in ("np","rad","smooth","clear"))
    resolution = frozen["s"]["scope"]
    if not (np.array_equal(wx,resolution["xx"].ravel()) and np.array_equal(wy,resolution["yy"].ravel())):
        raise ValueError("Different resampling grids")
    for i, (sky, mask) in enumerate(pc_grids):
        if not np.all(sky.separation(resolution["sky"][i]).arcsec < 1e-8) or not np.array_equal(mask,clear[i].ravel()):
            raise ValueError("Different stellar masks or sky coordinates")
    prior = json.loads((work/"copertura-fits.json").read_bytes())["rows"]
    p = resolution["p"]
    reports = []
    for i, patch in enumerate(frozen["s"]["scope0"]["patches"]):
        pc_names = tuple(wfpc)
        tiles = tuple(frozen["tiles"])
        maps = {key:val[i].reshape(rad.shape) for key,val in
                {**wfpc,**frozen["tiles"],**frozen["flux"]}.items()}
        if len(maps)!=12:
            raise ValueError("Unexpected number of images")
        for width in resolution["widths"]:
            workmaps = {k:smooth(v,clear[i]&np.isfinite(v),width) for k,v in maps.items()}
            pc_mask = np.logical_and.reduce([np.isfinite(workmaps[k]) for k in pc_names])
            de_mask = np.logical_and.reduce([np.isfinite(workmaps[k]) for k in tiles])
            for radius in p["radiiArcsec"]:
                signal,ring = rad<=radius,(rad>=p["skyAnnulusArcsec"][0])&(rad<=p["skyAnnulusArcsec"][1])
                def fraction(mask):
                    return [float((mask&region).sum()/region.sum()) for region in (signal,ring)]
                pc_fraction = fraction(pc_mask)
                if width==0:
                    old = next(row for row in prior if row["pixel"]==patch["musePixel"] and row["radius"]==radius)
                    if pc_fraction != [old["signalFraction"],old["annulusFraction"]]:
                        raise ValueError("Original WFPC2 aperture result not reproduced")
                base = pc_mask & de_mask
                item = dict(pixel=patch["musePixel"],radius=radius,nominalSmoothing=width,wfpcOnly=pc_fraction,
                            wfpcAndDeMCELS=fraction(base),fullyMatched=[])
                for a,b in product(frozen["first"],frozen["second"]):
                    limited = base & np.isfinite(workmaps[a]) & np.isfinite(workmaps[b])
                    support_fractions = fraction(limited)
                    row = dict(wfc3=[a,b],support=support_fractions,
                               passes=min(support_fractions)>=p["minimumCommonFraction"])
                    if row["passes"]:
                        use_signal,use_ring=signal&limited,ring&limited
                        row["contrasts"] = {name:float(np.mean(workmaps[name][use_signal])-
                                            np.median(workmaps[name][use_ring])) for name in (*pc_names,*tiles,a,b)}
                    item["fullyMatched"].append(row)
                reports.append(item)
    result = dict(schema="BKL046_30DOR_WFPC2_WFC3_DEMCELS_COMMON_SUPPORT_V1",
                  minSupport=p["minimumCommonFraction"],previousWFPC2AtZeroReproduced=True,
                  previousWFC3CoverageReproduced=True,psfMatchingPerformed=False,nativeExecutions=0,reports=reports)
    with (directory/"confronto.json").open("x",encoding="utf-8",newline="\n") as out:
        json.dump(result,out,indent=2,allow_nan=False)
        out.write("\n")
    for width in resolution["widths"]:
        chosen = [r for r in reports if r["nominalSmoothing"]==width]
        good = [(r["pixel"],r["radius"],c) for r in chosen for c in r["fullyMatched"] if c["passes"]]
        best = max(min(c["support"]) for r in chosen for c in r["fullyMatched"])
        print(width, "matched",len(good),"best",best,good[:1])


if __name__ == "__main__":
    main()
