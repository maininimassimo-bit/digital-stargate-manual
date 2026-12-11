import hashlib
import json
from pathlib import Path
import sys


def load(path, digest):
    raw = Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError("Unexpected report digest")
    return json.loads(raw)


def index(source, exposure, row, sky_key):
    return source, exposure, row["donor"], row["reference"], tuple(row[sky_key])


def compare(new_report, former_report):
    a = load(new_report, "2a09e8e2749d2826fed6cc853d2dd3b6df5e4dfcfafc5bdacb2314a66eb573c8")
    b = load(former_report, "885061c73bfee41750fe939be355f1a28fd7b0cb77ceb1d7d21e3599b89b5864")
    old = {index(r["source"], r["exposure"], r, "annulus"): r["cap"]["2"]["choice"] for r in b["rows"]["NGC288"]}
    current = {index(r["source"], r["root"], t, "skyAnnulusPx"): t["decision"]["choice"]
               for r in a["raw"]["NGC288"]["cases"] for t in r.get("trials", ()) if t["validation"] == "MEASURED"}
    if set(old) != set(current) or len(old) != 52:
        raise ValueError("Different paired support roster")
    return dict(schema="BKL046_ACS_RECOMPOSITION_DONOR_ONLY_PAIRED_CHOICES_V1", compared=len(old),
                changed=sum(old[key] != current[key] for key in old))


if __name__ == "__main__":
    print(json.dumps(compare(*sys.argv[1:]), sort_keys=True))