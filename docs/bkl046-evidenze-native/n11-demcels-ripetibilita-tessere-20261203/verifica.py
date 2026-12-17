from hashlib import sha256
import json
from pathlib import Path
import sys


def main():
    directory, runtime, support, archive = map(Path, sys.argv[1:])
    loader = archive / "BKL046-N11-DeMCELS-sensibilita-PSF-20261203" / "verifica.py"
    source = loader.read_bytes()
    if sha256(source).hexdigest() != "20385a0513c0246d25161b143a8609ee3c629cf339804cde3926fdcca1b03458":
        raise ValueError("Frozen N11 comparison loader changed")
    front, boundary, _ = source.decode().partition("    observations = []")
    if not boundary:
        raise ValueError("Cannot locate the verified data-loader boundary")
    namespace = {"__file__": str(loader)}
    args = sys.argv
    try:
        sys.argv = [str(loader), str(directory), str(runtime), str(support), str(archive)]
        exec(compile(front + "    return locals()\n", str(loader), "exec"), namespace)
        inputs = namespace["main"]()
    finally:
        sys.argv = args

    np = inputs["np"]
    radius, ring, x, y = (inputs[name] for name in ("radius", "ring", "x", "y"))
    quadrant = (x >= 0).astype(int) + 2 * (y >= 0).astype(int)
    reference = {(row["field"],row["tile"],row["radius"]):row for row in inputs["reference"]["rows"]}
    choices = {"N11B": ("LMC_c01_T11", "LMC_c01_T12"), "N11E": ("LMC_c01_T11", "LMC_c01_T16")}
    observations = []
    for field, tile_names in choices.items():
        tile_inputs = [{name:inputs["sample"](entry) for name,entry in inputs["modes"][field,tile].items()}
                       for tile in tile_names]
        clear = inputs["grids"][field][1]
        masks = [clear & np.logical_and.reduce([np.isfinite(image) for image in tile.values()]) for tile in tile_inputs]
        common = masks[0] & masks[1]
        products = []
        for tile in tile_inputs:
            ha = tile["N662.t030"]
            planes = {"published":tile["ha_sub_r"], "N662":ha}
            for broad in ("r.t008","r.t060"):
                for narrow in ("N673.t060","N673.t800"):
                    planes[broad + "_" + narrow] = ha - (1480*tile[broad] - 160*ha - 100*tile[narrow]) / 1220
            products.append(planes)

        for rad in (3,5):
            aperture = radius <= rad
            selection = {"full":(aperture & common,ring & common)}
            for q in range(4):
                selection["omitQuadrant"+str(q)] = (aperture & common & (quadrant!=q),ring & common & (quadrant!=q))
            def contrast(v, on, off):
                return float(np.mean(v[on]) - np.median(v[off]))
            for i,tile in enumerate(tile_names):
                prior = reference[field,tile,rad]
                measured = contrast(products[i]["published"], aperture & masks[i], ring & masks[i])
                if not np.isclose(measured, prior["published"], rtol=0., atol=1e-10):
                    raise ValueError("Published tile baseline differs")
                if not np.array_equal(masks[i] & (aperture | ring), common & (aperture | ring)):
                    raise ValueError("Common aperture comparison loses earlier support")
                for mode in products[i]:
                    if mode.startswith("r.t"):
                        broad, sulfur = mode.split("_")
                        expected = prior["models"][broad]["contrast"]["publishedEquation6_"+sulfur]
                        if not np.isclose(contrast(products[i][mode],*selection["full"]),expected,rtol=0.,atol=1e-10):
                            raise ValueError("Published formula baseline differs")
            for label,(on,off) in selection.items():
                if min(on.sum(),off.sum()) < 50:
                    raise ValueError("Insufficient common points")
                modes = {}
                for name in products[0]:
                    a,b = (tile[name] for tile in products)
                    left,right = [contrast(image,on,off) for image in (a,b)]
                    residual = a-b
                    modes[name] = dict(tileContrast=[left,right], tileDifference=left-right,
                                      sameSign=bool(np.sign(left)==np.sign(right)),
                                      contrastOfDifference=contrast(residual,on,off),
                                      annulusDifferenceMedian=float(np.median(residual[off])),
                                      annulusDifferenceMad=float(1.4826*np.median(np.abs(residual[off]-np.median(residual[off])))))
                observations.append(dict(field=field,tiles=tile_names,radius=rad,comparison=label,
                                         supportSamples=[int(on.sum()),int(off.sum())],products=modes))
    if len(observations)!=20:
        raise ValueError("Incomplete cross-tile scope")
    report = dict(schema="BKL046_N11_DEMCELS_CROSS_TILE_REPEATABILITY_V1", rows=observations,
                  frozenLoaderSha256=sha256(source).hexdigest(), independentExposuresAttested=False,
                  origin="Published image units on common Gaia-vetoed sky samples",
                  physicalUncertaintyQualified=False,nativeExecutions=0)
    with (directory/"riscontro.json").open("x", encoding="utf-8", newline="\n") as out:
        json.dump(report,out,indent=2,allow_nan=False)
        out.write("\n")
    for row in observations:
        if row["comparison"]=="full":
            print(row["field"],row["radius"],{key:round(v["tileDifference"],3) for key,v in row["products"].items()})
    for key in observations[0]["products"]:
        sample = [row["products"][key] for row in observations]
        print(key, sum(r["sameSign"] for r in sample),len(sample),
              min(abs(r["tileDifference"]) for r in sample),max(abs(r["tileDifference"]) for r in sample))


if __name__=="__main__":
    main()

