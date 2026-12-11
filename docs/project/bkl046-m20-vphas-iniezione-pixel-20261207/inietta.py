"""Replay the M20 injection at sampled native OmegaCAM pixel centers."""
from hashlib import sha256
import json
from pathlib import Path
import sys


HERE = Path(__file__).resolve().parent
DRIVER = "BKL046-ZTF-M20-VPHAS-Contrasti-20261207/confronta.py"
OBS = "BKL046-ZTF-M20-VPHAS-Contrasti-20261207/riscontro.json"
PARENT = "BKL046-M20-VPHAS-Iniezione-Linea-20261207/riscontro.json"
PINS = {
    DRIVER: "fead55be2fb5c5852981d25a9f4696b62b58a4b75d172c2a9a6ef02efa3012c3",
    OBS: "d07ed57e8a741aaa43bb0fe02e50864a3defbcad9b49bdfe8cf0385d705b64c2",
    PARENT: "caec3cab5a54adc206b4815ea290d1da04564750183e825bdf2172080b16bb78",
    "protocollo.json": "02528e82d0becb47b67e6a77076574d8c518d0188fee5f3cacc988e6a4c38cd0",
}
HOOK = "            raw = data[:, [2, 3, 5]]"


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def pinned(base, name):
    raw = (base / name).read_bytes()
    need(sha256(raw).hexdigest() == PINS[name], "SOURCE:" + name)
    return raw


