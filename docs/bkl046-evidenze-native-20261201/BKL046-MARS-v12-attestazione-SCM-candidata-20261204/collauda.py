from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
import tempfile

HERE=Path(__file__).parent
CANDIDATE=HERE/"candidata"
SETUP=runpy.run_path(str(HERE/"prepara.py"))


def need(ok,message):
    if not ok:
        raise ValueError(message)


def main():
    report=Path(sys.argv[1])
    staged=CANDIDATE/"manifest.json"
    manifest=json.loads(staged.read_bytes())
    for name,pin in manifest["stagedFiles"].items():
        SETUP["read"](CANDIDATE/name,pin)
    policy=json.loads((CANDIDATE/"worker-config.json").read_bytes())
    config=json.loads((CANDIDATE/"service/service-config.json").read_bytes())
    pins=manifest["stagedFiles"]
    need(policy["reservation"]==manifest["reservation"]==SETUP["CURRENT"]
         and config["workerPolicySha256"]==pins["worker-config.json"]
         and config["workloadSha256"]==pins["service/workload.py"]
         and pins["service/r4_originals.py"] in (CANDIDATE/"service/workload.py").read_text(),
         "REVIEW_BINDING")
    for name in ("service/workload.py","service/r4_originals.py"):
        compile((CANDIDATE/name).read_bytes(),name,"exec")
    mod=runpy.run_path(str(CANDIDATE/"service/r4_originals.py"))
    historical=SETUP["STATE"]
    rid=policy["reservation"]
    names={"active.json":policy["activeSha256"],
           f"{rid}-acquired.json":policy["acquiredSha256"],
           f"{rid}-original.json":policy["originalSha256"]}
    originals={name:SETUP["read"](historical/name,pin) for name,pin in names.items()}
    negatives={}
    with tempfile.TemporaryDirectory(prefix="mars-v12-scm-review-") as folder:
        state=Path(folder).resolve()
        for name,value in originals.items():
            (state/name).write_bytes(value)
        trial={**policy,"registryDirectoryIdentity":mod["state_identity"](state)}

        def record_identity(info):
            return (info.st_dev,info.st_ino,info.st_size,info.st_mtime_ns)

        def probe(_):
            table={name:{right:5 for right in mod["DIR_RIGHTS"]} for name in mod["DIR_ROLES"]}
            table.update({name:{right:5 for right in mod["FILE_RIGHTS"]}
                          for name in ("host.lock","active.json")})
            return table

        access={"STATE":state,"record_identity":record_identity,
                "probe_matrix":probe,"access_code":lambda path,mask:5}
        check=mod["provenance"]
        good=check(access,trial)
        need(good["writeRightsDenied"]==60 and good["releaseAbsent"],"GOOD_CASE")

        def reject(label,fn,expected):
            try:
                fn()
            except ValueError as exc:
                need(str(exc)==expected,f"UNEXPECTED_FAILURE:{label}")
                negatives[label]=str(exc)
            else:
                raise ValueError(f"ACCEPTED:{label}")

        reject("historical-scope",lambda:check(access,{**trial,"reservation":SETUP["OLD"]}),"PJSR_ORIGINALS_SCOPE")
        reject("wrong-directory-identity",lambda:check(access,{**trial,"registryDirectoryIdentity":"0:0:0"}),
               "PJSR_ORIGINALS_DIRECTORY_PIN")
        reject("write-right-not-denied",
               lambda:check({**access,"access_code":lambda path,mask:0},trial),"PJSR_ORIGINALS_WRITE_RIGHTS")
        original=state/f"{rid}-original.json"
        original.write_bytes(originals[original.name]+b" ")
        reject("altered-original",lambda:check(access,trial),"PJSR_ORIGINALS_RECORD_PIN")
        original.write_bytes(originals[original.name])
        release=state/f"{rid}-released.json"
        release.write_bytes(b"{}")
        reject("release-present",lambda:check(access,trial),"PJSR_ORIGINALS_RELEASE_PRESENT")
        release.unlink()
        need(check(access,trial)["verifiedSha256"]==good["verifiedSha256"],"RECOVERY_REPLAY")
    result={"schema":"BKL046_MARS_V12_SCM_CANDIDATE_REPLAY_V1",
            "candidateSha256":sha256(staged.read_bytes()).hexdigest(),"hashesReadBack":len(pins),
            "positiveRightsChecksSimulated":good["writeRightsDenied"],"refusals":negatives,
            "registryWritten":False,"serviceStarted":False,"issuerReceiptProduced":False}
    raw=(json.dumps(result,indent=2,sort_keys=True)+"\n").encode()
    with report.open("xb") as file:
        file.write(raw)
    print(sha256(raw).hexdigest())


if __name__=="__main__":
    main()