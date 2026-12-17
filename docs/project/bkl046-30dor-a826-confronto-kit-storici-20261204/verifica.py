"""Compare the two verified public kits around the A826 production release."""
import hashlib
from io import BytesIO
import json
from pathlib import Path
import re
import sys
import tarfile

root, output = map(Path, sys.argv[1:])
kits = root / "BKL046-30Dor-A826-mappa-calibrazioni-20261204"
pins = {
    "1.6": "6c4715cd3e3a1a9986a319a256ccbbdb0d992931c8ada342c1de40635bed44d6",
    "1.6.2": "a4e3ad0074d4487e65631b539ae64efc950aab7a881b79f0ee8e97e6e7802a4a",
}
libraries = ("cpl-7.0.tar.gz", "wcslib-4.24.tar.bz2", "cfitsio3360.tar.gz",
             "fftw-3.3.4.tar.gz", "esorex-3.12.3.tar.gz")

def digest(data):
    return hashlib.sha256(data).hexdigest()

def read_package(version):
    name = f"muse-kit-{version}"
    blob = (kits / f"{name}.tar.gz").read_bytes()
    if digest(blob) != pins[version]:
        raise ValueError(f"Different public kit: {version}")
    with tarfile.open(fileobj=BytesIO(blob)) as archive:
        support = {lib: digest(archive.extractfile(f"{name}/{lib}").read()) for lib in libraries}
        payload = archive.extractfile(f"{name}/muse-{version}.tar.gz").read()
    with tarfile.open(fileobj=BytesIO(payload)) as archive:
        files = {}
        for member in archive:
            if member.isfile():
                name = member.name.split("/", 1)[1]
                if name in files:
                    raise ValueError(f"Duplicate tar member: {name}")
                files[name] = archive.extractfile(member).read()
    return support, files

support_left, left = read_package("1.6")
support_right, right = read_package("1.6.2")
if support_left != support_right:
    raise ValueError("Support libraries differ")
added = sorted(right.keys() - left.keys())
removed = sorted(left.keys() - right.keys())
changed = sorted(key for key in left.keys() & right.keys() if left[key] != right[key])
c_files = [key for key in added + removed + changed if key.endswith((".c", ".h"))]
log = (root / "BKL046-30Dor-A826-origine-e-archivio-20261204/pipeline-A826.log").read_bytes()
log_pin = "c2caec4efa2dd221b70891f1b3b0bd3e234b4c96b74d2f5f64e62d29a75a1b39"
if digest(log) != log_pin:
    raise ValueError("Different A826 log")
text = log.decode()
recipes = re.findall(r"(\w+): MUSE Instrument Pipeline v1\.6\.1\b", text)
direct = [f"recipes/{recipe}.c" for recipe in sorted(set(recipes))]
if len(recipes) != 11 or len(direct) != 4 or any(left[p] != right[p] for p in direct):
    raise ValueError("Unexpected A826 recipe roster")
combine = text[text.index("start processing MUSE.2014-08-19T09:10:05.503_tpl.ab"):]
if "--format=sdpCube" not in combine or "4 tables to be weighted using EXPTIME" not in combine:
    raise ValueError("Unexpected combine configuration")
dims = [int(n) for n in re.search(r"Output cube size (\d+) x (\d+) x (\d+)", combine).groups()]
size = float(re.search(r"Total size of 4 raw input frames\s*=\s*(\d+\.\d+) MB", combine)[1])
if b"v1.6.1 (2016-06-01)" not in right["NEWS"] or b"ABMAGLIM" not in right["NEWS"]:
    raise ValueError("Expected historical release note missing")
result = dict(
    kitPins=pins, historicalLogSha256=log_pin, matchedSupportLibraries=support_left,
    addedFiles=len(added), removedFiles=len(removed), changedFiles=len(changed),
    changedCOrHeaderFiles=c_files, sameRecipeSourceFiles=direct,
    originalRecipeInvocations=len(recipes), originalCombineOutput="sdpCube",
    originalPixelTableInputSizeMB=size, originalCubeShape=dims,
    exactHistoricalRuntimeVerified=False, recipeExecutions=0,
)
with output.open("xb") as file:
    file.write((json.dumps(result, indent=2, sort_keys=True) + "\n").encode())