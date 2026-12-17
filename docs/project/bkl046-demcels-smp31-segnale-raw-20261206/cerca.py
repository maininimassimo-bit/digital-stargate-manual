"""Find raw DECam parents for the three exact exposure numbers."""
import json
from pathlib import Path
import sys
from urllib.request import Request, urlopen

IDS = [809856, 809831, 809850]
ARCHIVE = "https://astroarchive.noirlab.edu"
ENDPOINT = ARCHIVE + "/api/adv_search/find/?rectype=file&limit=8"


def query(exposure):
    original = f"DECam_{exposure:08}.fits.fz"
    spec = {
        "outfields": ["md5sum", "archive_filename", "original_filename", "proc_type",
                      "prod_type", "proposal", "filesize", "url"],
        "search": [["original_filename", original, "endswith"], ["proc_type", "raw"]],
    }
    request = Request(ENDPOINT, json.dumps(spec).encode(), {"Content-Type": "application/json"})
    with urlopen(request, timeout=55) as response:
        payload = json.load(response)
    return {"exposure": exposure, "query": spec, "rawResponse": payload}


def main(directory):
    values = [query(exposure) for exposure in IDS]
    with (directory / "recherche.json").open("x", encoding="utf-8", newline="\n") as f:
        json.dump({"endpoint": ENDPOINT, "results": values}, f, indent=2)
        f.write("\n")
    for value in values:
        print(value["exposure"], value["rawResponse"][1:])


if __name__ == "__main__":
    main(Path(sys.argv[1]))