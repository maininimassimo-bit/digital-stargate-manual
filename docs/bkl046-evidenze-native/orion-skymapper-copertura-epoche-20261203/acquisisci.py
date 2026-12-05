from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import sys
from urllib.parse import parse_qs, urlparse
from urllib.request import urlopen


def fetch(item):
    label, row, kind = item
    url = row["get_" + kind]
    parsed = urlparse(url)
    fmt = parse_qs(parsed.query)
    image = row["unique_image_id"]
    if (parsed.scheme, parsed.hostname, parsed.path) != (
        "https", "api.skymapper.nci.org.au", "/public/siap/dr4/get_image"
    ) or fmt.get("image") != [image] or fmt.get("format") != [kind]:
        raise ValueError(f"Unexpected asset URL for {label}")
    with urlopen(url, timeout=16) as response:
        raw = response.read(8*1024*1024+1)
    if len(raw) > 8*1024*1024 or len(raw) % 2880 or not raw.startswith(b"SIMPLE  ="):
        raise ValueError(f"Missing FITS block structure for {label} {kind}")
    cards = {}
    for i in range(0, min(len(raw), 80*400), 80):
        key = raw[i:i+8].decode("ascii").strip()
        if key == "END":
            break
        if raw[i+8:i+10] == b"= ":
            cards[key] = raw[i+10:i+80].decode("ascii").split("/")[0].strip().strip("'").strip()
    else:
        raise ValueError(f"Missing FITS END for {label} {kind}")
    shape = [int(cards["NAXIS1"]), int(cards["NAXIS2"])]
    if not all(n > 0 for n in shape):
        raise ValueError(f"Invalid image dimensions: {label}")
    data_bytes = shape[0] * shape[1] * abs(int(cards["BITPIX"])) // 8
    padded_header = ((i+80+2879)//2880)*2880
    if len(raw) < padded_header + data_bytes:
        raise ValueError(f"Truncated pixel array: {label}")
    if kind == "fits":
        if cards["FILTER"] != "r" or abs(float(cards["MJD-OBS"]) - row["mjd_obs"]) > 1e-8:
            raise ValueError(f"Image metadata mismatch: {label}")
    file = f"{label}-{image}-{kind}.fits"
    return dict(label=label, image=image, kind=kind, source=url, file=file,
                sha256=sha256(raw).hexdigest(), bytes=len(raw), shape=shape), raw


def main():
    directory = Path(sys.argv[1])
    raw = (directory / "riscontro.json").read_bytes()
    reports = json.loads(raw)["queries"]
    requests = []
    for query in reports:
        label = query["label"]
        epochs = {
            "center": ("20191105170223",),
            "outer-10": ("20191105170223",),
            "outer-12": ("20191105170223",),
            "outer-20": ("20161127150000", "20191105170223"),
        }.get(label, ())
        for epoch in epochs:
            row, = [r for r in query["rows"] if r["unique_image_id"].split("-")[0] == epoch]
            requests.extend((label, row, kind) for kind in ("fits", "mask"))
    with ThreadPoolExecutor(max_workers=4) as executor:
        results = list(executor.map(fetch, requests))
    details = []
    for info, payload in results:
        details.append(info)
        with (directory / info["file"]).open("xb") as f:
            f.write(payload)
    report = dict(schema="BKL046_ORION_SKYMAPPER_PATCH_ASSETS_V1",
                  queryReportSha256=sha256(raw).hexdigest(), assets=details,
                  control="FITS blocks, dimensions, payload size and science FILTER/MJD; no WCS or mask sampling yet")
    with (directory / "acquisizione.json").open("x", encoding="utf-8", newline="\n") as f:
        json.dump(report, f, indent=2)
        f.write("\n")
    print(len(details), sum(it["bytes"] for it in details))


if __name__ == "__main__":
    main()

