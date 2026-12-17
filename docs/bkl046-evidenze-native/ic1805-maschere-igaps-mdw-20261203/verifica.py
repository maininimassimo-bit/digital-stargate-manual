"""Compare archived MDW and IGAPS H-alpha masks on their jointly measured cells."""
from hashlib import sha256
from math import ceil
import json
from pathlib import Path
import sys


def load(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"Archived input differs: {path.name}")
    return json.loads(raw)


def jaccard(a, b):
    return len(a & b) / len(a | b) if a or b else None


def top(values):
    order = sorted(values, key=lambda cell: (-values[cell], cell[1], cell[0]))
    return set(order[:ceil(len(order)/4)])


def support(cells):
    groups = {
        "parity0": lambda x,y: (x+y)%2 == 0,
        "parity1": lambda x,y: (x+y)%2 == 1,
        "left": lambda x,y: x < 2,
        "right": lambda x,y: x >= 14,
        "top": lambda x,y: y < 2,
        "bottom": lambda x,y: y >= 10,
    }
    splits = {name:[sum(group(*cell) for cell in cells),0] for name,group in groups.items()}
    for counts in splits.values():
        counts[1] = len(cells)-counts[0]
    return dict(cells=len(cells), folds=splits, minCellsAcrossFolds=min(min(x) for x in splits.values()))


igaps_path, mdw_path, output = map(Path, sys.argv[1:])
igaps_pin = "de5a74882f3bb59fc4edc06305e54b8dc495b51d99180c980fd680aee7e2b099"
mdw_pin = "d07e137b4bce3258511d3348a3445954cbe44a82f574fc6aa10c9b6c10bf5e14"
igaps = load(igaps_path, igaps_pin)
mdw = load(mdw_path, mdw_pin)
mdw_values = {(row["x"],row["y"]):row["unfilledJy"] for row in mdw["cells"]}
assert len(mdw_values) == 178 and igaps["totalCells"] == 192
mdw_covered = set(mdw_values)
mdw_high = top(mdw_values)
assert len(mdw_covered-mdw_high) == 133
joint_all, igaps_covered, igaps_high, igaps_both = set(), set(), set(), set()
fields = {}
for field, group in igaps["exposures"].items():
    rows = {(row["x"],row["y"]):row for row in group["modes"]["halpha"]["samplesByCell"]}
    assert len(rows) == group["commonCells"]
    covered = set(rows)
    joint = covered & mdw_covered
    local_mdw = top({cell:mdw_values[cell] for cell in joint})
    left = top({cell:rows[cell]["values"][0] for cell in joint})
    right = top({cell:rows[cell]["values"][1] for cell in joint})
    union = {cell for cell,row in rows.items() if any(row["flags"])}
    both = {cell for cell,row in rows.items() if all(row["flags"])}
    assert not igaps_covered & covered
    igaps_high.update(union)
    igaps_both.update(both)
    igaps_covered.update(covered)
    joint_all.update(joint)
    fields[field] = {
        "jointCells": len(joint),
        "igapsViewAgreementOnJointTopQuartiles": jaccard(left,right),
        "mdwVsIgapsFirstViewOnJointTopQuartiles": jaccard(local_mdw,left),
        "mdwVsIgapsSecondViewOnJointTopQuartiles": jaccard(local_mdw,right),
        "highInAllThreeOnJointTopQuartiles": len(local_mdw & left & right),
        "maskSelectionCountPerViewOnJointCells": len(local_mdw),
    }
assert len(igaps_covered) == 55 and len(igaps_high) == 16 and len(igaps_both) == 14
strategies = {
    "bothInstrumentsMeasured": joint_all,
    "bothMeasuredExcludeIfMdwOrEitherIgapsViewBright": joint_all-mdw_high-igaps_high,
    "bothMeasuredExcludeIfMdwOrBothIgapsViewsBright": joint_all-mdw_high-igaps_both,
    "mdwMeasuredWithAdditionalIgapsVetoWhereAvailable": mdw_covered-mdw_high-igaps_high,
}
with output.open("x", encoding="utf-8", newline="\n") as stream:
    json.dump(dict(schema="BKL046_IC1805_IGAPS_MDW_JOINT_COVERAGE_V1",
                   inputHashes=dict(igaps=igaps_pin,mdw=mdw_pin), fields=fields,
                   strategies={key:support(value) for key,value in strategies.items()},
                   noCalibrationAcrossInstruments=True, scientificClosures=0,nativeExecutions=0),
              stream,sort_keys=True,indent=2,allow_nan=False)
    stream.write("\n")

