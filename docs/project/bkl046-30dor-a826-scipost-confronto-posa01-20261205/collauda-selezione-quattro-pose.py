"""Check that selected ESO pose identity and empty support survive comparison."""
from hashlib import file_digest
import json
from pathlib import Path
import subprocess
import sys
import tempfile

root, work, runtime = map(Path, sys.argv[1:])
sys.path.insert(0, str(runtime))
from astropy.io import fits

catalog = root/"BKL046-30Dor-A826-proiezione-IFU24-20261204"
poses = json.loads((catalog/"acquisizione.json").read_bytes())
counts = (14, 15, 5, 0)
command = [sys.executable, "-I", "-S", "-B", str(work/"confronta-posa01.py"),
           str(root), str(runtime)]
cases = []
with tempfile.TemporaryDirectory(prefix="A826-select-", dir=work) as temporary:
    archive = Path(temporary)
    cube = archive/"DATACUBE_FINAL.fits"
    receipt = archive/"riscontro-scipost.json"

    for pose, (item, expected) in enumerate(zip(poses, counts, strict=True), 1):
        output = archive/f"reference-{pose}.json"
        subprocess.run([*command, str(output), "--pose", str(pose)], check=True)
        archived = work/f"autoriscontro-posa{pose:02}.json"
        if output.read_bytes() != archived.read_bytes():
            raise ValueError(f"Self comparison differs for pose {pose}")
        result = json.loads(output.read_bytes())
        target = result["comparisons"]["target25"]
        if result["raw"] != item["raw"] or target["commonValid"] != expected:
            raise ValueError(f"Reference identity or centre support differs for pose {pose}")
        if expected == 0 and target["contrastSides1"]["difference"] != {"n": 0}:
            raise ValueError("Empty centre generated an estimate")
        cases.append({"raw": item["raw"], "targetSpaxels": expected})

    fourth = poses[3]
    with fits.open(catalog/fourth["name"], memmap=False) as hdus:
        hdus["DATA"].data[2] += 7.
        hdus.writeto(cube)
    with cube.open("rb") as stream:
        cube_sha = file_digest(stream, "sha256").hexdigest()
    proof = {"stage": poses[2]["raw"]+"_pst", "verifiedInputIfus": 24,
             "archiveContentVerified": True, "products": {cube.name: {"sha256": cube_sha}}}
    receipt.write_text(json.dumps(proof), encoding="utf-8")
    output = archive/"candidate.json"
    call = [*command, str(output), "--pose", "4", "--archive", str(archive)]
    wrong = subprocess.run(call, capture_output=True, text=True)
    if wrong.returncode == 0 or "Receipt does not bind" not in wrong.stderr or output.exists():
        raise ValueError("A third-pose receipt was accepted for the fourth pose")
    proof["stage"] = fourth["raw"]+"_pst"
    receipt.write_text(json.dumps(proof), encoding="utf-8")
    subprocess.run(call, check=True)
    result = json.loads(output.read_bytes())
    inner = result["comparisons"]["annulus1.5-6arcsec"]
    delta = inner["contrastSides1"]["difference"]["median"]
    if result["comparisons"]["target25"]["commonValid"] or abs(delta-7.) > .25:
        raise ValueError("Wrong annular perturbation or fabricated centre coverage")

report = {"selfCompared": cases, "wrongPoseReceiptRejected": True,
          "pose4AnnulusInjectedDelta": 7., "pose4AnnulusMeasuredDelta": delta,
          "pose4TargetSpaxels": 0, "nativeRecipeExecuted": False}
with (work/"collaudo-selezione-quattro-pose.json").open("x", encoding="utf-8", newline="\n") as out:
    json.dump(report, out, sort_keys=True, indent=2)
    out.write("\n")
print(json.dumps(report))
