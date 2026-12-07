"""Transfer-correct the fixed-coefficient VPHAS+ residual on the frozen injections."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from textwrap import indent


HERE = Path(__file__).resolve().parent
DRIVER = "BKL046-M20-VPHAS-Aggregazione-20261207/confronta.py"
PARENT = "BKL046-M20-VPHAS-Aggregazione-20261207/riscontro.json"
PINS = {
    DRIVER: "a169ac0136a98ac0b586924d5dd9998c2a25e87f2e9dae20da1cb30942c01bf9",
    PARENT: "cf2a98492863499625cddce2a8b98b5fa4f758ef38495fbabd13a19a566094fc",
    "protocollo.json": "d87738386931ae99918a7b7e124547d735f2e88e88ffc293f2e644ba0663c41f",
}

CORRECTION = """if variant == correction_protocol["variant"]:
    assumed = dict(leaks, mid162=.5*(leaks["min162"]+leaks["max162"]))
    frozen_slope = np.asarray([coef[-1] for coef in fixed])[groups][support]
    no_injection, _ = residual(nb,r,"planePlusRFrozen",fixed)
    continuum_only, _ = residual(y_cell,r_cell,"planePlusRFrozen",fixed)
    paired_line, _ = residual(after_native,after_r,"planePlusRFrozen",fixed)
    delta_line = (paired_line-continuum_only)[support]
    delta_continuum = (continuum_only-no_injection)[support]
    row["lineCorrection"] = {}
    for assumption in correction_protocol["sensitivity"]:
        transfer = 1-frozen_slope*assumed[assumption]
        need(float(transfer.min()) >= correction_protocol["minTransfer"], "CORRECTION_CONDITION")
        corrected = delta_line/transfer
        flux = float(corrected.sum()/truth.sum())
        projection = float(corrected@truth/(truth@truth))
        error = float(np.linalg.norm(corrected-truth)/denom)
        row["lineCorrection"][assumption] = dict(
            assumedRPerNbAdu=assumed[assumption], transferMin=float(transfer.min()),
            transferMax=float(transfer.max()), signedFluxRatio=flux,
            shapeProjectionRatio=projection, normalizedL2Error=error,
            continuumOnlyRelativeL2=float(np.linalg.norm(delta_continuum/transfer)/denom),
            withinFivePercentOnThreeLineMetrics=bool(
                max(abs(flux-1),abs(projection-1),error)<=correction_protocol["diagnosticThreshold"]))
"""


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def pinned(base, name):
    raw = (base / name).read_bytes()
    need(sha256(raw).hexdigest() == PINS[name], "SOURCE:" + name)
    return raw


def main(root, work, assets):
    protocol = json.loads(pinned(HERE,"protocollo.json"))
    parent = json.loads(pinned(root,PARENT))
    driver = root/DRIVER
    scope = dict(__name__="m20_vphas_correction", __file__=str(driver), correction_protocol=protocol)
    exec(compile(pinned(root,DRIVER).decode("utf-8-sig"),str(driver),"exec"),scope)
    unmodified_adapt = scope["adapt"]

    def adapt(source):
        source = unmodified_adapt(source)
        source = source.replace("\n\nHERE =", f"\n\ncorrection_protocol = {protocol!r}\nHERE =", 1)
        target = list(re.finditer(r'^([ ]+)cases.append\(dict\(row,status="MEASURED"\)\)$',source,re.M))
        need(len(target) == 1, "CORRECTION_HOOK")
        match = target[0]
        return source[:match.start()] + indent(CORRECTION,match.group(1)) + source[match.start():]

    scope["adapt"] = adapt
    actual = scope["main"](root,work,assets)
    mode = protocol["variant"]
    corrections = []
    for row in actual["cases"][mode]:
        metrics = row.pop("lineCorrection",None)
        if row["status"] == "MEASURED":
            need(metrics is not None, "REQUIRED_MEASUREMENTS")
            uncorrected = metrics["zero"]
            previous = row["planePlusRFrozen"]
            need(all(abs(uncorrected[key]-previous[key]) <= 1e-14
                     for key in ("signedFluxRatio","shapeProjectionRatio","normalizedL2Error")),
                 "ZERO_CORRECTION_PARITY")
        else:
            need(metrics is None,"UNSUPPORTED_CASE")
        identifiers = ("quadrant","widthZtfPixels","shape","amplitudeNbAdu","continuum","leakage","coarseSupport","status")
        corrections.append(dict({key:row[key] for key in identifiers},metrics=metrics))
    need(actual == parent and len(corrections)==288,"PARENT_REPLAY")
    return dict(schema="BKL046_M20_VPHAS_LINE_TRANSFER_CORRECTION_V1",pins=PINS,
                protocol=protocol,cases=corrections,
                conditionalOnModeledPassbands=True, absoluteLineFluxQualified=False,
                scientificClosures=0,nativeExecutions=0)


if __name__ == "__main__":
    report=main(Path(sys.argv[1]),Path(sys.argv[2]),Path(sys.argv[3]))
    with Path(sys.argv[4]).open("x", encoding="utf-8",newline="\n") as stream:
        json.dump(report,stream,sort_keys=True,indent=2,allow_nan=False)
        stream.write("\n")