def main(root, work, assets):
    source = pinned(root, DRIVER).decode("utf-8-sig")
    previous = json.loads(pinned(root, OBS))
    parent = json.loads(pinned(root, PARENT))
    protocol = json.loads(pinned(HERE, "protocollo.json"))
    need(source.count(HOOK) == 1 and len(parent["cases"]) == 216, "SOURCE_SCOPE")
    cases, info = [], {}

    def inject(np, tools, data, plane, groups, slots, usable, good, sky, visits, ha, red):
        from astropy.wcs.utils import proj_plane_pixel_scales
        x, y = data[:, :2].T
        coords = np.column_stack((x, y))
        target_sky = sky[usable]
        anchor = visits[0][1]
        ztf_scale = float(np.sqrt(np.prod(proj_plane_pixel_scales(anchor))))
        need(len(x) == previous["measurements"]["90"]["coarseShassaPixels"] == 325
             and int(usable.sum()) == 1042 and ztf_scale > 0, "FIXED_COARSE_SUPPORT")

        def native(label, actual):
            sigma = np.full(good.shape, np.nan)
            xy = np.full((*good.shape, 2), np.nan)
            chip_ids = actual["chip"][usable]
            values = actual["flux"][usable]
            psf, pixels = {}, 0
            with tools["fits"].open(assets/(label+"-full.fz")) as opened:
                for chip in sorted(set(chip_ids[good])):
                    mask = good & (chip_ids == chip)
                    ext = opened[f"ESO_CCD_#{chip}"]
                    wcs = tools["WCS"](ext.header).celestial
                    xx, yy = [np.rint(a).astype(int) for a in wcs.world_to_pixel(target_sky[mask])]
                    need(((xx >= 0) & (xx < ext.shape[1]) & (yy >= 0) & (yy < ext.shape[0])).all()
                         and np.array_equal(ext.data[yy, xx],values[mask]), "NATIVE_PIXEL_REPLAY")
                    ax, ay = anchor.world_to_pixel(wcs.pixel_to_world(xx, yy))
                    xy[mask, 0], xy[mask, 1] = ax, ay
                    ratio = float(np.sqrt(np.prod(proj_plane_pixel_scales(wcs)))) / ztf_scale
                    fwhm = float(ext.header["SEEING"]) * ratio
                    need(0 < fwhm < 10, "SEEING_HEADER")
                    sigma[mask] = fwhm / np.sqrt(8*np.log(2.))
                    psf[str(chip)] = fwhm
                    pixels += len(set(zip(xx, yy, strict=True)))
            need(np.isfinite(xy[good]).all() and np.isfinite(sigma[good]).all(), "NATIVE_COORDINATES")
            info[label] = dict(uniqueNativePixels=pixels, gaussianFwhmZtfPixelsByCcd=psf)
            return values, xy, sigma

        nb_native, nb_xy, nb_sigma = native("ha", ha)
        r_native, r_xy, r_sigma = native("r", red)
        members = [indices for _, indices in sorted(slots.items())]
        member_index = np.full((len(members), max(map(len, members))), -1, dtype=int)
        for k, row in enumerate(members):
            member_index[k, :len(row)] = row

        def aggregate(array):
            cell = np.nanmedian(np.where(good,array,np.nan),axis=1)
            for_group = cell[np.maximum(member_index,0)]
            return np.nanmedian(np.where(member_index>=0,for_group,np.nan),axis=1)

        nb, r = aggregate(nb_native), aggregate(r_native)
        need(np.array_equal(nb,data[:,3]) and np.array_equal(r,data[:,4]), "AGGREGATION_BASELINE_REPLAY")

        def residual(y_values, r_values, method, baseline=None):
            residuals = np.empty_like(y_values)
            coefficients = []
            for group in range(4):
                train = groups != group
                design = plane if method == "planeRefit" else np.column_stack((plane, r_values))
                if baseline is None:
                    need(np.linalg.matrix_rank(design[train]) == design.shape[1],"MODEL_RANK")
                    coef = np.linalg.lstsq(design[train],y_values[train],rcond=None)[0]
                else:
                    coef = baseline[group]
                coefficients.append(coef)
                residuals[~train] = y_values[~train] - design[~train]@coef
            return residuals,coefficients

        methods = ("planeRefit","planePlusRRefit","planePlusRFrozen")
        _, fixed = residual(nb,r,"planePlusRFrozen")
        need(np.allclose([coef[-1] for coef in fixed],
            previous["measurements"]["90"]["nativeNbPerRSlopesByHeldQuadrant"],atol=1e-12,rtol=1e-12),
            "OBSERVED_SLOPES_REPLAY")
        leaks = parent["rAduPerNbLineAdu"]
        continuum_gain = parent["nominalContinuumNbPerR"]

        def spatial_colour(points):
            a,b = ((points-coords.min(axis=0))/np.ptp(coords,axis=0)).transpose(2,0,1)
            variation = np.sin(2*np.pi*a)*np.cos(2*np.pi*b)
            smooth = 1+.35*np.cos(2*np.pi*b)+.25*np.sin(2*np.pi*a)
            return smooth, variation

        r_colour, _ = spatial_colour(r_xy)
        nb_colour, tilt = spatial_colour(nb_xy)
        colors = {"none": (np.zeros_like(nb_native),np.zeros_like(r_native)),
                  "varyingColor": (2*continuum_gain*(1+.15*tilt)*nb_colour,2*r_colour)}

        for placement in parent["placements"]:
            group = placement["quadrant"]
            center = np.asarray(placement["centerZtfPixels"])
            need(np.any(np.all(coords[groups==group]==center,axis=1)),"PARENT_LOCATION")
            for width in protocol["retainedWidths"]:
                for index, shape in enumerate(protocol["anglesAndWidths"]):
                    angle = np.deg2rad(shape["angle"])
                    major, minor = width*shape["major"], width*shape["minor"]

                    def template(points, psf):
                        delta = points-center
                        a = delta[...,0]*np.cos(angle)+delta[...,1]*np.sin(angle)
                        b = -delta[...,0]*np.sin(angle)+delta[...,1]*np.cos(angle)
                        u, v = major**2+psf**2, minor**2+psf**2
                        return major*minor/np.sqrt(u*v)*np.exp(-.5*(a*a/u+b*b/v))

                    support = template(coords,0)>=np.exp(-2.)
                    native_ha = template(nb_xy,nb_sigma)
                    native_r = template(r_xy,r_sigma)
                    need(np.isfinite(native_ha[good]).all() and np.isfinite(native_r[good]).all(), "FINITE_INJECTION")
                    aggregate_truth = aggregate(native_ha)[support]
                    for amplitude in protocol["amplitudesNbAdu"]:
                        truth = amplitude*aggregate_truth
                        for continuum in protocol["continuumModes"]:
                            y_cont,r_cont = colors[continuum]
                            y_base, r_base = nb_native+amplitude*y_cont,r_native+amplitude*r_cont
                            y_cell, r_cell = aggregate(y_base),aggregate(r_base)
                            after_native = aggregate(y_base+amplitude*native_ha)
                            for leak in protocol["rLeakageModes"]:
                                row = dict(quadrant=group,widthZtfPixels=width,shape=index,amplitudeNbAdu=amplitude,
                                           continuum=continuum,leakage=leak,coarseSupport=int(support.sum()))
                                if row["coarseSupport"] < protocol["minimumSupport"]:
                                    cases.append(dict(row,status="INSUFFICIENT_SUPPORT"))
                                    continue
                                nb_aggregation = (after_native-y_cell)[support]
                                denom = np.linalg.norm(truth)
                                need(denom>0,"SIGNAL_NORM")
                                row["nativeAggregationOnlyNormalizedL2Error"] = float(np.linalg.norm(nb_aggregation-truth)/denom)
                                after_r = aggregate(r_base+amplitude*leaks[leak]*native_r)
                                for method in methods:
                                    coeff = fixed if method=="planePlusRFrozen" else None
                                    alone,_ = residual(y_cell,r_cell,method,coeff)
                                    paired,_ = residual(after_native,after_r,method,coeff)
                                    recovered = (paired-alone)[support]
                                    flux,projection = recovered.sum()/truth.sum(),recovered@truth/(truth@truth)
                                    error = np.linalg.norm(recovered-truth)/denom
                                    row[method] = dict(signedFluxRatio=float(flux),shapeProjectionRatio=float(projection),
                                        normalizedL2Error=float(error), withinFivePercentOnThreeLineMetrics=bool(
                                            max(abs(flux-1),abs(projection-1),error)<=protocol["diagnosticThreshold"]))
                                cases.append(dict(row,status="MEASURED"))

    scope = dict(__name__="m20_vphas_native_injection", inject=inject)
    hook = "            if threshold == 90:\n                inject(np,tools,data,plane,groups,slots,usable,good,sky,visits,ha,red)\n"
    exec(compile(source.replace(HOOK,hook+HOOK),str(root/DRIVER),"exec"),scope)
    actual = scope["main"](root,work,assets)
    need(actual == previous and len(cases)==288 and len(info)==2, "BASELINE_OR_INJECTION_ROSTER")
    return dict(schema="BKL046_M20_VPHAS_NATIVE_PIXEL_INJECTION_V1",pins=PINS,
                nativeSampleCentersVerified=True,gaussianPsfApproximation=True,
                retainedOriginalPixelValuesOnDisk=True,injectedWholeImageFiles=False,
                scientificClosures=0,nativeExecutions=0,cases=cases,bandSupport=info)


if __name__ == "__main__":
    report=main(Path(sys.argv[1]),Path(sys.argv[2]),Path(sys.argv[3]))
    with Path(sys.argv[4]).open("x", encoding="utf-8",newline="\n") as stream:
        json.dump(report,stream,sort_keys=True,indent=2,allow_nan=False)
        stream.write("\n")
