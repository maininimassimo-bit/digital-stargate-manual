import json
from pathlib import Path
import sys

# Execute the exact companion source with the same dependency import convention.
args=sys.argv[1:]
root,source,work=map(Path,args[1:])
namespace={"__name__":"igaps_numeric_module"}
script=root/"confronta.py"
exec(compile(script.read_bytes(),str(script),"exec"),namespace)
compare=namespace["compare"]
fixture=namespace["fixture"]
encoded=namespace["encoded"]
sha=namespace["sha"]
cases=namespace["source_cases"](source)
folder=work/"uscite-simulate"
fixture(source,folder)
baseline=compare(source,folder)
assert baseline["allPassed"] and baseline["images"]==2660 and baseline["varianceComparisons"]==3990
inventory=folder/"uscite.json"
original=inventory.read_bytes()
first=cases[0]
target=folder/namespace["name_for"](first,"pointed",8,8)
wrong=folder/namespace["name_for"](first,"pointed",0,0)
saved=target.read_bytes()
tests={}


def rejects(label, reason, change):
    try:
        change()
        compare(source,folder)
    except ValueError as error:
        if str(error)!=reason:
            raise
        tests[label]=reason
    else:
        raise ValueError("Unexpected numerical acceptance: "+label)
    finally:
        target.write_bytes(saved)
        inventory.write_bytes(original)


def altered_manifest(field,value):
    d=json.loads(original)
    d[field]=value
    inventory.write_bytes(encoded(d))


rejects("missing","OUTPUT_SET_EXACTNESS",lambda:target.unlink())
rejects("wrongManifest","OUTPUT_MANIFEST_BINDING",
        lambda:altered_manifest("inputManifestSha256","0"*64))
rejects("alteredWithoutRehash","OUTPUT_BYTES_OR_HASH",lambda:target.write_bytes(wrong.read_bytes()))
images=json.loads(original)["images"]
rejects("duplicateRow","OUTPUT_SET_EXACTNESS",lambda:altered_manifest("images",images+[images[0]]))

def set_with_hash(raw):
    target.write_bytes(raw)
    rows=json.loads(original)["images"]
    for row in rows:
        if row["name"]==target.name:
            row["sha256"]=sha(raw)
            row["bytes"]=len(raw)
    altered_manifest("images",rows)


rejects("nonFiniteWithRehash","OUTPUT_SAMPLE_INVALID",
        lambda:set_with_hash(bytes.fromhex("0000c07f")+saved[4:]))
try:
    set_with_hash(wrong.read_bytes())
    wrong_result=compare(source,folder)
    bad=[r for r in wrong_result["rows"] if not r["passed"]]
    assert len(bad)==1 and bad[0]["id"]==first["id"] and bad[0]["phase16"]==(8,8)
    assert any(not a["passed"] for a in bad[0]["apertureVariance"].values())
    tests["wrongPhaseWithRehash"]="ONE_PHASE_RETAINED_AS_NUMERIC_FAILURE"
finally:
    target.write_bytes(saved)
    inventory.write_bytes(original)

assert compare(source,folder)==baseline
summary=dict(controls=tests,simulatedImages=baseline["images"],
             varianceComparisons=baseline["varianceComparisons"],
             maximumPixelAbsError=max(max(r["pixelMaxAbsError"].values()) for r in baseline["rows"]),
             maximumVarianceRelativeError=max(v["error"] for r in baseline["rows"]
                                               for v in r["apertureVariance"].values()),
             nativeExecution=False,scientificClosure=False,
             comparisonSourceSha256=sha(script.read_bytes()))
(work/"riepilogo.json").write_bytes(encoded(summary))
(work/"riscontro.json").write_bytes(encoded(baseline))
