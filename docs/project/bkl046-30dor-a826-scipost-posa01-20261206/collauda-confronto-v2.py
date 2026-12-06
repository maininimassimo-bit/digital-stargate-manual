from hashlib import file_digest
import json
from pathlib import Path
import subprocess
import sys
import tempfile

root, work, runtime = map(Path, sys.argv[1:])
sys.path.insert(0, str(runtime))
from astropy.io import fits

reference = root / "BKL046-30Dor-A826-proiezione-IFU24-20261204/S.MUSE.2016-07-13T13-44-52.373.fits"
results = {}
with tempfile.TemporaryDirectory(prefix="A826-OH-collaudo-", dir=work) as base:
    sandbox = Path(base)
    cube = sandbox / "DATACUBE_FINAL.fits"
    receipt = sandbox / "riscontro-scipost.json"
    cases = (
        ("identical", 0., 0., False, None),
        ("fluxDelta", 0., 7., False, None),
        ("fitsAliases", 0., 0., False, None),
        ("wrongDataScale", 0., 0., False, "Different or absent DATA/STAT units"),
        ("wrongStatScale", 0., 0., False, "Different or absent DATA/STAT units"),
        ("absentStat", 0., 0., False, "Different or absent DATA/STAT units"),
        ("spectralShift", .1, 0., False, "No direct spectral pairing"),
        ("changedBytes", 0., 0., True, "differs from archive receipt"),
        ("wrongStage", 0., 0., False, "Receipt does not bind"),
    )
    for name, shift, delta, bad_hash, error in cases:
        with fits.open(reference, memmap=False) as data:
            data["DATA"].header["CRVAL3"] += shift
            data["DATA"].data[2] += delta
            if name in {"fitsAliases", "wrongDataScale", "wrongStatScale"}:
                flux_power = -19 if name == "wrongDataScale" else -20
                variance_power = -39 if name == "wrongStatScale" else -40
                data["DATA"].header["BUNIT"] = f"10**({flux_power})erg.s**(-1).cm**(-2).angstrom**(-1)"
                data["STAT"].header["BUNIT"] = f"10**({variance_power})erg**2.s**(-2).cm**(-4).angstrom**(-2)"
            if name == "absentStat":
                del data["STAT"].header["BUNIT"]
            data.writeto(cube, overwrite=True)
        with cube.open("rb") as stream:
            checksum = file_digest(stream, "sha256").hexdigest()
        stage = "MUSE.2014-08-19T09:10:05.503_pst" if name != "wrongStage" else "MUSE.2014-08-19T09:21:26.136_pst"
        proof = {"stage": stage, "verifiedInputIfus": 24, "archiveContentVerified": True,
                 "products": {cube.name: {"sha256": "0"*64 if bad_hash else checksum}}}
        receipt.write_text(json.dumps(proof), encoding="utf-8")
        output = sandbox / (name + ".json")
        proc = subprocess.run([sys.executable, "-I", "-S", "-B", str(work/"confronta-posa01.py"),
                               str(root), str(runtime), str(output), "--archive", str(sandbox)],
                              capture_output=True, text=True)
        if error:
            if proc.returncode == 0 or error not in proc.stderr or output.exists():
                raise RuntimeError(f"Incorrect negative result for {name}: {proc.stderr}")
            results[name] = {"rejected": True}
            continue
        if proc.returncode:
            raise RuntimeError(proc.stderr)
        comparison = json.loads(output.read_bytes())["comparisons"]["target25"]
        value = comparison["contrastSides1"]["difference"]["median"]
        if abs(value-delta) > .05 or comparison["maskDisagreement"] or not comparison["commonValid"]:
            raise RuntimeError(f"Incorrect numerical result for {name}: {value}")
        results[name] = {"contrastDifferenceMedian": value, "commonSpaxels": comparison["commonValid"]}
with (work/"collaudo-contrasto-stage-canonico.json").open("x", encoding="utf-8", newline="\n") as out:
    json.dump({"scope":"archived data and synthetic candidate perturbations", "cases":results},out,sort_keys=True,indent=2)
    out.write("\n")
print(json.dumps(results))