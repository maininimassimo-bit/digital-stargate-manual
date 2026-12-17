import hashlib
import itertools
import json
from pathlib import Path
import struct
import sys
import xml.etree.ElementTree as ET
import zipfile


PATTERNS = ("RGGB", "GRBG", "GBRG", "BGGR")
LEVELS = {"R": 13/128, "G": 31/128, "B": 71/128}
SIZE = 16
NS = "http://www.pixinsight.com/xdrz"
CASES = ("distinct", "repeated", "weighted")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def fits(planes, pattern=None):
    cards = ["SIMPLE  =                    T", "BITPIX  =                  -32",
             f"NAXIS   = {2 if len(planes) == 1 else 3:20d}",
             f"NAXIS1  = {SIZE:20d}", f"NAXIS2  = {SIZE:20d}"]
    if len(planes) == 3:
        cards += ["NAXIS3  =                    3"]
    if pattern:
        cards += [f"BAYERPAT= '{pattern}'", "XBAYROFF=                    0",
                  "YBAYROFF=                    0"]
    cards += ["END"]
    header = "".join(card.ljust(80) for card in cards).encode("ascii")
    values = tuple(itertools.chain.from_iterable(planes))
    data = struct.pack(f">{len(values)}f", *values)
    return header.ljust(2880, b" ") + data.ljust((len(data)+2879)//2880*2880, b"\0")


def sidecar(stem, pattern, dx, dy, weight):
    root = ET.Element("xdrz", {"xmlns": NS, "version": "1.1"})
    ET.SubElement(root, "CreationTime").text = "2026-12-03T00:00:00Z"
    ET.SubElement(root, "SourceImage").text = f"{stem}-rgb.fits"
    ET.SubElement(root, "CFASourceImage", pattern=pattern).text = f"{stem}-cfa.fits"
    ET.SubElement(root, "ReferenceGeometry", width=str(SIZE), height=str(SIZE), numberOfChannels="3")
    ET.SubElement(root, "AlignmentOrigin", x="0", y="0")
    # Encode reference-to-detector direction. A native direction control
    # must confirm this convention before interpreting comparisons.
    ET.SubElement(root, "AlignmentMatrix").text = f"1,0,{-dx/4},0,1,{-dy/4},0,0,1"
    for key, text in (("LocationEstimates", "0,0,0"), ("ReferenceLocation", "0,0,0"),
                      ("ScaleFactors", "1,1,1"), ("Weights", ",".join([str(weight)]*3))):
        ET.SubElement(root, key).text = text
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def check_images(archive, pattern, frame, rgb, mono):
    stem = f"frame-{frame:02d}"
    for kind, array in (("rgb", rgb), ("cfa", mono)):
        raw = archive.read(f"{pattern}/{stem}-{kind}.fits")
        if len(raw) % 2880 or not raw.startswith(b"SIMPLE") or b"END" not in raw[:2880]:
            raise ValueError(f"Bad FITS framing: {stem}-{kind}")
        if kind == "cfa" and f"BAYERPAT= '{pattern}'".encode("ascii") not in raw[:2880]:
            raise ValueError("Missing or wrong Bayer keyword")
        values = tuple(itertools.chain.from_iterable(array))
        if struct.unpack_from(f">{len(values)}f", raw, 2880) != values:
            raise ValueError("FITS sample readback differs")


def main():
    directory, reference = map(Path, sys.argv[1:])
    raw = reference.read_bytes()
    if digest(raw) != "d4246fde2bb2c277f7f39188e68686e94ccba141684dfc24dbc29287afe6355b":
        raise ValueError("Frozen reference changed")
    expected = json.loads(raw)
    offsets = expected["offsetQuarterPixels"]
    if tuple(expected["cases"]) != PATTERNS or len(offsets) != 16:
        raise ValueError("Reference scope changed")
    files = {"reference.json": raw}
    rgb = [[value]*(SIZE*SIZE) for value in LEVELS.values()]
    mono_by_pattern = {}
    for pattern in PATTERNS:
        mono = [[LEVELS[pattern[(y % 2)*2+x % 2]]
                 for y, x in itertools.product(range(SIZE), repeat=2)]]
        mono_by_pattern[pattern] = mono
        for frame, (dx, dy) in enumerate(offsets):
            stem = f"frame-{frame:02d}"
            files[f"{pattern}/{stem}-rgb.fits"] = fits(rgb)
            files[f"{pattern}/{stem}-cfa.fits"] = fits(mono, pattern)
            for case in CASES:
                x, y = offsets[0] if case == "repeated" else (dx, dy)
                weight = frame+1 if case == "weighted" else 1
                files[f"{pattern}/{stem}-{case}.xdrz"] = sidecar(stem, pattern, x, y, weight)
    pins = {name: digest(raw) for name, raw in sorted(files.items())}
    manifest = dict(schema="BKL046_CFA_SQUARE_DROP_INPUTS_V1", files=pins,
                    transformConventionRequiresNativeControl=True,
                    masksMaterialized=False, nativeExecutions=0)
    files["manifest.json"] = (json.dumps(manifest, indent=2) + "\n").encode()
    package = directory / "ingressi.zip"
    with zipfile.ZipFile(package, "x") as archive:
        for name, payload in sorted(files.items()):
            info = zipfile.ZipInfo(name, (2026, 12, 3, 0, 0, 0))
            archive.writestr(info, payload, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)

    ns = {"x": NS}
    with zipfile.ZipFile(package, "r") as archive:
        if sorted(archive.namelist()) != sorted(files):
            raise ValueError("Archive inventory differs")
        for name, pin in pins.items():
            if digest(archive.read(name)) != pin:
                raise ValueError(f"Archive member differs: {name}")
        for pattern in PATTERNS:
            for frame, offset in enumerate(offsets):
                check_images(archive, pattern, frame, rgb, mono_by_pattern[pattern])
                for case in CASES:
                    stem = f"frame-{frame:02d}"
                    root = ET.fromstring(archive.read(f"{pattern}/{stem}-{case}.xdrz"))
                    cfa = root.find("x:CFASourceImage", ns)
                    if cfa.attrib["pattern"] != pattern or cfa.text != f"{stem}-cfa.fits":
                        raise ValueError("CFA source binding differs")
                    if root.findtext("x:SourceImage", namespaces=ns) != f"{stem}-rgb.fits":
                        raise ValueError("RGB source binding differs")
                    m = tuple(map(float, root.findtext("x:AlignmentMatrix", namespaces=ns).split(",")))
                    want_dx, want_dy = offsets[0] if case == "repeated" else offset
                    if m != (1, 0, -want_dx/4, 0, 1, -want_dy/4, 0, 0, 1):
                        raise ValueError("Translation differs")
                    w = tuple(map(int, root.findtext("x:Weights", namespaces=ns).split(",")))
                    if w != (frame+1 if case == "weighted" else 1,)*3:
                        raise ValueError("Weight vector differs")
    report = dict(archiveSha256=digest(package.read_bytes()), fits=128, sidecars=192,
                  members=len(files), patterns=list(PATTERNS), cases=list(CASES),
                  productionStaging=False, nativeExecutions=0)
    with (directory / "riscontro.json").open("x", encoding="utf-8", newline="\n") as out:
        json.dump(report, out, indent=2)
        out.write("\n")


if __name__ == "__main__":
    main()
