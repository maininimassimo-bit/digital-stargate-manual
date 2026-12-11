"""Measure the photometric impact of the two DAOPHOT conversion candidates."""
from hashlib import sha256
import json
from pathlib import Path
import re
from statistics import median
import tempfile
import sys


ROOT = Path(__file__).parent
PRIOR = Path("O:/BKL046-ZTF-Cigno-Coppie-PS1-Due-Visite-20261209")
CONVERSION = Path("O:/BKL046-ZTF-Cigno-DAOPhot-Controllo-Centro-20261209")
DAO = Path("O:/BKL046-ZTF-Cigno-Recupero-PSF-20261209/ztf_20180701398715_000768_zr_c02_o_q4_sciimgdao.psf")
AUTHORITY = "9c443b64163e9cf64d162404143d76872743ae97cad3646bc0fbe1663ddc3a93"
MODEL_LABELS = {1:"IRSA_FITS", 2:"GAUSSIAN_PLUS_LOOKUP", 3:"GAUSSIAN"}


def pinned(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def once(source, old, new):
    if source.count(old) != 1:
        raise ValueError("Frozen instrumentation boundary differs")
    return source.replace(old,new)


def candidates(np, grid, archived, daophot, conversion):
    header, params, *rows = daophot.decode("ascii").splitlines()
    if header.split()[:5] != ["GAUSSIAN","47","2","3","0"]:
        raise ValueError("Unexpected DAOPHOT control header")
    sx, sy = map(float,params.split())
    height = float(header.split()[6])
    values = [float(v.replace("D","E")) for line in rows for v in re.findall(conversion["NUMBER"],line)]
    lookup = np.array(values).reshape(3,47,47)
    blurred = height*np.outer(conversion["integral"](grid,sy),conversion["integral"](grid,sx))

    def normalize(stamp):
        positive = np.maximum(stamp,0)
        if not np.isfinite(positive).all() or positive.sum()<=0:
            raise ValueError("Invalid candidate kernel")
        return positive/positive.sum()

    return {1:archived,2:normalize(blurred+lookup[0,1::2,1::2]),3:normalize(blurred)}


DETAIL = """
                ref, = plan["visits"]
                pair_ends = []
                isolated = []
                for ident in held:
                    err = control_obs[ref,ident][width] - float(control[ident][1]) + anchor[ref]
                    isolated.append(dict(id=ident, common=err, recalibrated=err+delta[ref]))
                for pair in width_fits:
                    model = pair_obs[ref,pair["faint"]][width]
                    archive_fit = pair_obs[ref,pair["faint"]][1]
                    rf,rb = pair["magnitudes"]
                    f,b = model["faintJointMag"],model["brightJointMag"]
                    af,ab = archive_fit["faintJointMag"],archive_fit["brightJointMag"]
                    total = combined_mag(f,b)
                    error = total - combined_mag(rf,rb) + anchor[ref]
                    pair_ends.append(dict(id=pair["faint"],separationArcsec=pair["separation"],
                                          common=error,recalibrated=error+delta[ref],contrast=(f-b)-(rf-rb),
                                          totalVsArchivedKernel=total-combined_mag(af,ab),
                                          contrastVsArchivedKernel=(f-b)-(af-ab),
                                          jointStampRmsDn=model["stampRmsDn"][1],
                                          jointStampRmsChangeDn=model["stampRmsDn"][1]-archive_fit["stampRmsDn"][1]))
                collected.append(dict(axis=axis_name,side=k,model=model_labels[width],zeroShift=delta[ref],
                                      heldStars=isolated,pairs=pair_ends,training=len(training)))
"""


def summary(collected):
    result = {}
    for model in MODEL_LABELS.values():
        folds = [row for row in collected if row["model"] == model]
        if len(folds) != 4:
            raise ValueError("Wrong number of folds")
        groups = {}
        for folder, fields in (("pairs",("common","recalibrated","contrast","totalVsArchivedKernel",
                                        "contrastVsArchivedKernel","jointStampRmsDn","jointStampRmsChangeDn")),
                               ("heldStars",("common","recalibrated"))):
            values = {}
            for field in fields:
                stats = [median(abs(v[field]) for v in fold[folder]) for fold in folds]
                values[field] = median(stats)
            groups[folder] = dict(rowsPerFold=sorted({len(fold[folder]) for fold in folds}),
                                  medianOfFoldMedianAbsoluteResidual=values)
        result[model] = groups
    return result


def main(args):
    assets, archive, reference, orion, runtime, output = args
    plan = json.loads(pinned(ROOT/"protocollo.json",AUTHORITY))
    parent = json.loads(pinned(PRIOR/"protocollo.json",plan["priorPlan"]))
    prior = json.loads(pinned(CONVERSION/"riscontro.json",plan["conversionReceipt"]))
    if prior["reference"] != plan["visit"] or prior["daophotSha256"] != plan["daoSha"] or prior["reconstructionVerified"]:
        raise ValueError("Frozen model comparison differs")
    reference_path = assets/"ztf_20180701398715_000768_zr_c02_o_q4_sciimgdaopsfcent.fits"
    pinned(reference_path, prior["centerFitsSha256"])
    conversion_path = CONVERSION/"confronta.py"
    conversion = dict(__file__=str(conversion_path),__name__="fixed_daophot_shape")
    exec(compile(pinned(conversion_path,plan["conversionSource"]),str(conversion_path),"exec"),conversion)
    daophot = pinned(DAO,plan["daoSha"])
    engine = PRIOR/"misura.py"
    source = pinned(engine,plan["fitSource"]).decode()
    source = once(source, '    plan = json.loads(pinned(root / "protocollo.json", authority))',
                  "    plan = frozen_plan")
    source = once(source, 'if report["verifiedInputVisits"] != plan["visits"]',
                  'if report["verifiedInputVisits"] != former_visits')
    start = source.index("        kernels = {}\n")
    end = source.index("\n        def calibrator",start)
    source = source[:start]+"        kernels = build_kernels(np, grid, empirical, dao_bytes, conversion)\n"+source[end:]
    source = once(source, "    folds = []\n","    folds = []\n    collected = []\n")
    anchor = "                arms.append(dict(width=width, offsets=delta, pairResults=values))"
    source = once(source,anchor,anchor+"\n"+DETAIL)
    source = once(source, '    with output.open("x", encoding="utf-8", newline="\\n") as writer:',
                  "    capture['observations'] = collected\n"
                  '    with output.open("x", encoding="utf-8", newline="\\n") as writer:')
    capture = {}
    scope = dict(__file__=str(engine),__name__="daophot_original_control",former_visits=parent["visits"],
                 frozen_plan=dict(parent,visits=[plan["visit"]],widths=list(MODEL_LABELS),schema=plan["schema"]),
                 build_kernels=candidates,dao_bytes=daophot,conversion=conversion,model_labels=MODEL_LABELS,capture=capture)
    exec(compile(source,str(engine),"exec"),scope)
    with tempfile.TemporaryDirectory(prefix="bkl046-cygnus-daophot-photometry-") as directory:
        raw = Path(directory)/"engine-run.json"
        scope["main"](assets,archive,reference,orion,runtime,raw)
        fits_meta = json.loads(raw.read_bytes())
    rows = capture["observations"]
    if len(rows) != 12 or fits_meta["initialPairs"]!=21 or not fits_meta["completeTwoVisitPairs"]:
        raise ValueError("Unexpected paired substitution scope")
    ids = {x["id"] for x in rows[0]["pairs"]}
    if any({x["id"] for x in row["pairs"]} != ids for row in rows):
        raise ValueError("Cohort differs by PSF")
    result = dict(schema=plan["schema"],protocolSha256=AUTHORITY,visit=plan["visit"],
                  candidatePairs=21,commonPairs=len(ids),heldControlPool=fits_meta["controlStars"],
                  statusCounts=fits_meta["pairStatusCounts"],modelSummaries=summary(rows),folds=rows,
                  july15Substituted=False,fourVisitTransferQualified=False,scientificClosures=0,nativeExecutions=0)
    with output.open("x",encoding="utf-8",newline="\n") as writer:
        json.dump(result,writer,sort_keys=True,indent=2,allow_nan=False)
        writer.write("\n")


if __name__ == "__main__":
    main(tuple(Path(arg) for arg in sys.argv[1:]))
