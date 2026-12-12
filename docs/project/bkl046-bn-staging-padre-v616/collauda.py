"""Stage against bytes from an isolated R4 run recorded on DSG-Shared."""
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).parent))
from prepara import checked_payload,digest,prepare_message,stage

root, package = map(Path,sys.argv[1:])
prior = root/"BKL046-BN-XISF-R4-v607"
report = json.loads((prior/"riscontro.json").read_bytes())
case, = [item for item in report["cases"] if item["mode"]=="partial"]
operation, reservation = case["operation"], case["reservation"]
records = prior/"dossier-test"/(operation+"-"+reservation)
active, acquired, original = ((records/f"{role}.json").read_bytes()
                             for role in ("active","acquired","original"))
facts=json.loads(original)
own={**facts,"creationFiletime":str(facts["creationFiletime"])}
expected={"operation":operation,"requestSha256":case["readback"]["requestSha256"]}
frame={"protocol":"BKL046_BN_PARENT_BARRIER_V1",**own,**expected,"reservation":reservation,
       "activeSha256":digest(active),"originalSha256":digest(original)}
convert=lambda row:(json.dumps(row,separators=(",",":"))+"\n").encode()
scope = prepare_message(convert(frame),expected,own,(active,acquired,original,False))
payload = checked_payload(root,scope,"9"*64)
out=package/"stage-fixture"
pins=stage(out,payload)
errors={}
def rejected(name, callback, label):
    try:
        callback()
    except (ValueError,FileExistsError) as error:
        if label != type(error).__name__ and label not in str(error):
            raise
        errors[name]=type(error).__name__
    else:
        raise AssertionError(name)
rejected("changedParent",lambda:prepare_message(convert({**frame,"pid":own["pid"]+1}),
         expected,own,(active,acquired,original,False)),"PARENT_SELF_IDENTITY_MISMATCH")
rejected("changedRequest",lambda:prepare_message(convert({**frame,"requestSha256":"a"*64}),
         expected,own,(active,acquired,original,False)),"REVIEWED_REQUEST_MISMATCH")
rejected("changedRecord",lambda:prepare_message(convert(frame),expected,own,
         (active,acquired,original+b" ",False)),"R4_ACTIVE_OR_ORIGINAL_CHANGED")
rejected("alreadyReleased",lambda:prepare_message(convert(frame),expected,own,
         (active,acquired,original,True)),"R4_ACTIVE_OR_ORIGINAL_CHANGED")
rejected("wouldOverwrite",lambda:stage(out,payload),"FileExistsError")
assert (out/"capture").is_dir() and len(list((out/"capture").iterdir()))==0
print(json.dumps({"schema":"BKL046-BN-parent-stage-v616","fixture":True,
                  "pins":pins,"negatives":errors,"readbackVerified":True,
                  "productionRegistryAccessed":False,"pixInsightStarted":False},indent=2))
