"""Compare moment and pre-SM4 ePSF centroids on a shared Gaia anchor cohort."""
from hashlib import file_digest
import json
from pathlib import Path
import runpy
import sys
import warnings

IMAGE = "81127d413d2d7a31a71eb85fe3857734f8b28a73cebd188304707b1b31c4bfa0"
REGISTER = "034f45197aca7daf90d5848633cdf501d9dd957b94feb2c834c0e5d0a62fed0e"
GRID = "6a8d9af2f12d7961686a58c95584faea0132f277eee5592a87412577eca8a892"
SOLVER = "1e3c0ce1d9bc89800f4f249c49d34a1b8852e34fad9f377804eb9b26d4ec978c"


def check(path, expected):
    with path.open("rb") as stream:
        if file_digest(stream, "sha256").hexdigest() != expected:
            raise ValueError(f"Fingerprint differs: {path.name}")
    return path


def main():
    directory, grid, solver, output = map(Path, sys.argv[1:])
    register = check(directory / "registra.py", REGISTER)
    tools = runpy.run_path(str(register))
    helper = runpy.run_path(str(check(solver, SOLVER)))
    old, np, fits, WCS, Time = (tools[x] for x in ("old", "np", "fits", "WCS", "Time"))
    warnings.filterwarnings("ignore", category=old["FITSFixedWarning"])
    image = check(directory / "j9l929dwq_flc.fits", IMAGE)
    with fits.open(check(grid,GRID),memmap=False) as psf:
        table, head = psf[0].data, psf[0].header
        x_grid = [head[f"IPSFX{i:02d}"] for i in range(1,10)]
        y_grid = [head[f"JPSFY{i:02d}"] for i in range(1,11)]
        if (table.shape != (90,101,101) or not np.isfinite(table).all()
            or x_grid != [0,512,1024,1536,2168,2800,3192,3584,4096]
            or y_grid != [0,512,1024,1536,2048,2048,2560,3072,3584,4096]):
            raise ValueError("Unexpected ePSF grid")
    cfg = json.loads(old["verified"]("astrometria.json"))
    targets = {row["gaiaDR3"] for row in json.loads(old["verified"]("posizioni.json"))}
    scope = {name:old[name] for name in ("ET","votable","np","math","io")}
    astro = old["functions"]("astrometria.py", {"gaia_sky","design","centroid","fit_anchors"}, scope)

    short_cfg = json.loads(old["verified"]("criteri.json"))
    screen = old["functions"]("selezione.py", {"short_metrics"}, {"np":np, "math":old["math"]})["short_metrics"]

    def evaluate(s,e,dq,pos,ids,g,ruwe):
        from collections import Counter
        q = tools["AstrometricQuality"](dq)
        _, initial = tools["register"](s,e,q,pos,ids,g,ruwe,targets,astro,cfg)
        x,y = pos.T
        good = np.isfinite(pos).all(axis=1)
        lo,hi = cfg["anchorGmag"]
        eligible = good & (g>=lo) & (g<=hi) & (ruwe<=cfg["maximumRuWe"])
        eligible &= (x>=8)&(x<s.shape[1]-8)&(y>=8)&(y<s.shape[0]-8)
        eligible &= np.array([str(key) not in targets for key in ids])
        parity = np.array([(int(key)//4096)%2 == 0 for key in ids])
        shift = np.asarray(initial["coarse"]["shiftXY"])
        ref = pos + shift
        degree = initial["degree"]
        forecast = ref + tools["correction_model"](ref,degree) @ np.asarray(initial["coefficients"])
        chip = s.header["CCDCHIP"]
        local = dict(cfg, maximumAnchorSearchPx=2)
        offsets_y, offsets_x = np.mgrid[-3:4,-3:4]
        core = offsets_x**2 + offsets_y**2 <= 9
        census = Counter()
        pairs = []
        for i in np.flatnonzero(eligible):
            test = "train" if parity[i] else "held"
            if np.count_nonzero(np.sum((ref[good]-ref[i])**2,axis=1)<cfg["minimumNeighborSeparationPx"]**2) != 1:
                census[f"{test}Crowded"] += 1
                continue
            moment = astro["centroid"](s,e,q,forecast[i],local)
            if moment is None:
                census[f"{test}MomentUnavailable"] += 1
                continue
            mx,my = np.rint(moment).astype(int)
            if not (3 <= mx < s.shape[1]-3 and 3 <= my < s.shape[0]-3):
                census[f"{test}OutsideCore"] += 1
                continue
            region = np.s_[my-3:my+4, mx-3:mx+4]
            values = s.data[region][core].astype(float)
            uncertainty = e.data[region][core]
            flag = q.data[region][core]
            if not np.all(np.isfinite(values)&np.isfinite(uncertainty)&(uncertainty>0)&np.isin(flag,(0,64))):
                census[f"{test}BadPSFCore"] += 1
                continue
            profile = helper["psf_at"](np,table,moment,chip)
            centroid = helper["solve"](np,profile,(mx+offsets_x)[core],(my+offsets_y)[core],values,moment)
            if centroid is None or not np.isfinite(centroid).all():
                census[f"{test}PSFUnavailable"] += 1
                continue
            pairs.append((i,moment,centroid))
            census[f"{test}Common"] += 1
        indexes = np.array([row[0] for row in pairs])
        training = parity[indexes]
        held = ~training
        if training.sum()<cfg["minTraining"] or held.sum()<cfg["minHoldout"]:
            raise ValueError(f"Insufficient shared sample {chip}")
        blind_results = {}
        for n,label in ((1,"positiveMoment"),(2,"standardEmpiricalPSF")):
            measured = np.asarray([row[n] for row in pairs])
            coefficients,residual,fit_count = tools["estimate_adjustment"](ref[indexes], measured, training,
                                                                degree,cfg["minTraining"])
            r = residual[held]
            blind_results[label] = {"trainingRetained":fit_count,"heldCount":int(held.sum()),
                                    "heldP90Px":float(np.quantile(r,.9)),
                                    "heldMedianPx":float(np.median(r)),
                                    "heldAboveLimit":int(np.count_nonzero(r>cfg["maximumHoldoutP90Px"]))}
        # The final fit is the ePSF model. Evaluate science targets only with the original DQ.
        fitted = ref + tools["correction_model"](ref,degree) @ coefficients
        candidate = []
        for i,key in enumerate(map(str,ids)):
            if key not in targets:
                continue
            x,y = fitted[i]
            if 0 <= x < s.shape[1] and 0 <= y < s.shape[0]:
                candidate.append({"sourceId":key,"predictedXY":[float(x),float(y)],
                                  **screen(s,e,dq,(x,y),short_cfg)})
        return {"chip":chip,"historicalFullHoldout":initial["holdout"],
                "targetsWithProjectionOnChip":candidate,"photometryUsesOriginalDQ":True,
                "historicalFullP90Px":initial["holdoutP90Px"],"degree":degree,
                "afterCommonCore":census,"results":blind_results}

    results = []
    with fits.open(image,memmap=False) as dat:
        if dat[0].header["ROOTNAME"]!="j9l929dwq" or dat[0].header["EXPTIME"]!=10:
            raise ValueError("Exposure differs")
        epoch = float(Time(dat[0].header["EXPSTART"],format="mjd",scale="utc").tcb.jyear)
        ra,dec,ids,g,ruwe = astro["gaia_sky"](old["verified"]("gaia.xml"),epoch,cfg)
        for s in (h for h in dat if h.name=="SCI"):
            wcs = WCS(s.header,dat).celestial
            projected = np.asarray(wcs.all_world2pix(ra,dec,0,quiet=True)).T
            results.append(evaluate(s,dat["ERR",s.ver],dat["DQ",s.ver],projected,ids,g,ruwe))
    check(image,IMAGE)
    payload = {"schema":"BKL046_NGC288_THIRD_SHORT_SM3_PAIRED_CENTROID_AND_SCREEN_V2","fitsSha256":IMAGE,
               "stdPsfSha256":GRID,"solverSha256":SOLVER,"registrationSha256":REGISTER,
               "frozenHoldoutP90Px":cfg["maximumHoldoutP90Px"],"chips":results,
               "photometricTargetsExcluded":len(targets),"historicalHoldoutReused":True,
               "photometryMeasured":False,"scientificClosure":False}
    with output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(payload,out,indent=2,sort_keys=True,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    main()
