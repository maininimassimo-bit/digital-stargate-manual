"""Estimate UVIS2 WCS translation using separate Gaia position samples."""
import hashlib
import json
from pathlib import Path
import sys
import warnings

HERE = Path(__file__).parent
ROOT = HERE.parent
INPUT = ROOT / "BKL046-F656N-SN1987A-UVIS2-censimento-completo-20261205"
GAIA = ROOT / "BKL046-F656N-SN1987A-parallelo-20261205" / "gaia-response.json"
METHOD = ROOT / "BKL046-F656N-NGC6440-intervalli-profilo-v710" / "verifica.py"
PINS = {
    "inputs": "742225e0ab15abd2946007790b4c54df7f7c498a4bbe8634f7897e94e7ea1496",
    "gaia": "631a1e1f9bd6a017e7682883be38f85c881a29b4c86123bf1196003c5fc69f63",
    "method": "2af43348cecc078b1badbf2161b20a1f8826ae0a8699802b48672c22fd286206",
}
SEARCH = 24


def pinned(path, digest):
    with path.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != digest:
            raise ValueError(f"Pin differs: {path.name}")
    return path


def main():
    astropy, scipy, out = sys.argv[1:]
    sys.path[:0] = [astropy, scipy]
    import numpy as np
    from astropy.io import fits
    from astropy.time import Time
    from astropy.wcs import FITSFixedWarning, WCS
    from scipy.ndimage import gaussian_filter, maximum_filter, minimum_filter, uniform_filter
    from scipy.spatial import cKDTree

    warnings.filterwarnings("ignore", category=FITSFixedWarning)
    sys.argv = [str(METHOD), str(ROOT), astropy]
    env = {"__name__":"astrometric_catalogue","__file__":str(METHOD)}
    exec(compile(pinned(METHOD,PINS["method"]).read_bytes(), str(METHOD), "exec"), env)
    ids, tracks, _ = env["catalogue"](GAIA,PINS["gaia"])
    # Brighter astrometric control sources are selected before reading the images.
    bright = tracks[:,4] <= 18
    labels = np.asarray(ids)[bright]
    tracks = tracks[bright]
    folds = np.asarray([hashlib.sha256(label.encode()).digest()[0] % 2 for label in labels])

    def detect(science, dq):
        valid = np.isfinite(science) & np.isin(dq,(0,64))
        values = np.where(valid,science,np.median(science[valid])).astype(np.float32)
        signal = values - gaussian_filter(values,2)
        center = np.median(signal[valid])
        mad = 1.4826 * np.median(np.abs(signal[valid]-center))
        if not np.isfinite(mad) or mad <= 0:
            raise ValueError("Invalid signal scatter")
        clean = minimum_filter(valid,size=5)
        y,x = np.nonzero(clean & (signal == maximum_filter(signal,size=5)) & (signal > center+8*mad))
        usable = (y >= 2) & (x >= 2) & (y < science.shape[0]-2) & (x < science.shape[1]-2)
        x,y = x[usable],y[usable]
        dy,dx = np.mgrid[-1:2,-1:2]
        weights = np.maximum(0,signal[y[:,None,None]+dy,x[:,None,None]+dx])
        total = weights.sum(axis=(1,2))
        return np.column_stack((x+(weights*dx).sum(axis=(1,2))/total,
                                y+(weights*dy).sum(axis=(1,2))/total))

    def unique_matches(tree, sources, targets, displacement):
        distances, indices = tree.query(sources+displacement,k=2,distance_upper_bound=1.6)
        good = np.isfinite(distances[:,0]) & ~np.isfinite(distances[:,1])
        used,counter = np.unique(indices[good,0], return_counts=True)
        good &= np.isin(indices[:,0],used[counter==1])
        offsets = targets[indices[good,0]]-sources[good]
        residuals = np.linalg.norm(offsets-displacement,axis=1)
        return offsets, dict(matches=len(offsets),
            medianResidual=float(np.median(residuals)) if len(offsets) else None,
            p90Residual=float(np.quantile(residuals,.9)) if len(offsets) else None)

    def estimate(training, held, detections):
        tree = cKDTree(detections)
        hist = np.zeros((2*SEARCH+1, 2*SEARCH+1),dtype=np.int32)
        for seed, neighbors in zip(training, tree.query_ball_point(training, SEARCH, p=np.inf), strict=True):
            delta = np.rint(detections[neighbors]-seed).astype(int) + SEARCH
            if len(delta):
                bins = np.unique(delta,axis=0)
                np.add.at(hist,(bins[:,1],bins[:,0]),1)
        summed = uniform_filter(hist.astype(float),size=3,mode="constant") * 9
        y,x = np.unravel_index(np.argmax(summed),summed.shape)
        yi,xi = np.ogrid[:summed.shape[0],:summed.shape[1]]
        peak = summed[y,x]
        rival = float(summed[(yi-y)**2+(xi-x)**2 > 4**2].max())
        initial = np.asarray([x,y])-SEARCH
        fit, _ = unique_matches(tree,training,detections,initial)
        shift = np.median(fit,axis=0) if len(fit) else initial
        _, train = unique_matches(tree,training,detections,shift)
        _, test = unique_matches(tree,held,detections,shift)
        _, nominal = unique_matches(tree,held,detections,np.zeros(2))
        fit_valid = (train["matches"] >= 12 and test["matches"] >= 12 and test["p90Residual"] <= 1.2
                     and peak >= 1.5*max(rival,1) and np.max(np.abs(shift)) < SEARCH-1)
        status = "indeterminate"
        if fit_valid and nominal["matches"] >= 12 and nominal["matches"] >= .9*test["matches"] and nominal["p90Residual"] <= 1.2:
            status = "retain_wcs"
        elif fit_valid:
            status = "apply_translation_candidate"
        return dict(displacementXY=shift.tolist(),training=train,held=test,nominalHeld=nominal,
                    peakVotes=float(peak),alternateVotes=rival,decision=status)

    inputs = json.loads(pinned(INPUT/"ingressi.json",PINS["inputs"]).read_bytes())
    rows = []
    for item in inputs["files"]:
        path = ROOT/item["folder"]/f'{item["root"]}-flc.fits'
        with fits.open(pinned(path,item["sha256"]),memmap=True) as image:
            sci, = (h for h in image if h.name=="SCI" and h.header["CCDCHIP"]==2)
            head = image[0].header
            epoch = Time((head["EXPSTART"]+head["EXPEND"])/2,format="mjd",scale="utc").jyear
            ra,dec,pma,pmd,_,_=tracks.T
            sky=np.column_stack((ra+pma*(epoch-2016)/(3_600_000*np.cos(np.deg2rad(dec))),
                                 dec+pmd*(epoch-2016)/3_600_000))
            projected=WCS(sci.header,fobj=image).all_world2pix(sky,0,quiet=True)
            height,width=sci.shape
            inside = np.all(np.isfinite(projected),axis=1) & np.all(projected > 32,axis=1)
            inside &= np.all(projected < [width-33,height-33],axis=1)
            a,b = (projected[inside & (folds==fold)] for fold in (0,1))
            candidates=detect(sci.data,image["DQ",sci.ver].data)
            row=estimate(a,b,candidates)
        rows.append(dict(root=item["root"], trainingCatalogue=len(a),heldCatalogue=len(b),
                         detectedMaxima=len(candidates),**row))
        print(item["root"],row["decision"],row["displacementXY"],row["training"]["matches"],row["held"]["matches"],flush=True)
    with Path(out).open("x", encoding="utf-8", newline="\n") as result:
        json.dump(dict(schema="BKL046_SN1987A_UVIS2_GAIA_CENTROID_TRANSLATION_V1",pins=PINS,
                       astrometricBand="Gaia G <= 18", searchRadiusPx=SEARCH,results=rows,
                       fullShapeRefitPerformed=False,photometryChanged=False,scientificClosures=0),
                  result,indent=2,sort_keys=True,allow_nan=False)
        result.write("\n")


if __name__=="__main__":
    main()