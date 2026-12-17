"""Track new August 24 Gaia stars whose core aperture fits but offset controls may not."""
from hashlib import sha256
import json
from pathlib import Path
import sys

PIN="157f0605b20098080d00e6cab4464e3f96b9d0d725f64887b1aca1c204f56ba2"


def read(path, expected):
    data=path.read_bytes()
    if sha256(data).hexdigest()!=expected:
        raise ValueError(f"SOURCE_PIN: {path}")
    return data


def main(runtime,parent,archive,pair,older,newer,original,output):
    policy=json.loads(read(Path(__file__).with_name("protocollo.json"),PIN))
    prior=json.loads(read(original/"selezione.json",policy["parentSelectionSha256"]))
    parent_policy=json.loads(read(original/"protocollo.json",policy["parentPolicySha256"]))
    code=read(original/"seleziona.py",policy["parentSelectorSha256"]).decode()
    for old,new in [
        ('    policy=json.loads(read(Path(__file__).with_name("protocollo.json"),PIN))',
         '    policy=amended_policy'),
        ('    previous_ids.update(entry["sourceId"] for entry in target)',
         '    previous_ids.update(entry["sourceId"] for entry in target)\n'
         '    previous_ids.update(earlier_ids)'),
    ]:
        assert code.count(old)==1,old
        code=code.replace(old,new)
    amend=dict(parent_policy,selectionMinimumEdgeArcsec=policy["minCandidateCoreOnlyMarginArcsec"])
    excluded=[row["sourceId"] for row in prior["chosen"]]
    scope=dict(__file__=str(original/"seleziona.py"),__name__="m8_reserve",amended_policy=amend,earlier_ids=excluded)
    exec(compile(code,scope["__file__"],"exec"),scope)
    draft=output.with_suffix(".raw.json")
    scope["main"](runtime,parent,archive,pair,older,newer,draft)
    report=json.loads(draft.read_bytes())
    assert report["fixedEastNorthArcsec"]==prior["fixedEastNorthArcsec"] and not report["heldImageRead"]
    assert not set(excluded).intersection(row["sourceId"] for row in report["chosen"])
    assert all(row["edgeArcsec"]<parent_policy["selectionMinimumEdgeArcsec"] for row in report["eligible"])
    report.update(schema="BKL046_M8_MUSE_AUG24_RESERVE_ANCHORS_V1",protocolSha256=PIN,originalConditionRelaxedForGeometryOnly=True)
    with output.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(report,f,indent=2,sort_keys=True,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main(*(Path(value) for value in sys.argv[1:]))