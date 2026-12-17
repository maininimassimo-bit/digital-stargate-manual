from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import sys
from urllib.parse import urlencode
from urllib.request import Request, urlopen

out = Path(sys.argv[1])
env = "https://mast.stsci.edu/api/v0/invoke"
def form(name, service, params):
    request = dict(service=service, params=params, format="json", pagesize=1000, page=1)
    raw = json.dumps(request, separators=(",", ":"), sort_keys=True).encode()
    (out / (name+"-request.json")).write_bytes(raw)
    req = Request(env, urlencode({"request": raw.decode()}).encode("ascii"),
                  headers={"User-Agent":"DigitalStarGate-BKL046 metadata research"})
    try:
        with urlopen(req, timeout=16) as response:
            result = response.read(8 * 1024 * 1024 + 1)
        if len(result) > 8 * 1024 * 1024:
            raise ValueError("metadata reply too large")
        parsed = json.loads(result)
        (out / (name+"-response.json")).write_bytes(result)
        return name, parsed.get("status"), len(parsed.get("data", [])), parsed.get("paging"), parsed.get("msg")
    except (OSError, ValueError) as error:
        return name, type(error).__name__, str(error)

def build_filters(**values):
    return [dict(paramName=field, values=vals) for field, vals in values.items()]

jobs = [
    ("programmi", "Mast.Caom.Filtered", dict(columns="*", filters=build_filters(obs_collection=["HST"], proposal_id=["6122","8163"], filters=["F656N"]))),
    ("campo-f656n", "Mast.Caom.Filtered.Position", dict(columns="*", position="84.6528169912504,-69.10552302543701,0.12", filters=build_filters(obs_collection=["HST"], filters=["F656N"]))),
    ("campo-f658n", "Mast.Caom.Filtered.Position", dict(columns="*", position="84.6528169912504,-69.10552302543701,0.12", filters=build_filters(obs_collection=["HST"], filters=["F658N"]))),
]
with ThreadPoolExecutor(max_workers=3) as executor:
    report = list(executor.map(lambda job: form(*job), jobs))
(out/"query-results.json").write_text(json.dumps(report,indent=2)+"\n", encoding="utf-8")
for row in report:
    print(*row)
