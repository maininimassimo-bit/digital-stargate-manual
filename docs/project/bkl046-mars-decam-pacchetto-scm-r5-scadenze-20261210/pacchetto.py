"""Rebuild the operator package with separate SCM and science lifetimes."""
from hashlib import sha256
import json
from pathlib import Path


HERE=Path(__file__).resolve().parent
BASE=HERE.parent
OLD=BASE/"BKL046-MARS-DECam-Pacchetto-SCM-V4-R5-20261210"
OLD_PIN="3498133e1d0ad24400a291f99f973a661381364bb60cf5c39331784f31073d39"
BUDGET_SOURCE=BASE/"BKL046-MARS-DECam-Scadenze-Native-20261209/budget.json"
BUDGET_PIN="998ce826a46bb0a04d09f0d49f7811d2403cc8f66333880b6730767d90c8474f"


def digest(data):
    return sha256(data).hexdigest()


def read(path, pin):
    raw=path.read_bytes()
    if digest(raw)!=pin:
        raise ValueError(f"Changed frozen input: {path.name}")
    return raw


def patch(raw,old,new):
    old=old.encode()
    if raw.count(old)!=1:
        raise ValueError(f"Missing unique patch site: {old!r}")
    return raw.replace(old,new.encode())


def encode(row):
    return (json.dumps(row,sort_keys=True,indent=2,allow_nan=False)+"\n").encode("ascii")


def build():
    source=json.loads(read(OLD/"manifest-installazione.json",OLD_PIN))
    files={row["file"]:read(OLD/row["file"],row["sha256"]) for row in source["files"]}
    files["budget-nativo.json"]=read(BUDGET_SOURCE,BUDGET_PIN)
    old=files["verifica-richiesta.cjs"]
    verified=patch(old,
        "    const now = Date.now();\n    need(Number.isSafeInteger(body.notBeforeMs)",
        """    const now = Date.now();
    const authorityExpiresAtMs = Math.min(reviewed.owner.expiresAtMs, reviewed.enrollment.expiresAtMs);
    need([reviewed.owner.notBeforeMs, reviewed.owner.expiresAtMs, reviewed.enrollment.notBeforeMs,
        reviewed.enrollment.expiresAtMs].every(Number.isSafeInteger) &&
        reviewed.enrollment.notBeforeMs <= reviewed.owner.notBeforeMs &&
        body.expiresAtMs <= authorityExpiresAtMs && body.expiresAtMs - body.notBeforeMs <= 60000,
        'DECAM_SCM_JOB_DISPATCH_WINDOW');
    need(Number.isSafeInteger(body.notBeforeMs)""")
    verified=patch(verified,"return Object.freeze({ ...body, jobSha256: hash(raw),",
        "return Object.freeze({ ...body, jobSha256: hash(raw), authorityExpiresAtMs,")
    files["verifica-richiesta.cjs"]=verified

    control=files["controllo.py"]
    readback=patch(control,digest(old),digest(verified))
    readback=patch(readback,'MAX_INPUT = 98304','''MAX_INPUT = 98304
NATIVE_BUDGET_PIN = "'''+BUDGET_PIN+'''"
WINDOWS_TO_UNIX_MS = 11_644_473_600_000''')
    before="def verify(installed_root, request_file, expected_sha256, *, read_lease, acquisition_sha256, handoff_sha256, dispatcher_sha256):"
    readback=patch(readback,before,'''def session_deadline(job, lease, budget_raw, *, now_ms):
    need(digest(budget_raw) == NATIVE_BUDGET_PIN, "DECAM_SCM_JOB_NATIVE_BUDGET_PIN")
    budget = json.loads(budget_raw, object_pairs_hook=unique)
    need(budget["schema"] == "BKL046_DECAM_ORION_NATIVE_TIME_BUDGET_V1" and
         type(budget["parentOverallSeconds"]) is int and budget["parentOverallSeconds"] > 0,
         "DECAM_SCM_JOB_NATIVE_BUDGET")
    filetime = lease["originalParentFiletime"]
    need(type(filetime) is str and re.fullmatch("[1-9][0-9]{0,19}", filetime) and int(filetime) < 2**64,
         "DECAM_SCM_JOB_NATIVE_PARENT_TIME")
    origin = int(filetime) // 10_000 - WINDOWS_TO_UNIX_MS
    authority = job["authorityExpiresAtMs"]
    issued, dispatch_deadline = job["notBeforeMs"], job["expiresAtMs"]
    need(all(type(value) is int for value in (authority, issued, dispatch_deadline, now_ms)) and
         0 < origin <= issued <= now_ms < dispatch_deadline <= authority and
         0 < dispatch_deadline - issued <= 60_000, "DECAM_SCM_JOB_DISPATCH_WINDOW")
    deadline = min(authority, origin + budget["parentOverallSeconds"] * 1000)
    need(now_ms < deadline, "DECAM_SCM_JOB_NATIVE_SESSION_EXPIRED")
    return deadline


'''+before)
    readback=patch(readback,'    match_live(job, before, read_lease(), acquisition_sha256, handoff_sha256)',
        '''    match_live(job, before, read_lease(), acquisition_sha256, handoff_sha256)
    budget = stable(ROOT / "budget-nativo.json", 4096)[0]
    deadline = session_deadline(job, before, budget, now_ms=time_ns() // 1_000_000)''')
    readback=patch(readback,'return {"job": job, "entry": runtime["entry"], "configuration": {',
        'return {"job": job, "entry": runtime["entry"], "sessionExpiresAtMs": deadline, "configuration": {')
    files["controllo.py"]=readback

    dispatch=patch(files["dispatcher.py"],digest(control),digest(readback))
    files["dispatcher.py"]=patch(dispatch,'expires_ms=scoped["job"]["expiresAtMs"]',
        'expires_ms=scoped["sessionExpiresAtMs"]')
    source["schema"]="BKL046_DECAM_SCM_R5_SCIENCE_WINDOW_REVIEW_INPUTS_V1"
    source["files"]=[{"file":name,"sha256":digest(raw)} for name,raw in sorted(files.items())]
    source["previousInstallationManifestSha256"]=OLD_PIN
    return encode(source),files


def keep(path,raw):
    if path.exists():
        if path.read_bytes()!=raw:
            raise ValueError(f"Output already differs: {path.name}")
    else:
        with path.open("xb") as file:
            file.write(raw)


if __name__=="__main__":
    manifest,files=build()
    assert (manifest,files)==build()
    for name,raw in files.items():
        keep(HERE/name,raw)
    keep(HERE/"manifest-installazione.json",manifest)
    print(json.dumps({"operatorManifestSha256":digest(manifest),"files":len(files),
                      "dispatcherSha256":digest(files["dispatcher.py"]),"byteIdenticalRebuild":True},indent=2))