"""Acquire and verify the predefined expanded Orion DR2 mean cone."""
import csv
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import sys
from urllib.parse import urlencode, urlparse
from urllib.request import urlopen


def main(root):
    pin = "40148430c447c5050769222886ec53bd323317d80508bd98e0ac397b9de33d46"
    raw_plan = (root / "protocollo.json").read_bytes()
    if sha256(raw_plan).hexdigest() != pin:
        raise ValueError("Frozen acquisition protocol differs")
    plan = json.loads(raw_plan)
    endpoint = "https://catalogs.mast.stsci.edu/api/v0.1/panstarrs/dr2/mean.csv"
    params = dict(ra=plan["raDeg"], dec=plan["decDeg"], radius=plan["coneRadiusDeg"],
                  **plan["filters"], pagesize=plan["pageSize"], columns="["+",".join(plan["columns"])+"]")
    url = endpoint + "?" + urlencode(params)
    with urlopen(url, timeout=40) as response:
        if response.status != 200 or urlparse(response.geturl()).hostname != "catalogs.mast.stsci.edu":
            raise ValueError("Unexpected MAST response")
        raw = response.read(64 * 1024 * 1024 + 1)
    if len(raw) > 64 * 1024 * 1024:
        raise ValueError("Cone response exceeds bounded storage")
    reader = csv.DictReader(StringIO(raw.decode("utf-8-sig")))
    rows = list(reader)
    if reader.fieldnames != plan["columns"] or not 1 <= len(rows) < plan["pageSize"]:
        raise ValueError("Missing or potentially truncated PS1 cone response")
    ids = {row["objID"] for row in rows}
    if len(ids) != len(rows) or any(not item.isdigit() for item in ids):
        raise ValueError("PS1 identifiers missing or duplicated")
    with (root / "ps1-ampio.csv").open("xb") as file:
        file.write(raw)
    result = dict(schema="BKL046_ORION_PS1_EXPANDED_ACQUISITION_V1", protocolSha256=pin, query=url,
                  rows=len(rows), bytes=len(raw), catalogSha256=sha256(raw).hexdigest(), cap=plan["pageSize"])
    with (root / "acquisizione.json").open("x", encoding="utf-8", newline="\n") as writer:
        json.dump(result, writer, sort_keys=True, indent=2)
        writer.write("\n")
    print(json.dumps(result))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
