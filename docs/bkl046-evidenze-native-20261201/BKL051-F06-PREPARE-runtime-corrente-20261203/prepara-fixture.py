import ast
import datetime as dt
from hashlib import sha256
import json
from pathlib import Path
import sys

origin,out=map(Path,sys.argv[1:])
package=origin/"package"
spec=json.loads((origin/"test-invocation.json").read_bytes())
def sha(raw):return sha256(raw).hexdigest()
def pack(value):return json.dumps(value,sort_keys=True,separators=(",",":"),allow_nan=False).encode("ascii")
def write(name,value):
    raw=pack(value)
    with (out/name).open("xb") as f: f.write(raw)
    return sha(raw)
def source(path):
    raw=path.read_bytes()
    return dict(path=path.as_posix(),sha256=sha(raw),byteLength=len(raw))

entry=(package/spec["entry"]).read_bytes()
if sha(entry)!=spec["entryCandidateSha256"]:
    raise ValueError("Entry pin changed")
tree=ast.parse(entry)
expr=next(n.value for n in tree.body if isinstance(n,ast.Assign)
          and any(isinstance(t,ast.Name) and t.id=="MATERIAL" for t in n.targets))
material_raw=ast.literal_eval(expr.args[0])
if sha(material_raw)!=spec["materialSha256"]:
    raise ValueError("Material pin changed")
material=json.loads(material_raw)
output=Path(material["root"])
if not output.is_dir() or any(output.iterdir()):
    raise ValueError("Test output directory must be empty")
boot_raw=(package/"bootstrap-manifest.json").read_bytes()
manifest=json.loads(boot_raw)
if sha(boot_raw)!=spec["argv"][-1]:
    raise ValueError("Manifest pin changed")
index=json.loads((package/"sources.json").read_bytes())
sources={}
for item in index["modules"]:
    observed=source(package/item["path"])
    if observed["sha256"]!=item["sha256"] or observed["byteLength"]!=item["byteLength"]:
        raise ValueError("Module differs")
    sources[item["name"]]=observed
sources["_dsg_verified_bootstrap"]=source(package/"bootstrap.py")
sources["_dsg_pinned_source_loader"]=source(package/"loader.py")
bootstrap=dict(bootstrapManifestSha256=sha(boot_raw),bootstrapEntrySha256=manifest["entrySha256"],
    bootstrapSourceSha256=manifest["bootstrapSha256"],loaderSha256=manifest["loaderSha256"],
    sourcesManifestSha256=manifest["sourcesManifestSha256"],expectedPythonVersion=manifest["pythonVersion"],
    pythonExecutable=Path(manifest["pythonExecutable"]).as_posix(),pythonExecutableSha256=manifest["pythonExecutableSha256"])
review={}
for label in ("ARB","RQ"):
    path=out/(label+"-TEST-ONLY.txt")
    with path.open("xb") as f: f.write(f"{label} test fixture. No reviewer approval.\n".encode("ascii"))
    review[label]=source(path)
contract=ast.parse((package/"tools/scientific_transients/calibration_pair_contract.py").read_bytes())
protocol=next(ast.literal_eval(n.value) for n in contract.body if isinstance(n,ast.Assign)
    and any(isinstance(t,ast.Name) and t.id=="PREPARATION_PROTOCOL" for t in n.targets))
plan=dict(material,protocol=protocol,bootstrapBinding=bootstrap,loadedSourcesSha256=sha(pack(sources)),reviewReports=review)
plan_digest=write("TEST-ONLY-plan.json",plan)
now=dt.datetime.now(dt.timezone.utc)
def utc(value): return value.replace(microsecond=0).isoformat().replace("+00:00","Z")
approval=dict(protocol="DSG_NATIVE_CALIBRATION_PAIR_HUMAN_SCOPE_V1",operationRef=plan["operationRef"],planSha256=plan_digest,
    proposalSha256=plan["proposalSha256"],decisionRef="f"*32,maxStarts=1,maxRuntimeSeconds=plan["maxRuntimeSeconds"],
    permission="SINGLE_CALIBRATION_SERIES_PAIR_DIAGNOSTIC_PREPARATION_SINGLE_START_WITH_OWNED_POST_RETAINED_TERMINATION",
    authorizedUTC=utc(now-dt.timedelta(seconds=60)),expiresUTC=utc(now+dt.timedelta(seconds=plan["maxRuntimeSeconds"]+600)),
    cloudAuthorized=False,closurePolicySha256=sha(pack(plan["closurePolicy"])))
approval_digest=write("TEST-ONLY-scope.json",approval)
write("TEST-ONLY-prepare.json",dict(protocol="DSG_NATIVE_DARK_DRIVER_V1",command="PREPARE",
    planPath=(out/"TEST-ONLY-plan.json").as_posix(),planSha256=plan_digest,
    approvalPath=(out/"TEST-ONLY-scope.json").as_posix(),approvalSha256=approval_digest,budgetSeconds=plan["maxRuntimeSeconds"]))
