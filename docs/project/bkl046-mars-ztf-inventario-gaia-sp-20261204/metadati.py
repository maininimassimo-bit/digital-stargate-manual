from hashlib import sha256
import json
from pathlib import Path
from struct import unpack
import sys
import xml.etree.ElementTree as ET


def main(catalog, output):
    items = []
    previous_end = None
    for index in range(1, 5):
        leaf = f"gdr3sp-1.0.0-s-{index:02}.xpsd"
        with (catalog / leaf).open("rb") as f:
            magic, length, reserved = unpack("<8sII", f.read(16))
            if magic != b"XPSD0100" or reserved != 0 or not 1 <= length <= 1048576:
                raise ValueError(f"Unexpected XPSD header: {leaf}")
            raw = f.read(length)
        if len(raw) != length:
            raise ValueError(f"Truncated XPSD XML: {leaf}")
        tree = ET.fromstring(raw)
        config = {el.tag.rsplit("}", 1)[-1]: el for el in tree}
        metadata = {el.tag.rsplit("}", 1)[-1]: el.text for el in config["Metadata"]}
        if metadata["DatabaseIdentifier"] != "GaiaDR3SP" or metadata["DatabaseVersion"] != "1.0.0":
            raise ValueError(f"Unexpected Gaia release: {leaf}")
        data = config["Data"].attrib
        a, b = map(float, data["magnitudeRange"].split(","))
        if a >= b or (previous_end is not None and a != previous_end):
            raise ValueError(f"Ranges do not join: {leaf}")
        previous_end = b
        encoding = dict(field.split("=", 1) for field in data["parameters"].split(","))
        if encoding != dict(spectrumStart="336", spectrumStep="2", spectrumCount="343", spectrumBits="8"):
            raise ValueError(f"Spectrum metadata differs: {leaf}")
        items.append(dict(name=leaf, xmlHeaderSha256=sha256(raw).hexdigest(),
                          archiveMagnitudeRange=[a, b],
                          listedSources=int(config["Statistics"].get("totalSources"))))
    summary = dict(schema="BKL046_GAIA_SMALL_SET_XPSD_HEADERS_V1", catalog="GaiaDR3SP",
                   release="1.0.0", files=items, totalListedSources=sum(row["listedSources"] for row in items),
                   sourceCoverageAtTargetVerified=False, pixInsightStarted=False)
    with output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(summary, f, sort_keys=True, indent=2)
        f.write("\n")


if __name__ == "__main__":
    main(*(Path(x) for x in sys.argv[1:]))
