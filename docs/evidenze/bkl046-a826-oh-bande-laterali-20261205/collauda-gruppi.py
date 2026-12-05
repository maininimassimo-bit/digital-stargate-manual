from itertools import combinations
import json
from pathlib import Path
import runpy
import sys
import tempfile


directory, output = map(Path, sys.argv[1:])
module = runpy.run_path(str(directory/"sensibilita-ifu.py"))
modes = module["VARIANTS"]
labels = module["LABELS"]
groups = {i:{mode:[i + (0 if mode=="nominal" else 2)]*len(labels) for mode in modes}
          for i in range(1,25)}
sets = list(combinations(range(1,25),20))
assert len(sets)==10626
nominal = module["contrast_report"](groups,sets,"nominal",labels[-1])
shifted = module["contrast_report"](groups,sets,"widerCore",labels[-1])
assert nominal == {"equalIfuMedian":12.5, "positiveIfus":24, "subsetMedianMinimum":10.5,
                   "subsetMedianMaximum":14.5, "nonPositiveSubsets":0,
                   "pairedChangeMinimum":0.0, "pairedChangeMaximum":0.0}
assert shifted["subsetMedianMinimum"] == 12.5 and shifted["subsetMedianMaximum"] == 16.5
assert shifted["pairedChangeMinimum"] == shifted["pairedChangeMaximum"] == 2.0
with tempfile.TemporaryDirectory(prefix="dsg-a826-ifu-group-") as scratch:
    path=Path(scratch)/"altered.json"
    path.write_text('{"scope":"synthetic"}',encoding="utf-8")
    try:
        module["read_input"](path,'0'*64)
    except ValueError as exc:
        assert str(exc)=="altered.json: digest differs"
    else:
        raise AssertionError("Wrong digest accepted")
report = {"synthetic":True,"subsets":len(sets),"nominal":nominal,
          "shifted":shifted,"alteredReportRejected":True}
with output.open("x", encoding="utf-8", newline="\n") as out:
    print(json.dumps(report,indent=2,sort_keys=True),file=out)
