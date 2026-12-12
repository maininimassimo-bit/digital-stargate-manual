import base64
import hashlib
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET
import zipfile


NS = "http://www.pixinsight.com/xdrz"
PATTERNS = ("RGGB", "GRBG", "GBRG", "BGGR")
SAMPLE = (3, 3)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read_pinned(path, pin):
    raw = path.read_bytes()
    if sha(raw) != pin:
        raise ValueError(f"Different input: {path.name}")
    return raw


def mask_data(root):
    mask = root.find(f"{{{NS}}}RejectionMap")
    if mask is None:
        raise ValueError("Missing mask")
    width, height, count = [int(mask.attrib[k]) for k in ("width", "height", "numberOfChannels")]
    arrays = [base64.b64decode(tag.text, validate=True) for tag in mask]
    if len(arrays) != count or any(len(row) != width*height for row in arrays):
        raise ValueError("Mask shape does not match XML declaration")
    return [(channel, index % width, index // width, flag)
            for channel, row in enumerate(arrays) for index, flag in enumerate(row) if flag]


def write_overlay(source, channel, flag):
    root = ET.fromstring(source)
    if root.find(f"{{{NS}}}RejectionMap") is not None:
        raise ValueError("Source has an existing mask")
    dims = root.find(f"{{{NS}}}ReferenceGeometry").attrib
    width, height = int(dims["width"]), int(dims["height"])
    mask = ET.SubElement(root, f"{{{NS}}}RejectionMap", dims)
    for plane in range(3):
        data = bytearray(width*height)
        if plane == channel:
            x, y = SAMPLE
            data[y*width + x] = flag
        ET.SubElement(mask, f"{{{NS}}}ChannelData").text = base64.b64encode(data).decode("ascii")
    encoded = ET.tostring(root, encoding="utf-8", xml_declaration=True)
    parsed = ET.fromstring(encoded)
    if mask_data(parsed) != [(channel, *SAMPLE, flag)]:
        raise ValueError("Wrong masked channel, pixel, or flag")
    parsed.remove(parsed.find(f"{{{NS}}}RejectionMap"))
    if ET.tostring(parsed) != ET.tostring(ET.fromstring(source)):
        raise ValueError("Overlay changed an existing XDRZ field")
    return encoded


def verify_overlay(data, source, chan, flag):
    root = ET.fromstring(data)
    if mask_data(root) != [(chan, *SAMPLE, flag)]:
        raise ValueError("Unexpected mask content on readback")
    root.remove(root.find(f"{{{NS}}}RejectionMap"))
    if ET.tostring(root) != ET.tostring(ET.fromstring(source)):
        raise ValueError("Readback changed unmasked fields")


def main():
    directory, inputs, historical = map(Path, sys.argv[1:])
    import io

    ET.register_namespace("", NS)
    signed = read_pinned(inputs, "195cea2c9a9d71601e2f8af49e9a799b4a8a3e5baf0d8609d73df84466aa3e11")
    old_mask = read_pinned(historical, "8a404d51d98984e580d6ffad3cca43973d7ad932821d9f80b8d33c0de63401f1")
    known = mask_data(ET.fromstring(old_mask))
    if known != [(1, 14, 7, 4)]:
        raise ValueError("Historical flag or ordering changed")
    flag = known[0][-1]
    overlays, entries, baselines = {}, [], {}
    with zipfile.ZipFile(io.BytesIO(signed)) as archive:
        frozen = json.loads(archive.read("reference.json"))
        for pattern in PATTERNS:
            source = f"{pattern}/frame-00-weighted.xdrz"
            raw = archive.read(source)
            expected = frozen["cases"][pattern]["omittedEffect"]
            actual_color = pattern[3]
            if expected != [[[7, 7], actual_color, 1]]:
                raise ValueError("Analytic oracle does not predict the intended one-cell omission")
            for arm, channel in (("matching", actual_color), ("nonmatching", "R" if actual_color != "R" else "B")):
                name = f"{pattern}/frame-00-weighted-{arm}.xdrz"
                index = "RGB".index(channel)
                overlays[name] = write_overlay(raw, index, flag)
                baselines[name] = (raw, index)
                entries.append(dict(
                    pattern=pattern, arm=arm, file=name, replaces=source,
                    unchangedFrames=[f"{pattern}/frame-{i:02d}-weighted.xdrz" for i in range(1,16)],
                    selectedColor=channel, sourceSha256=sha(raw), sha256=sha(overlays[name]),
                    expectedWeightDelta=expected if arm=="matching" else [],
                ))

    manifest = dict(schema="BKL046_CFA_SQUARE_DROP_REJECTION_OVERLAYS_V1",
                    baseArchiveSha256=sha(signed), rejectionFlag=flag,
                    assumedMapCoordinates="detector x/y before projection",
                    nativeExecutions=0, entries=entries)
    overlays["manifest.json"] = (json.dumps(manifest, indent=2) + "\n").encode()
    package = directory / "maschere.zip"
    with zipfile.ZipFile(package, "x") as archive:
        for name, payload in sorted(overlays.items()):
            info = zipfile.ZipInfo(name, (2026, 12, 3, 0, 0, 0))
            archive.writestr(info, payload, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    with zipfile.ZipFile(package) as archive:
        if sorted(archive.namelist()) != sorted(overlays):
            raise ValueError("Overlay archive inventory differs")
        for entry in entries:
            name = entry["file"]
            data = archive.read(name)
            if sha(data) != entry["sha256"]:
                raise ValueError("Overlay archive member differs")
            original, channel = baselines[name]
            verify_overlay(data, original, channel, flag)
    report = dict(archiveSha256=sha(package.read_bytes()), mappedOverlays=len(entries),
                  nativeExecutions=0, coordinateConventionQualified=False)
    with (directory / "riscontro.json").open("x", encoding="utf-8", newline="\n") as out:
        json.dump(report, out, indent=2)
        out.write("\n")


if __name__ == "__main__":
    main()
