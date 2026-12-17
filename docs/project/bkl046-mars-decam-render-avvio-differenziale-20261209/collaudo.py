"""Verify rendering and paths without persisting an executable startup script."""

from copy import deepcopy
from hashlib import file_digest, sha256
import json
from pathlib import Path
import subprocess
import sys

from render import (DESCRIPTOR_SHA, K_ARCHIVE, LIBRARY_SHA, OPERATION, PI, PLAN_SHA,
                    REVIEW_SHA, expected_material, pinned, render)


ROOT = Path(__file__).resolve().parent.parent
NODE = r"C:\Program Files\DSG-MARS-v12-Signer\node.exe"
REFERENCE = Path("O:/BKL046-MARS-DECam-descrittore-Gaia-v3/descrittore-candidato-Gaia-v3.json")


def main(output):
    plan_file = ROOT / "BKL046-MARS-DECam-Piano-Differenziale-20261209/piano.json"
    library_file = ROOT / "BKL046-MARS-DECam-Ingresso-Nativo-Differenziale-20261209/finali/libreria.js"
    review_file = ROOT / "BKL046-MARS-DECam-Fascicolo-Differenziale-20261209/finali/soggetto.json"
    plan = json.loads(pinned(plan_file, PLAN_SHA))
    pinned(library_file, LIBRARY_SHA)
    pinned(review_file, REVIEW_SHA)
    descriptor = json.loads(pinned(REFERENCE, DESCRIPTOR_SHA))
    assets = K_ARCHIVE / "BKL046-MARS-DECam-Custodia-FITS-20261209"
    h = Path("U:/coordinatore-r4-bkl046")
    mars = h / "MARS-DR2-download" / plan["mars"]["leaf"]
    gaia = h / "Gaia-DR3-SP-PixInsight-small-1.0.0"
    material = expected_material(plan, descriptor, assets, mars, gaia)
    for row in material["fits"].values():
        file = Path(row["path"])
        if file.stat().st_size != row["byteLength"]:
            raise ValueError("Actual archived FITS length differs")
        with file.open("rb") as stream:
            if file_digest(stream, "sha256").hexdigest() != row["sha256"]:
                raise ValueError("Actual archived FITS bytes differ")
    for row in [material["mars"], *material["gaia"]]:
        if Path(row["path"]).stat().st_size != row["byteLength"]:
            raise ValueError("Actual catalog length differs")
    modules = ("PixInsight.exe", "Qt6Core.dll", "Gaia-pxm.dll", "MultiscaleProcessing-pxm.dll", "ImageCalibration-pxm.dll")
    for name in modules:
        pinned(PI.parent / name, descriptor["runtime"][name]["sha256"])
    reservation = "a0a00000-0000-0000-0000-000000000001"
    scope = {"operation": OPERATION, "reservation": reservation, "session": 2, "request": "fixture-request"}
    authority = {key: scope[key] for key in ("operation", "reservation", "session")} | {
        "currentSha256": "1"*64, "activeSha256": "2"*64, "originalSha256": "3"*64,
        "guardianPid": 111, "parentPid": 222, "callerPid": 333, "parentFiletime": "134401234567890001",
        "descriptorSha256": PLAN_SHA,
    }
    invocations = {arm: "fixture-" + arm for arm in plan["armOrder"]}
    kwargs = dict(plan_file=plan_file, library_file=library_file, review_file=review_file,
                  previous_descriptor=REFERENCE, scope=scope, authority=authority, nonce="8"*32,
                  invocations=invocations, directory=Path("O:/fixture") / reservation,
                  scratch=K_ARCHIVE / "decam-scratch" / reservation, assets=assets, mars=mars, gaia=gaia,
                  held_material=material, profile={"catalogSha256": "4"*64,
                      "configuredGaiaSha256": plan["configuredGaiaSha256"],
                      "filterExports": {"baselineCatalogSha256": "5"*64, "readbackCatalogSha256": "4"*64}})
    result = render(**kwargs)
    if render(**kwargs) != result:
        raise ValueError("Rendering is not deterministic")
    payload = result["payload"]
    subprocess.run([NODE, "--check", "-"], input=payload.split(b"\n", 1)[1], check=True, timeout=15)
    bound = json.loads(payload.rsplit(b"\nrunDecamDifferentialEntry(", 1)[1].removesuffix(b");\n"))
    for arm, stage in bound["plan"]["stages"].items():
        if (stage["spfc"]["inputFits"] != material["fits"][arm]["path"]
                or stage["mgc"]["databaseTable"] != [[True, material["mars"]["path"]]]
                or not stage["mgc"]["outputXisf"].startswith("O:/fixture/")):
            raise ValueError("Rendered stage storage differs")
    if set(result["launcher"]["tempEnvironment"].values()) != {str(kwargs["scratch"])}:
        raise ValueError("The launch environment does not bind scratch to K")
    if sha256(payload).hexdigest() != result["mandateTarget"]["entrySha256"]:
        raise ValueError("Launch mandate digest differs")
    changed = deepcopy(material)
    changed["fits"]["gradientOnly"]["sha256"] = material["fits"]["original"]["sha256"]
    negative = (
        ({"held_material": changed}, "DECAM_RENDER_CUSTODY_MATERIAL"),
        ({"scratch": Path("O:/fixture") / reservation}, "DECAM_RENDER_WORK_DIRECTORIES"),
        ({"authority": dict(authority, descriptorSha256="9"*64)}, "DECAM_RENDER_SCOPE"),
        ({"invocations": dict(invocations, gradientOnly=invocations["original"])}, "DECAM_RENDER_INVOCATIONS"),
    )
    for changes, reason in negative:
        try:
            render(**(kwargs | changes))
        except ValueError as exc:
            if str(exc) != reason:
                raise
        else:
            raise AssertionError(f"Expected refusal: {reason}")
    report = {"stagesRendered": len(plan["armOrder"]), "installedRuntimeFilesVerified": len(modules),
              "archivedFitsVerified": len(material["fits"]), "catalogLengthsVerified": 5,
              "startupSyntaxVerified": True, "startupWritten": False, "negativeCases": len(negative),
              "fixtureAuthority": True, "launchAuthorized": False, "admissionRequested": False,
              "entrySha256": result["mandateTarget"]["entrySha256"],
              "bindingSha256": result["mandateTarget"]["bindingSha256"]}
    with output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(report, out, sort_keys=True, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
