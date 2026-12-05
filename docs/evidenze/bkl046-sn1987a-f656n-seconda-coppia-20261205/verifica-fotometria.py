"""Frozen F656N photometry on the second pair, using original FITS WCS and masks."""
import ast
from contextlib import redirect_stdout
from hashlib import file_digest, sha256
import io
import json
from pathlib import Path
import sys
import warnings

HERE = Path(__file__).parent
ROOT = HERE.parent
FIRST = ROOT / "BKL046-F656N-SN1987A-parallelo-20261205"
METHOD = ROOT / "BKL046-F656N-NGC6440-intervalli-profilo-v710" / "verifica.py"
ENGINE = ROOT / "BKL046-NGC1850-F656N-flussi-ripetuti-v699" / "misura-flussi.py"
METHOD_PIN = "2af43348cecc078b1badbf2161b20a1f8826ae0a8699802b48672c22fd286206"
SELECTION_PIN = "9283d4b02e821c9230ab6beadbbfcdad6d17304c7acd93bdd87c80d8bd4afa69"
INPUT_PIN = "5ee07a0bd1b46fc909f958c0bebb8b8354408a3e7904914be791b97a1da7bc27"
REGISTRATION_PIN = "bca14079df73de15b093b8ec09a77c450aa2498a8808dc1cf8a0a290f4810d12"
GAIA_PIN = "631a1e1f9bd6a017e7682883be38f85c881a29b4c86123bf1196003c5fc69f63"


def pinned(path, digest):
    with path.open("rb") as stream:
        if file_digest(stream, "sha256").hexdigest() != digest:
            raise ValueError(f"Pin differs: {path.name}")
    return path


def write_json(path, obj):
    data = (json.dumps(obj, indent=2, sort_keys=True, allow_nan=False) + "\n").encode()
    if path.exists():
        if path.read_bytes() != data:
            raise ValueError(f"Existing output differs: {path.name}")
    else:
        with path.open("xb") as stream:
            stream.write(data)
    return sha256(data).hexdigest()


def once(source, old, new):
    if source.count(old) != 1:
        raise ValueError(f"Method layout differs: {old}")
    return source.replace(old, new, 1)


def install_uvis1(fits, root, engine):
    source = pinned(ENGINE, "bd7d62f868ae30fe90f17fa3df8c9595c8a013958a25c49dd3370d6a8abaad50").read_text()
    node, = (x for x in ast.parse(source).body if isinstance(x, ast.FunctionDef) and x.name == "load")
    tagged = once(ast.get_source_segment(source, node), 'h.header["CCDCHIP"]==2', 'h.header["CCDCHIP"]==1')
    namespace = engine["load"].__globals__
    exec(compile(tagged, str(ENGINE), "exec"), namespace)
    engine["load"] = namespace["load"]
    pam = root / "BKL046-F656N-NGC6440-qualifica-UVIS1-20261205" / "UVIS1wfc3_map.fits"
    pixels = fits.getdata(pinned(pam, "308c90ce013750b1857450386e2002a092d3d69342351e3fa80e4115ee5d62cc"))
    if pixels.shape != (2051, 4096):
        raise ValueError("Unexpected PAM dimensions")
    return pixels


def main():
    chip, astropy_dir, report_path = sys.argv[1:]
    chip_number = int(chip)
    if chip_number not in (1, 2):
        raise ValueError("Detector not supported")
    selected = json.loads(pinned(HERE / "selezione-pre-pixel.json", SELECTION_PIN).read_bytes())
    inputs = json.loads(pinned(HERE / "ingressi.json", INPUT_PIN).read_bytes())
    registration = json.loads(pinned(HERE / "gruppi.json", REGISTRATION_PIN).read_bytes())
    gaia = pinned(FIRST / "gaia-response.json", GAIA_PIN)
    if inputs["selectionSha256"] != SELECTION_PIN or [x["root"] for x in inputs["files"]] != selected["selected"]:
        raise ValueError("Input binding differs")
    if selected["datesDisjointFromPriorPair"]:
        raise ValueError("Temporal scope differs")
    anchors = registration["chips"][chip_number - 1]
    if (anchors["chip"] != chip_number or anchors["trainingShiftXY"] != anchors["heldShiftXY"]
            or anchors["heldScoreAtTrainingPeak"] != anchors["heldScoreAtWcsPeak"]):
        raise ValueError("Agreement with original WCS no longer established")

    manifest = dict(gaiaSha256=GAIA_PIN, files=[
        row | {"file": f'{row["root"]}-flc.fits'} for row in inputs["files"]
    ])
    manifest_pin = write_json(HERE / "ingressi-fotometria.json", manifest)
    protocol = dict(schema=f"BKL046_SN1987A_SECOND_F656N_UVIS{chip}_V1", program=13401,
                    pairs=[selected["selected"]], minimumPerGroup=20,
                    selectionSha256=SELECTION_PIN, registrationSha256=REGISTRATION_PIN,
                    gaiaSha256=GAIA_PIN, originalWCS=True)
    protocol_pin = write_json(HERE / f"protocollo-fotometria-UVIS{chip}.json", protocol)
    source = pinned(METHOD, METHOD_PIN).read_text(encoding="utf-8")
    replacements = {
        "cc09fc6c1b1923c6047379e3ebc10724494a197bf7d592b97bdab41931a10817": protocol_pin,
        "len(set(all_ids))!=4": "len(set(all_ids))!=2",
        'len({row["date"] for row in headers.values()})!=4': 'len({row["date"] for row in headers.values()})!=2',
        "sharedVerificationStars=len(verification_ids[0]&verification_ids[1])": "sharedVerificationStars=None",
        'folder/"protocollo.json"': f'folder/"protocollo-fotometria-UVIS{chip}.json"',
        'folder/"ingressi.json"': 'folder/"ingressi-fotometria.json"',
        'folder/"gaia-response.json"': "GAIA_CATALOG",
    }
    if chip_number == 1:
        replacements.update({
            'pam=fits.getdata(engine["checked"](root/"BKL046-SPCC-NGC1850-fotometria-v669/UVIS2wfc3_map.fits",p["PAM"]))':
                "pam=install_uvis1(fits,root,engine)",
            'models=method["evaluate"](rows,calibration["parameters"])': "models={},coverageEvaluated=False",
        })
    for old, new in replacements.items():
        source = once(source, old, new)
    sys.path.insert(0, str(ROOT / "BKL046-F656N-NGC6440-pairability-20261204" / "runtime-scipy"))
    sys.argv = [str(METHOD), str(ROOT), astropy_dir]
    scope = dict(__name__="sn1987a_second_pair", GAIA_CATALOG=gaia, install_uvis1=install_uvis1)
    exec(compile(source, str(METHOD), "exec"), scope)
    with redirect_stdout(io.StringIO()) as buffer, warnings.catch_warnings():
        warnings.filterwarnings("ignore", category=scope["FITSFixedWarning"])
        scope["main"](ROOT, HERE)
    report = json.loads(buffer.getvalue())
    if [row["exposures"] for row in report["results"]] != protocol["pairs"]:
        raise ValueError("Final pair differs from frozen selection")
    report.update(detectorChip=chip_number, selectionSha256=SELECTION_PIN,
                  registrationSha256=REGISTRATION_PIN, manifestSha256=manifest_pin,
                  sourceMethodSha256=METHOD_PIN, originalWCS=True, datesDisjointFromPriorPair=False,
                  photometricRulesUnchanged=True, nativeExecutions=0)
    write_json(Path(report_path), report)
    print(json.dumps(report["results"], sort_keys=True), flush=True)


if __name__ == "__main__":
    main()