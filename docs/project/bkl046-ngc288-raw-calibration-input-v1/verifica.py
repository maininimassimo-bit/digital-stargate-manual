from contextlib import ExitStack
from hashlib import file_digest, sha256
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile, ZIP_STORED
import json
import sys

sys.path.insert(0, r"O:\BKL046-ACS-WFC-runtime-7.2.0")
from astropy.io import fits

base = Path(__file__).resolve().parent
previous = Path(r"O:\BKL046-NGC288-saturazione-riferimenti-v1\replay-H")
controls = json.loads((base / "posizioni.json").read_bytes())
manifest = json.loads((base / "manifest.json").read_bytes())
expected = manifest["files"]
extras = ("manifest.json", "posizioni.json", "acquisizione.py", "verifica.py")


def verify(open_member):
    for name, record in expected.items():
        with open_member(name) as stream:
            assert file_digest(stream, "sha256").hexdigest() == record["sha256"], name
            assert stream.tell() == record["bytes"], name
    result = []
    for root, exposure in sorted(manifest["exposures"].items()):
        flc_path = previous / f"{root}_flc.fits"
        with flc_path.open("rb") as stream:
            assert file_digest(stream, "sha256").hexdigest() == exposure["calibratedSha256"]
        with open_member(f"{root}_raw.fits") as stream:
            data = stream.read()
        with fits.open(BytesIO(data), memmap=False) as raw, fits.open(flc_path, memmap=False) as flc:
            assert raw[0].header["ROOTNAME"] == flc[0].header["ROOTNAME"]
            assert raw[0].header["EXPTIME"] == flc[0].header["EXPTIME"] == 10.0
            assert not raw[0].header["SUBARRAY"] and not flc[0].header["SUBARRAY"]
            for control in controls:
                sample, = [s for s in control["short"] if s["root"] == root]
                chip = sample["chip"]
                sci, = [h for h in raw if h.name == "SCI" and h.header["CCDCHIP"] == chip]
                trimmed, = [h for h in flc if h.name == "SCI" and h.header["CCDCHIP"] == chip]
                for h in (sci, trimmed):
                    assert all(h.header[k] == 1 for k in ("LTM1_1", "LTM2_2"))
                    assert all(h.header.get(k, 0) == 0 for k in ("LTM1_2", "LTM2_1"))
                x, y = sample["peakXY"]
                dx, dy = (sci.header[k] - trimmed.header[k] for k in ("LTV1", "LTV2"))
                assert dx.is_integer() and dy.is_integer()
                rx, ry = x + int(dx), y + int(dy)
                assert 0 <= rx < sci.header["NAXIS1"] and 0 <= ry < sci.header["NAXIS2"]
                raw_dq = raw["DQ", sci.ver]
                assert raw_dq.data is None and raw_dq.header["PIXVALUE"] == 0
                flag = int(flc["DQ", trimmed.ver].data[y, x])
                assert flag == sample["peakFlag"] and flag & 4096
                result.append(dict(root=root, chip=chip, gaiaDR3=control["gaiaDR3"],
                                   flcXY=[x, y], rawXY=[rx, ry],
                                   rawCounts=int(sci.data[ry, rx]), rawDqConstant=0, flcDq=flag))
    assert len(result) == 24
    return dict(calibrationExecuted=False, shortPhotometryQualified=False,
                filesVerified=len(expected), samples=result)


def main():
    first = verify(lambda name: (base / name).open("rb"))
    assert len(expected) == 20
    report = base / "riscontro.json"
    report.write_text(json.dumps(first, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    names = tuple(sorted(expected)) + extras + (report.name,)
    archive = base / "NGC288-RAW-riferimenti.zip"
    with ZipFile(archive, "x", compression=ZIP_STORED) as package:
        for name in names:
            package.write(base / name, name)
    with archive.open("rb") as stream:
        digest = file_digest(stream, "sha256").hexdigest()
    custody = Path(r"U:\coordinatore-r4-bkl046") / f"DSG-Shared-BKL046-NGC288-RAW-riferimenti-{digest[:12]}"
    custody.mkdir()
    saved = custody / archive.name
    with archive.open("rb") as src, saved.open("xb") as dst:
        for chunk in iter(lambda: src.read(4 * 1024 * 1024), b""):
            dst.write(chunk)
    with saved.open("rb") as stream:
        assert file_digest(stream, "sha256").hexdigest() == digest
    with ZipFile(saved) as package:
        assert package.namelist() == list(names)
        for name in extras + (report.name,):
            assert package.read(name) == (base / name).read_bytes(), name
        assert verify(package.open) == first
    print(json.dumps(dict(archive=str(saved), sha256=digest, verified=len(expected), samples=len(first["samples"])), ensure_ascii=True))


if __name__ == "__main__":
    main()
