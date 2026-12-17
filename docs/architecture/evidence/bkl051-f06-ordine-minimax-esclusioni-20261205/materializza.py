import argparse
import csv
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import runpy

parser = argparse.ArgumentParser()
for name in ("root", "selection", "output_csv", "receipt"):
    parser.add_argument(name, type=Path)
args = parser.parse_args()
prior = args.root / "BKL051-F06-quartetto-con-riconnessione-preservata-20261205/materializza.py"
prior_pin = "719ab5c059e2e018db14b16fa9745304603886340d8b108b27eb841226e41c1c"
assert sha256(prior.read_bytes()).hexdigest() == prior_pin
generator = runpy.run_path(str(prior))
origin = list(csv.DictReader(StringIO(generator["pinned"](generator["SOURCE"], generator["SOURCE_PIN"]).decode())))
old = json.loads(generator["pinned"](generator["SELECTION"], generator["SELECTION_PIN"]))
selection_raw = args.selection.read_bytes()
optimized = json.loads(selection_raw)
assert optimized["schema"] == "BKL051_F06_ROBUST_SUPPLEMENT_ORDERS_V1"
assert [r["session"] for r in optimized["sessions"]] == [1,2]
for previous, chosen in zip(old["sessions"], optimized["sessions"], strict=True):
    order = chosen["minimax"]["supplementOrder"]
    assert sorted(order) == sorted(previous["additionalTreatments"])
    previous["additionalTreatments"] = order
candidate = generator["build"](origin, old)
for row in candidate:
    if row["slotOrigin"] == "supplement":
        row["blockId"] = row["blockId"].replace(":supplement:", ":supplement-minimax:")
        row["expectedLeaf"] = row["expectedLeaf"].replace("-Q05-", "-Q05-MX-")
buffer = StringIO(newline="")
writer = csv.DictWriter(buffer, fieldnames=generator["REVIEW_FIELDS"], lineterminator="\n")
writer.writeheader()
writer.writerows(candidate)
raw = buffer.getvalue().encode()
reread = list(csv.DictReader(StringIO(raw.decode())))
legacy = generator["audit"](reread, origin, old)
for index, key, value in [(96,"durationLabel","bad"),(117,"expectedLeaf",reread[0]["expectedLeaf"]),
                          (120,"reviewOrder","3"),(144,"role","bad"),(114,"blockSequence","2")]:
    altered = [dict(row) for row in reread]
    altered[index][key] = value
    try:
        generator["audit"](altered, origin, old)
    except ValueError:
        continue
    raise AssertionError(f"Unexpected acceptance for {key}")
with args.output_csv.open("xb") as out:
    out.write(raw)
assert args.output_csv.read_bytes() == raw
report = {"schema": "BKL051_F06_ROBUST_REVIEW_ROSTER_V1", "selectionSha256": sha256(selection_raw).hexdigest(),
          "previousGeneratorSha256": prior_pin, "reviewCsvSha256": sha256(raw).hexdigest(),
          "preservedBasePoses": 240, "addedPoses": 48, "negativeCases": 5, "sessions": legacy,
          "approvedAcquisitionPlan": False, "admissionRequested": False, "acquisitionStarted": False}
with args.receipt.open("x", encoding="utf-8", newline="\n") as out:
    print(json.dumps(report, indent=2, sort_keys=True, allow_nan=False), file=out)