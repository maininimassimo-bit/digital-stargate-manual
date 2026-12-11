import importlib.util
import json
from pathlib import Path
import shutil
import sys
import tempfile


dest = Path(sys.argv[1])
root = Path(r"K:\DigitalStarGate\pixinsight-coordination-20261114-r1")
arc = Path(r"C:\Users\DSGSetup\Documents\Codex\2026-11-19\usa-computer-use-per-aprire-esplora\outputs\BKL-guardian-identity-integrazione-v4.zip")
spec = importlib.util.spec_from_file_location("verifica_r4", dest / "verifica-r4.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
result = module.verify(root, arc)

tests = {
    "CURRENT.json": "CURRENT_PIN",
    "MANIFEST-R4.json": "MANIFEST_PIN",
    "ARB-R4.md": "ARB_PIN",
    "RQ-R4.md": "RQ_PIN",
    "coordinator.py": "INSTALLED_MEMBER_PIN:coordinator.py",
    "original-parent-adapter.cjs": "INSTALLED_MEMBER_PIN:original-parent-adapter.cjs",
    "reviewed.zip": "REVIEWED_ARCHIVE_PIN",
}
with tempfile.TemporaryDirectory(prefix="BKL046-R4-ascendenza-", dir=dest) as folder:
    fixture = Path(folder)
    for name in tests:
        shutil.copyfile(arc if name == "reviewed.zip" else root / name, fixture / name)
    copy = fixture / "reviewed.zip"
    assert module.verify(fixture, copy) == result
    for name, expected in tests.items():
        target = fixture / name
        original = target.read_bytes()
        target.write_bytes(original + b"\x00")
        try:
            module.verify(fixture, copy)
        except ValueError as exc:
            assert str(exc) == expected, (name, exc)
        else:
            raise AssertionError(name)
        finally:
            target.write_bytes(original)

pins = {
    "dossierV9": (r"O:\BKL046-MARS-ZTF-Dossier-Lancio-v9-20261207\dossier\manifest.json", "3480b5414577dac4cf79985cfa6bdcd12b5f1ada832b4ebfd94a3c52d5367a10"),
    "staticPlanV9": (r"O:\BKL046-MARS-ZTF-Ingressi-Piano-v9-20261207\candidato\piano-statico.json", "974d8d14180eb65727b6d55805b705a0383fc10d8f3587df2f887ec869dccb12"),
    "planResolver": (r"O:\BKL046-MARS-ZTF-V9-Risolutore-Piano-20261207\risolvi.py", "72f392bad50210bc242fee41ab3992e6334bc0cc8ad307fbd235128246c1e7c4"),
    "inputCustody": (r"O:\BKL046-MARS-ZTF-V9-Custodia-Ingressi-20261207\custodia.py", "a1a3d55d500873d1d159a4ca5165ca4e7469df10fe3d532af0d282f638000ab9"),
    "isolatedCustodyEvidence": (r"O:\BKL046-MARS-ZTF-V9-Custodia-R4-20261207\riscontro.json", "13a9aa296935c6cc821d1092e3e88f76b72b68df8bb30a46d3269686c908b907"),
}
for name, (path, expected) in pins.items():
    module.read_pinned(Path(path), expected, name)
manifest = {
    **result,
    "schema": "BKL046_MARS_ZTF_V9_OFFLINE_R4_BINDING_V1",
    "host": "DSG-SHARED",
    "operation": "BKL046_MARS_ZTF_ORION_M20_PAIR_SPFC_MGC",
    "verifiedCandidateInputs": {name: expected for name, (_, expected) in pins.items()},
    "rejectedFixtureChanges": tests,
    "launcherComplete": False,
    "launcherReviewed": False,
    "nativeAuthority": False,
    "admissionRequested": False,
    "canonicalRegistryWritten": False,
}
with (dest / "manifest.json").open("x", encoding="utf-8", newline="\n") as out:
    json.dump(manifest, out, indent=2)
    out.write("\n")
print(json.dumps(manifest, indent=2))
