"""Run the frozen disjoint tile registration from every census pose to the fixed reference."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile

HERE = Path(__file__).parent
ROOT = HERE.parent
SOURCE = ROOT / "BKL046-F656N-SN1987A-parallelo-registrazione-20261205" / "verifica-gruppi.py"
SOURCE_PIN = "cfa64dee7567dfddf65a4906798adf5d45eb68f041513ec4d45f643aa9ba76f5"
PROTOCOL_PIN = "61cfd4ca395542f6f3e670a64b61b0972b8ee592bd29ea65c0866907b0a751d9"
KNOWN = {
    "icd602d1q": "73bd2c5ecae1b7bfe38d986595f6e569e1d6291f30a0a8dfedf4e947560cdbee",
    "icd603g1q": "3e06a9d764c11f5fae70e1c81edfb9ff3b30b8532cdf1c83dc4145e637348dac",
    "icd604hsq": "9d90905686322e3695b680bf2a9ca5503feeaac11f2ce91791d1524edb356ab2",
    "icd605ldq": "3b2d6d121f6ce4f98b3c66da23b805663ab7f57be51356926959b309c43dbd85",
}


def pinned(path, digest):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f"Pin differs: {path.name}")
    return data


def once(source, before, after):
    if source.count(before) != 1:
        raise ValueError(f"Source layout differs: {before}")
    return source.replace(before, after, 1)


def main():
    runtime, scipy, digest, output = sys.argv[1:]
    plan = json.loads(pinned(HERE / "protocollo.json", PROTOCOL_PIN))
    inputs = json.loads(pinned(HERE / "ingressi.json", digest))
    if inputs["selectionSha256"] != PROTOCOL_PIN:
        raise ValueError("Selection pin differs")
    rows = {r["root"]:r for r in inputs["files"]}
    if list(rows) != [r["root"] for r in plan["observations"]] or any(rows[k]["sha256"] != v for k,v in KNOWN.items()):
        raise ValueError("Exposure list or historical pins differ")
    source = pinned(SOURCE, SOURCE_PIN).decode()
    source = once(source, "for chip in (1,2):", "for chip in (2,):")
    source = once(source, "float(hold[my,mx])", "float(hold[my,mx]) if 0 <= mx < 65 and 0 <= my < 65 else None")
    ns = dict(__file__=str(SOURCE), __name__="census_registration")
    exec(compile(source,str(SOURCE),"exec"), ns)
    root_ref = plan["referenceRoot"]
    ref = rows[root_ref]
    results = []
    with tempfile.TemporaryDirectory(prefix="DSG-SN1987A-registration-") as work:
        for root,row in rows.items():
            if root == root_ref:
                continue
            filenames = {f'{r["folder"]}/{r["root"]}-flc.fits':r["sha256"] for r in (row,ref)}
            ns["FILES"] = filenames
            scratch = Path(work) / f"{root}.json"
            sys.argv = [str(SOURCE),str(ROOT),runtime,scipy,str(scratch)]
            try:
                ns["main"]()
            except ValueError as exc:
                if str(exc) != "Insufficient independent tile support":
                    raise
                results.append(dict(root=root, decision="insufficient_tiles"))
                continue
            chip, = json.loads(scratch.read_bytes())["chips"]
            if chip["chip"] != 2:
                raise ValueError("Unexpected detector")
            agreed = chip["trainingShiftXY"] == chip["heldShiftXY"]
            if not agreed or chip["heldPeakScore"] < 3 or chip["acceptedTiles"] < 6:
                decision = "indeterminate"
            elif chip["heldScoreAtTrainingPeak"] == chip["heldScoreAtWcsPeak"]:
                decision = "retain_wcs"
            else:
                decision = "relative_registration_candidate"
            results.append(dict(root=root, reference=root_ref, decision=decision, **chip))
            print(root,decision,chip["trainingShiftXY"],chip["heldShiftXY"],flush=True)
    prior = next(x for x in results if x["root"]=="icd602d1q")
    if prior["trainingShiftXY"] != [1,2] or prior["heldShiftXY"] != [1,2]:
        raise ValueError("First previously verified UVIS2 registration did not reproduce")
    report = dict(schema="BKL046_SN1987A_F656N_UVIS2_FIXED_PUBLIC_REGISTRATION_V1",
                  reference=root_ref, inputSha256=digest, protocolSha256=PROTOCOL_PIN, sourceSha256=SOURCE_PIN,
                  minimumAcceptedTiles=6, minimumHeldPeakScore=3, results=results, photometryChanged=False,
                  scientificClosures=0)
    with Path(output).open("x", encoding="utf-8", newline="\n") as out:
        json.dump(report,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    main()