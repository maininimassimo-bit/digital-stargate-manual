import json
from hashlib import sha256
from pathlib import Path
import sys


def load_pinned(path, expected):
    data = path.read_bytes()
    if sha256(data).hexdigest() != expected:
        raise ValueError(f"Frozen input changed: {path.name}")
    return data


def main():
    directory, runtime, support, archive = map(Path, sys.argv[1:])
    alignment = archive / "BKL046-N11B-ACS-allineamento-visite-20261203"
    loader = alignment / "verifica.py"
    source = load_pinned(loader, "2d510ad05aaa905f7d8514fcba611fbd9292cc2b8953b082870a31b20684c4ea").decode()
    report = json.loads(load_pinned(alignment / "riscontro.json", "aec162df9f89bf64df9e9dcc913a999721a7d48d022a98c950a5ce0932f73890"))
    start, rest = source.split("    def highpass(image,mask):", 1)
    sky_statement = '    sky,clear=loaded["loaded"]["grids"]["N11B"]'
    _, model = rest.split(sky_statement, 1)
    model, _ = model.split("    predictions={}", 1)
    shift = report["shiftReferencePixels"]
    code = start + f"    shift=np.asarray({shift!r})\n" + sky_statement + model + "    return locals()\n"
    namespace = {"__file__": str(loader)}
    args = sys.argv
    try:
        sys.argv = [str(loader), str(directory), str(runtime), str(support), str(archive)]
        exec(compile(code, str(loader), "exec"), namespace)
        inputs = namespace["main"]()
    finally:
        sys.argv = args

    np = inputs["np"]
    from scipy.ndimage import convolve, map_coordinates

    grids={
        "01":inputs["sky"],
        "02":inputs["reference"].pixel_to_world(inputs["rx"]+shift[0],inputs["ry"]+shift[1]),
    }
    images=inputs["source_images"]
    curves=inputs["loaded"]["filters"]
    coordinates={(visit,band):image[0].world_to_pixel(grids[visit]) for (visit,band),image in images.items()}
    for _,image,valid,_ in images.values():
        if not (valid.all() and np.isfinite(image).all()):
            raise ValueError("Frozen images are incomplete")
    kernel_path=archive/"BKL046-N11B-ACS-kernel-PSF-incrociato-20261203"/"riscontro.json"
    kernel_pin="acd4fe9d8b4d1d7c6cd2dc477ad39f20cbd8090c71c47f202002021be67ee2a2"
    frozen=json.loads(load_pinned(kernel_path,kernel_pin))
    lookup={(row["alignment"],row["heldOutSourceId"],row["filter"].upper()):row for row in frozen["rows"]}
    variants=sorted({key[:2] for key in lookup})
    if len(lookup)!=12 or len(variants)!=6 or frozen["empiricalPsfQualified"]:
        raise ValueError("Unexpected kernel evidence scope")
    y,x=np.mgrid[-2:3,-2:3]
    rings=x*x+y*y
    basis=np.stack([(rings==r)/(rings==r).sum() for r in frozen["supportRadiiSquaredPixels"]])
    support_all=inputs["clear"].copy()
    unfiltered={}
    for (visit,band),(_,image,_,conversion) in images.items():
        sx,sy=coordinates[visit,band]
        support_all&=(sx>=2)&(sy>=2)&(sx<image.shape[1]-3)&(sy<image.shape[0]-3)
        unfiltered[visit,band]=map_coordinates(image,[sy,sx],order=1,mode="constant",cval=np.nan,
                                                prefilter=False)*conversion

    outputs={}
    meta={}
    for alignment,subject in variants:
        corrected={}
        for band in ("F658N","F660N"):
            row=lookup[alignment,subject,band]
            weight=np.asarray(row["kernelWeightByRing"])
            if weight.min()<-1e-8 or abs(weight.sum()-1)>1e-8:
                raise ValueError("Invalid kernel mass")
            kernel=np.sum(basis*weight[:,None,None],axis=0)
            np.testing.assert_allclose(convolve(np.ones((11,11)),kernel,mode="constant")[2:-2,2:-2],1,atol=1e-8)
            _,image,_,conversion=images["02",band]
            sx,sy=coordinates["02",band]
            matched=convolve(image,kernel,mode="constant",cval=0)
            corrected["02",band]=map_coordinates(matched,[sy,sx],order=1,mode="constant",cval=np.nan,
                                                   prefilter=False)*conversion
        for bands in (("F658N",),("F660N",),("F658N","F660N")):
            key=alignment,subject,bands
            outputs[key]=dict(unfiltered)
            for band in bands:
                outputs[key]["02",band]=corrected["02",band]
            meta[key]=all(lookup[alignment,subject,band]["improvedAtLeastFivePercent"] for band in bands)
    outputs["identity","identity",()]=unfiltered

    def line_maps(layers):
        return {visit:(inputs["inverse"] @ np.asarray([layers[visit,band] for band in curves]))[2]*50
                for visit in grids}

    center = np.argmin(inputs["rad"])
    east = inputs["rx"] >= inputs["rx"][center]
    north = inputs["ry"] >= inputs["ry"][center]
    masks = {"none": np.zeros_like(east), "x+y+": east & north,
             "x-y+": ~east & north, "x-y-": ~east & ~north, "x+y-": east & ~north}
    rows=[]
    nominal=line_maps(unfiltered)
    experiment={key:line_maps(layers) for key,layers in outputs.items()
                if key[0]!="identity"}
    for radius in (3,5):
        aperture=inputs["rad"]<=radius
        for excluded,reject in masks.items():
            inside=aperture&~reject
            outside=inputs["ring"]&~reject
            on,off=inside&support_all,outside&support_all
            if min(on.sum()/inside.sum(),off.sum()/outside.sum())<.5:
                raise ValueError("Common support below threshold")
            def measure(layers):
                return np.asarray([float(layer[on].mean()-np.median(layer[off])) for layer in layers.values()])
            baseline=measure(nominal)
            if excluded=="none":
                fixed=next(case for case in report["contrasts"] if case["radius"]==radius)
                np.testing.assert_allclose(baseline,fixed["bilinearShifted"],rtol=1e-10,atol=0)
            visits=[]
            for key,layer in experiment.items():
                values=measure(layer)
                if values[0]!=baseline[0]:
                    raise ValueError("Visit 01 drifted in the sensitivity test")
                alignment,subject,bands=key
                visits.append(dict(alignment=alignment,heldOutSourceId=subject,bandsConvolved=list(bands),
                                   allConvolvedBandsPassedHeldOutDiagnostic=meta[key],
                                   contrast=values.tolist(),visit02Delta=float(values[1]-baseline[1]),
                                   preservesVisit02Sign=bool(np.sign(values[1])==np.sign(baseline[1]))))
            rows.append(dict(radius=radius,excluded=excluded,counts=[int(on.sum()),int(off.sum())],
                             original=baseline.tolist(),comparisons=visits))
    result=dict(schema="BKL046_N11B_ACS_H_ALPHA_CANDIDATE_KERNEL_SENSITIVITY_V1",
                psfCandidateReportSha256=kernel_pin,unchangedVisit="01",kernelVariants=len(experiment),
                cases=rows,empiricalPsfQualified=False,physicalFluxQualified=False,nativeExecutions=0)
    with (directory / "riscontro.json").open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result, out, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main()
