"""Measure empirical OH residual covariance for the first common A826 exposure."""
import argparse
import ast
from hashlib import file_digest, sha256
import json
from pathlib import Path
import sys

COMPARATOR = "cca24ae6ef1b6d5f6a8d731ba25d12af91ca43e12e81e19626c12bcf97654a32"
PAIRED_REPORT = "44ca62cb786bb580c4f21ab7d4cd3d7b05cce98ef3c9a100ec9d8509e6ee1a39"
CUBE = "fcc20bb17fb84a1de8e9ba6344f22b8b470449d22386471170b91eb9ce935d1d"
RECEIPT = "76cc067902f2bc457b56ecf5bbced41ec4cdedccf830594b4d736fa7c2b8ddcd"
WEIGHTS = {"close": [0, -.5, 1, -.5, 0], "wide": [-.5, 0, 1, 0, -.5]}


def comparison_data(project, runtime):
    origin = project / "BKL046-30Dor-A826-scipost-confronto-posa01-20261205"
    comparator = origin / "confronta-posa01-v2.py"
    source = comparator.read_bytes()
    if sha256(source).hexdigest() != COMPARATOR:
        raise ValueError("Frozen comparator differs")
    prior = (origin / "riscontro-posa01-ridotta.json").read_bytes()
    if sha256(prior).hexdigest() != PAIRED_REPORT:
        raise ValueError("Frozen paired report differs")
    archive = project / "BKL046-30Dor-A826-scipost-ingressi-20261205" / "risultato-posa01"
    root = {"args": argparse.Namespace(project=project,runtime=runtime,pose=1,archive=archive),
            "sys": sys, "json": json, "sha256": sha256, "file_digest": file_digest}
    # Reuse the exact validated input selection, WCS and interpolation. Exclude
    # the comparator's argument parser and any report writes.
    module = ast.parse(source, filename=str(comparator))
    start = next(i for i,node in enumerate(module.body)
                 if ast.unparse(node) == "sys.path.insert(0, str(args.runtime))")
    stop = next(i for i,node in enumerate(module.body)
                if isinstance(node, ast.Assign) and ast.unparse(node.targets[0]) == "comparisons")
    exec(compile(ast.Module(body=module.body[start:stop], type_ignores=[]),
                 str(comparator), "exec"),root)
    if root["candidate_hash"] != CUBE or root["receipt_hash"] != RECEIPT:
        raise ValueError("Unexpected archive for covariance experiment")
    return root,json.loads(prior)["comparisons"]


def spectral_covariance(samples, np):
    matrix = np.cov(samples, rowvar=False, ddof=1)
    contrasts = {}
    for kind, weights in WEIGHTS.items():
        w = np.array(weights)
        diag = float((w*w) @ matrix.diagonal())
        full = float(w @ matrix @ w)
        direct = float(np.var(samples @ w, ddof=1))
        if not np.isclose(full, direct, rtol=1e-10, atol=1e-12):
            raise ValueError("Direct and covariance-derived contrast variances differ")
        contrasts[kind] = {"diagonal":diag,"full":full,"fullOverDiagonal":full/diag if diag>0 else None}
    return {"matrix":matrix.tolist(),"contrasts":contrasts}


def spatial(values, region, np):
    result = {}
    for lag in (1,2,4,8):
        dirs = {}
        for direction, before, after in (
            ("x", np.s_[:, :-lag], np.s_[:, lag:]),
            ("y", np.s_[:-lag, :], np.s_[lag:, :]),
        ):
            support = region[before] & region[after]
            a,b = values[before][support],values[after][support]
            dirs[direction] = {
                "nPairs":int(a.size),
                "r": float(np.corrcoef(a,b)[0,1]) if a.size>=8 and min(a.std(),b.std())>0 else None,
            }
        result[str(lag)] = dirs
    return result


def deletion(values, x, y, np):
    result = {}
    for width in (4,8,16):
        offsets = {}
        for shift in (0,width//2):
            cells = np.stack(((x+shift)//width,(y+shift)//width),axis=1)
            _, group = np.unique(cells,axis=0,return_inverse=True)
            estimate = [float(np.median(values[group!=i])) for i in np.unique(group)
                        if np.count_nonzero(group!=i)>=8]
            offsets[str(shift)] = {"nBlocks":int(np.unique(group).size),
                                   "nDeletions":len(estimate),
                                   "minMedian":min(estimate) if estimate else None,
                                   "maxMedian":max(estimate) if estimate else None}
        result[str(width)] = offsets
    return result


def measure(data, prior):
    np = data["np"]
    residual = data["run"]-data["ref"]
    common = data["run_ok"].all(axis=0) & data["ref_ok"].all(axis=0)
    x,y = data["xy_x"],data["xy_y"]
    rows = {}
    for name, mask in data["regions"].items():
        support = common & mask
        samples = residual[:,support].T
        if samples.shape[0] != prior[name]["commonValid"]:
            raise ValueError("Common support changed")
        xx,yy = x[support],y[support]
        basis = np.column_stack((np.ones(xx.size),xx-224,yy-288))
        fit, _, rank, _ = np.linalg.lstsq(basis,samples,rcond=None)
        if rank != 3:
            raise ValueError("Cannot fit fixed-plane sensitivity")
        detrended = samples-basis@fit
        result = {"n":int(samples.shape[0]),"raw":spectral_covariance(samples,np),
                  "linearPlaneRemoved":spectral_covariance(detrended,np),"spatial":{}}
        for kind, weights in WEIGHTS.items():
            w=np.array(weights)
            raw = samples @ w
            reference_median=prior[name]["contrastSides1" if kind=="close" else "contrastSides2"]["difference"]["median"]
            if not np.isclose(np.median(raw),reference_median,rtol=0,atol=1e-10):
                raise ValueError("Frozen contrast does not reproduce")
            image=np.zeros_like(x,dtype=float)
            image[support]=raw
            raw_spatial=spatial(image,support,np)
            image[support]=detrended@w
            result["spatial"][kind]={"raw":raw_spatial,"linearPlaneRemoved":spatial(image,support,np),
                                     "rawMedian":float(np.median(raw)),"deleteSpatialBlock":deletion(raw,xx,yy,np)}
        rows[name]=result
    return rows


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project",type=Path)
    parser.add_argument("runtime",type=Path)
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    data, prior=comparison_data(args.project,args.runtime)
    report={
        "scope":"observed residual field from two reductions of the same A826 exposure",
        "raw":data["raw"],"comparatorSha256":COMPARATOR,"pairedReportSha256":PAIRED_REPORT,
        "candidateSha256":CUBE,"archiveReceiptSha256":RECEIPT,
        "airWavelengthsAngstrom":data["wavelengths"].tolist(),
        "weights":WEIGHTS,"regions":measure(data,prior),
        "interpretation":"Descriptive empirical covariance; includes reduction differences, not an instrument noise model. Block deletion is sensitivity, not a confidence interval.",
        "scientificEquivalenceVerified":False,
    }
    with args.output.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    main()
