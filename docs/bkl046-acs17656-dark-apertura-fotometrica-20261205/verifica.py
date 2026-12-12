"""Check whether NGC 288's bit-4096 ablation transfers to ACS17656."""
from collections import Counter
from contextlib import ExitStack
from hashlib import file_digest
from pathlib import Path
import json
import runpy
import sys

SENSITIVITY_PINS = {
    "verifica.py": "efa5f0e502e1cf502567c7631aea51401273648eeba7826bb1353b6361018184",
    "protocollo.json": "0b9c87a5552cf6f40e42449a56a169c2365e0a2e6f2ceb5f6c8f255e78b3fa82",
    "riscontro.json": "8a1f68cf1e74ea6522b8407314ad3f4be67a6c480e2688eacde907f48d0321f1",
}
NGC288_PIN = "d2641522c92959e0fe9366211bd9c91a89361e293486f2abb4d95ecca5ee6af8"


def checked(path, expected):
    with path.open("rb") as f:
        if file_digest(f, "sha256").hexdigest() != expected:
            raise ValueError(f"Unexpected digest: {path}")
    return path


def rows_for(images, centers, component, pam, cfg, ops, np, darks):
    cap = cfg["skyPx"][1]
    radius, = cfg["radiiPx"]
    coord = np.arange(-cap, cap+1)
    distance = np.hypot(coord[:, None], coord)
    target = np.zeros_like(distance, dtype=bool)
    x, y = centers[0]
    for off in range(-cfg["paddingPx"], cfg["paddingPx"]+1):
        target[component[1]-y+cap+off, component[0]-x+cap] = True
    aperture = (distance <= radius) | target
    sky_annulus = (distance >= cfg["skyPx"][0]) & (distance <= cfg["skyPx"][1])
    stamps = [ops["stamp"](image, pt, cap, pam) for image, pt in zip(images, centers, strict=True)]
    if not all(s is not None for s in stamps):
        raise ValueError("Aperture on frame edge")
    light, quality = zip(*stamps, strict=True)
    quality = [np.asarray(dq, dtype=np.uint16) for dq in quality]
    sky = sky_annulus & np.logical_and.reduce([np.isin(dq, [0, 64]) for dq in quality])
    if int(sky.sum()) < cfg["minimumSkyPixels"]:
        raise ValueError("Insufficient frozen background")
    result = {}
    ix, iy = (int(round(v)) for v in centers[0])
    window = np.s_[iy-cap:iy+cap+1, ix-cap:ix+cap+1]
    hot = [(quality_image[window] & 16) != 0 for quality_image in darks]
    cold_in_both = ~(hot[0] | hot[1])
    baseline_keep = None
    for value, cold_only in ((0, False), (4096, False), (8192, False),
                             (12288, False), (8192, True), (12288, True)):
        allowed_region = aperture & cold_in_both if cold_only else aperture
        long_quality = np.where(allowed_region, quality[0] & (65535 ^ value), quality[0])
        modified = [long_quality, *quality[1:]]
        clear = [np.isin(dq, [0, 64]) for dq in modified]
        clear[0] |= target & np.isin(long_quality, [256, 320])
        keep = aperture & np.logical_and.reduce(clear)
        if baseline_keep is None:
            baseline_keep = keep
        added = keep & ~baseline_keep
        n = int(keep.sum())
        admitted = n >= cfg["minCoverageFraction"]*int(aperture.sum()) and np.all(keep[target])
        diag = dict(commonPixels=n, meetsCoverageAndTrail=bool(admitted),
                    longRejectedFlags=dict(sorted(Counter(int(dq) for dq in long_quality[aperture & ~clear[0]]).items())),
                    newlyAdmitted=dict(total=int(added.sum()),
                                      hotInEither=int((added & ~cold_in_both).sum()),
                                      hotInBoth=int((added & hot[0] & hot[1]).sum())))
        if admitted:
            values = [float((plane[keep]-np.median(plane[sky])).sum())/seconds
                      for plane, seconds in zip(light, (150, 40, 40), strict=True)]
            diag["longMinusEachShortPercent"] = [100*(values[0]/short-1) for short in values[1:]]
        result[f"{value}-cold" if cold_only else str(value)] = diag
    return dict(aperturePixels=int(aperture.sum()), cases=result)


