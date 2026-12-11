"""Verify physical catalog bytes and the profile contract without starting PixInsight."""

from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import xml.etree.ElementTree as ET


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[:0] = [str(HERE), str(ROOT / "BKL046-MARS-DECam-Render-Avvio-Differenziale-20261209")]
from custodia import DifferentialMaterialCustody
from render import DESCRIPTOR_SHA, K_ARCHIVE, PI, PLAN_SHA, canon, expected_material, pinned


def module(path, pin):
    source = pinned(path, pin)
    namespace = {"__name__": path.stem, "__file__": str(path)}
    exec(compile(source, str(path), "exec"), namespace)
    return namespace


def digest(raw):
    return sha256(raw).hexdigest()


def exercise_profile(plan, descriptor):
    verifier = module(Path("O:/BKL046-MARS-DECam-profilo-XSPD-20261203/verifica.py"),
                      "bc6d42c7ad354aa4f347223deef067c3c4655a1f250bd7c3b7de4a506741c88e")
    old = ROOT / "BKL046-MARS-DECam-profilo-Gaia-XSPD-20261203"
    settings_raw = pinned(old / "settings-candidata.json", plan["settingsSha256"])
    settings = json.loads(settings_raw)
    assert digest(canon(settings["gaiaDr3Sp"])) == plan["configuredGaiaSha256"]
    expected_gaia = [dict(name=r["name"], size=r["byteLength"], sha256=r["sha256"])
                     for r in descriptor["gaiaDr3Sp"]]
    assert settings["gaiaDr3Sp"] == expected_gaia
    expected = descriptor["spectralBinding"]
    assert settings["spectralBinding"] == expected
    fragment = pinned(old / "decam-fragment.xspd", expected["spectralFragmentSha256"])
    source = verifier["source_csv"]()
    assert digest(source) == expected["responseCsvSha256"]
    factory_path = PI.parent.parent / "library/filters.xspd"
    factory = pinned(factory_path, verifier["FACTORY"])
    curve = verifier["implementation"]()
    assert verifier["check_baseline"](factory, factory, fragment, source, curve) is True
    model = ET.fromstring(factory)
    model.append(next(ET.fromstring(fragment).iter(curve["FILTER"])))
    simulated_export = ET.tostring(model)
    proof = verifier["check_exports"](factory, factory, simulated_export, fragment, source, curve)
    assert {key: proof[key] for key in expected} == expected
    assert factory == pinned(factory_path, verifier["FACTORY"])
    return dict(settingsSha256=digest(settings_raw), configuredGaiaSha256=plan["configuredGaiaSha256"],
                installedFactorySha256=digest(factory), fragmentSha256=digest(fragment), filterProof=proof,
                simulatedFilterExport=True, nativeGaiaConfigured=False)


WITNESS = """
import json
import os
from pathlib import Path
import sys
rows = []
for leaf in sys.argv[1:]:
    path = Path(leaf)
    with path.open('rb') as stream:
        assert stream.read(1)
    try:
        with path.open('r+b'):
            pass
    except OSError as error:
        assert error.winerror in (None,32) and error.errno == 13
        rows.append(path.name)
    else:
        raise AssertionError('Write access succeeded while custody is held')
print(json.dumps(dict(pid=os.getpid(), readAndWriteDenied=rows)), flush=True)
assert sys.stdin.readline().strip() == 'exit'
raise SystemExit(37)
"""


def main(output, package):
    plan = json.loads(pinned(ROOT / "BKL046-MARS-DECam-Piano-Differenziale-20261209/piano.json", PLAN_SHA))
    reference = Path("O:/BKL046-MARS-DECam-descrittore-Gaia-v3/descrittore-candidato-Gaia-v3.json")
    descriptor = json.loads(pinned(reference, DESCRIPTOR_SHA))
    profile = exercise_profile(plan, descriptor)
    loader = module(Path("O:/BKL046-MARS-DECam-Gaia-preflight-comune-v1/custodia_gaia.py"),
                    "8af29ef24395b2a8c3d053a9000eb4d4a4a86425ff953c50e9bce74f3ea1797d")
    safe_path, api = loader["load_windows_io"](package)
    archive = Path("U:/coordinatore-r4-bkl046")
    assets = K_ARCHIVE / "BKL046-MARS-DECam-Custodia-FITS-20261209"
    material = expected_material(plan, descriptor, assets, archive / "MARS-DR2-download" / plan["mars"]["leaf"],
                                 archive / "Gaia-DR3-SP-PixInsight-small-1.0.0")
    records = [*material["fits"].values(), *material["gaia"], material["mars"]]
    witness = None
    custody = DifferentialMaterialCustody(material, safe_path=safe_path, api=api, assert_scope=lambda: True)
    print("Verifica SHA-256 sotto custodia di 8 file fisici", file=sys.stderr, flush=True)
    custody.acquire()
    try:
        assert custody.check(material)
        paths = [row["path"] for row in records]
        witness = subprocess.Popen([sys.executable, "-I", "-S", "-B", "-c", WITNESS, *paths],
                                   stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        if witness.poll() is not None:
            raise RuntimeError("The custody witness ended early")
        try:
            custody.release(lambda: witness.poll() is not None)
        except ValueError as exc:
            assert str(exc) == "DECAM_PROFILE_MATERIAL_EXIT_UNPROVEN"
        else:
            raise AssertionError("Custody was released while the witness was live")
        stdout, _ = witness.communicate("exit\n", timeout=15)
        observed = json.loads(stdout)
        assert witness.returncode == 37 and observed["pid"] == witness.pid
        assert sorted(observed["readAndWriteDenied"]) == sorted(Path(path).name for path in paths)
        assert custody.check(material)
    finally:
        if witness is not None and witness.poll() is None:
            witness.kill()
            witness.wait(timeout=10)
        custody.release(lambda: witness is None or witness.poll() is not None)
    report = dict(host=os.environ["COMPUTERNAME"], records=records,
                  bytesVerified=sum(row["byteLength"] for row in records), profile=profile,
                  independentReadAndWriteDenial=len(paths), prematureReleaseRefused=True,
                  witnessExitCode=37, requestedR4Admission=False, pixInsightStarted=False)
    with output.open("x", encoding="ascii") as file:
        json.dump(report, file, indent=2, sort_keys=True)
        file.write("\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
