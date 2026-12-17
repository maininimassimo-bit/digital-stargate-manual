import json
from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory

from importa import canonical_directory, digest, ingest


dependencies = Path(__file__).resolve().parent.parent / "BKL051-QHY695A-Tempi-FITS-UTC-20261210"
sys.path.insert(0, str(dependencies))
try:
    fixture = runpy.run_path(str(dependencies / "collauda.py"))
finally:
    sys.path.remove(str(dependencies))
start, end, camera = (fixture[key] for key in ("START", "END", "CAMERA_PIN"))

with TemporaryDirectory(prefix="qhy695a-import-") as work:
    source, h, k = (Path(work) / leaf for leaf in ("eagle", "h", "k"))
    for folder in (source, h, k):
        folder.mkdir()
    for index, seconds in enumerate((.02, .15, .40, .85, 1.10, 1.30)):
        for kind in ("FLAT", "DARK"):
            signal = 500 + (round(min(seconds, 1) * 60000) if kind == "FLAT" else 0)
            for seq in range(2):
                fixture["make_frame"](source, f"{kind}-{index}-{seq}.fits", kind, seconds, signal,
                                      "2026-01-02T10:00:00.123", seq=seq)
    original = {file.name: digest(file) for file in source.iterdir()}
    args = (source, h, k, camera, start, end, .001)
    report = ingest(*args)
    assert report == ingest(*args)
    assert report["copiesVerified"] == 2 and report["verifiedFITS"] == 24
    for root in (h, k):
        final = root / report["batch"]
        assert list(root.iterdir()) == [final]
        assert {file.name: digest(file) for file in final.glob("*.fits")} == original
    changed = k / report["batch"] / "pilota.zip"
    changed.write_bytes(b"altered")
    fixture["refusal"]("EAGLE_EXISTING_DIGEST", lambda: ingest(*args))
    assert changed.read_bytes() == b"altered"
    assert {file.name: digest(file) for file in source.iterdir()} == original

archive_h, archive_k = map(Path, sys.argv[1:])
assert not canonical_directory(archive_h).samefile(canonical_directory(archive_k))
print(json.dumps({"syntheticFitsVerified": 24, "copiesVerified": 2, "repeatReused": True,
                  "alteredCopyRejected": True, "sourcePreserved": True,
                  "physicalRootsResolved": 2, "physicalWriteTest": False, "actualEagleFITS": False}))