def main():
    npdir, scipy, primary_root, sensitivity, ngc288, dark_root, output = map(Path, sys.argv[1:])
    sys.path[0:0] = [str(npdir), str(scipy)]
    import numpy as np
    from astropy.io import fits
    tools = {name: checked(sensitivity/name, pin) for name, pin in SENSITIVITY_PINS.items()}
    plan = json.loads(tools["protocollo.json"].read_bytes())
    frozen = json.loads(tools["riscontro.json"].read_bytes())
    core_code = runpy.run_path(str(tools["verifica.py"]))
    ops = runpy.run_path(str(checked(primary_root/"verifica.py", plan["parentCode"])))
    p, s = "jfdp02vfq", "jfdp02vdq"
    pk = json.loads(checked(primary_root/f"protocollo-{p}.json", plan["primaryProtocol"]).read_bytes())
    sk = json.loads(checked(primary_root/f"protocollo-{s}.json", plan["siblingProtocol"]).read_bytes())
    prior = json.loads(checked(primary_root/f"riscontro-{p}.json", plan["primaryReport"]).read_bytes())
    first, = [r for r in prior["rows"] if r["status"] == "MEASURED" and r["chip"] == 1]
    ngc = json.loads(checked(ngc288, NGC288_PIN).read_bytes())
    with ExitStack() as stack:
        def read(row):
            return ops["read_frame"](ops["open_input"](primary_root/row["file"], row["sha256"], stack), row)[1]

        darks = []
        chip = 1
        science, = [e for e in stack.enter_context(fits.open(primary_root/f"{p}_flt.fits"))
                    if e.name == "SCI" and e.header["CCDCHIP"] == chip]
        keys = ("LTV1", "LTV2", "LTM1_1", "LTM2_2")
        for name, pin in (
            ("94p1750pj_drk.fits", "5a4c1ea0e8a44aabf2aeab1202a383576bd301f3f31d807b92a22ecc0c549061"),
            ("96b1749bj_drk.fits", "fe1222e5cb37fb24ebcbdbe2b1f1a02df6b1bc27a6a7e2cea77dfae5d549c621"),
        ):
            hdus = stack.enter_context(fits.open(checked(dark_root/name, pin)))
            ext, = [e for e in hdus if e.name == "SCI" and e.header["CCDCHIP"] == chip]
            dq = hdus["DQ", ext.ver]
            if dq.shape != science.shape or any(dq.header[key] != science.header[key] for key in keys):
                raise ValueError(f"{name}: dark detector geometry differs")
            darks.append(dq.data)
        image, *short = [read(row) for row in pk["inputs"]]
        sibling = read(sk["inputs"][0])
        pam = fits.getdata(checked(primary_root/"wfc1_newpam.fits", pk["pam"]["1"]))
        primary_component, = [r for r in ops["connected_long"](image, pk) if
                               [np.median(r[0]), np.median(r[1])] == first["centerXY"]]
        long_xy, ref_xy, w = core_code["positions"](ops, image, short, primary_component, pk)
        sibling_prediction = np.mean([ops["coordinate"](sibling, pt) for pt in w], axis=0)
        sibling_component, = [r for r in ops["connected_long"](sibling, sk)
                              if np.hypot(r[0]-sibling_prediction[0], r[1]-sibling_prediction[1]).min()
                              <= plan["maximumSiblingPeakDistancePx"]]
        alt, short_alt, _ = core_code["positions"](ops, sibling, short, sibling_component, sk)
        result = {p: rows_for([image, *short], [long_xy, *ref_xy], primary_component, pam, pk, ops, np, darks),
                  s: rows_for([sibling, *short], [alt, *short_alt], sibling_component, pam, sk, ops, np, darks)}
    expected = frozen["replica"]["apertureSupport"]
    if (result[s]["aperturePixels"] != expected["shapePixels"]
            or result[s]["cases"]["0"]["commonPixels"] != expected["commonPixels"]
            or result[s]["cases"]["0"]["longRejectedFlags"] !=
               {int(k): v for k, v in expected["excludedCountsByExposure"][0].items()}):
        raise ValueError("Frozen replica mask did not reproduce")
    report = dict(schema="BKL046_ACS17656_INDEPENDENT_DARK_APERTURE_ABLATION_V1",
                  sensitivityPins=SENSITIVITY_PINS, ngc288ReportSha256=NGC288_PIN,
                  ngc288ApertureRecovery=ngc["variants"][3]["recovered"], acs17656=result,
                  nativePixInsightRuns=0, scientificClosures=0)
    with output.open("x", encoding="utf-8", newline="\n") as f:
        print(json.dumps(report, indent=2, sort_keys=True), file=f)
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
