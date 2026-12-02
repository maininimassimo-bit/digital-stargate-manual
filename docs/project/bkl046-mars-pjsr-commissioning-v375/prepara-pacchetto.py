from hashlib import file_digest,sha256
import json
from pathlib import Path
import shutil
import stat
import sys

HERE=Path(__file__).parent
ROOT=HERE.parent
DEST=HERE/"payload"
RUNTIME=ROOT/"BKL046-MARS-PJSR-runtime-v373"
CONTROL=Path("C:/Program Files/DSG-MARS-PJSR-1719-Control")
STATE=Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1/state")
SID="S-1-5-80-623455025-3015614041-2324537614-2483259741-915180139"
COPY={
    "service/host_servizio.py":("BKL046-MARS-PJSR-workload-v372/host_servizio.py",
                             "428da7aa972aa7ee5412e87b0fd447f6b4f94a4e109bc81c9e1018e11ee361a1"),
    "service/service_scm.py":("BKL046-MARS-PJSR-SCM-v371/service_scm.py",
                             "853655965770c2c0ff58975bb31226d3b1488f8a89c1649ae793ff4a5b823332"),
    "BKL046-MARS-PJSR-chiave-servizio-v370/custodia_dpapi.py":(
          "BKL046-MARS-PJSR-chiave-servizio-v370/custodia_dpapi.py",
          "eaab417a9b3a6d2bd3164d6d7e3236c9ca25deeb197ed5cba0c7fa265b77d49f"),
    "BKL046-MARS-PJSR-chiave-servizio-v370/chiave.cjs":(
          "BKL046-MARS-PJSR-chiave-servizio-v370/chiave.cjs",
          "04d33f601d24e17d3e490d7502c03acb5e30d6489b31f581ba0439c5342802c5"),
}


def pin(path):
    with path.open("rb") as file:
        return file_digest(file,"sha256").hexdigest()


def emit(path,obj):
    raw=(json.dumps(obj,sort_keys=True,indent=2)+"\n").encode()
    with path.open("xb") as file:
        file.write(raw)
    return sha256(raw).hexdigest()


def copy(source,target,wanted,expected_bytes=None):
    info=source.lstat()
    assert stat.S_ISREG(info.st_mode) and not info.st_file_attributes&stat.FILE_ATTRIBUTE_REPARSE_POINT
    assert pin(source)==wanted and (expected_bytes is None or info.st_size==expected_bytes)
    target.parent.mkdir(parents=True,exist_ok=True)
    with source.open("rb") as entry,target.open("xb") as output:
        shutil.copyfileobj(entry,output,1024*1024)
    assert pin(target)==wanted and target.stat().st_size==info.st_size


DEST.mkdir()
rows=json.loads((RUNTIME/"runtime-manifest.json").read_bytes())
assert pin(RUNTIME/"runtime-manifest.json")=="0ef31fbafcc441f43dcc5474fb6ffc0a68be878ada026537394ba532fa281238"
for row in rows["files"]:
    rel=Path(row["path"])
    assert not rel.is_absolute() and ".." not in rel.parts
    copy(RUNTIME/"runtime"/rel,DEST/"runtime"/rel,row["sha256"],row["bytes"])
for dst,(src,wanted) in COPY.items():
    copy(ROOT/src,DEST/dst,wanted)
copy(HERE/"workload-probe.py",DEST/"service/workload.py",pin(HERE/"workload-probe.py"))

copy(HERE/"r4_access.py",DEST/"service/r4_access.py",pin(HERE/"r4_access.py"))

state=STATE.lstat()
assert stat.S_ISDIR(state.st_mode) and not state.st_file_attributes&stat.FILE_ATTRIBUTE_REPARSE_POINT
identity=":".join(str(x) for x in (state.st_dev,state.st_ino,state.st_birthtime_ns))
policy=emit(DEST/"worker-config.json",
            {"schema":"BKL046_MARS_PJSR_PROBE_POLICY_V1","serviceSid":SID,"registryIdentity":identity})
config=emit(DEST/"service/service-config.json",{
    "schema":"BKL046_MARS_PJSR_WINDOWS_SERVICE_V1","serviceSid":SID,
    "python":str(CONTROL/"runtime/python/python.exe"),"pythonSha256":pin(DEST/"runtime/python/python.exe"),
    "workloadSha256":pin(DEST/"service/workload.py"),"workerPolicySha256":policy})
files=[{"path":p.relative_to(DEST).as_posix(),"bytes":p.stat().st_size,"sha256":pin(p)}
       for p in sorted(DEST.rglob("*")) if p.is_file()]
digest=emit(HERE/"commissioning-manifest.json",{
    "schema":"BKL046_MARS_PJSR_COMMISSIONING_PACKAGE_V1","serviceName":"DSGMarsPjsrIssuer",
    "serviceSid":SID,"start":"Demand","configurationSha256":config,"files":files})
print(json.dumps({"files":len(files),"manifestSha256":digest,"configurationSha256":config}))
