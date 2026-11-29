import base64
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha1, sha256
import json
from pathlib import Path
from subprocess import check_output
import sys
from zipfile import ZipFile

REPO = "maininimassimo-bit/digital-stargate-manual"
V103 = "5eacfae590fe26374af8db078be84301b67d6789"
COVERAGE = dict(requirements=4920, criteria=14521, ownerCriteriaOpen=19,
                scientificAxesOpen=25, scientificFamiliesOpen=7, scientificClosures=0)
SOURCES = (
    ("resampled", "d144d1212a34cfd51bd25dd90af2bbad00b9a6fd",
     "bkl046-ic1805-igaps-resampled-background-variance-v1", "BKL046-IC1805-IGAPS-rumore-ricampionato-v1",
     "fdda66d8e350d4baf6210a0ef50d11e590627a5ba92e3da21463f323ce04859c"),
    ("paired", "e22ab561e879abd05d3d523b96dd6bb3f91ee009",
     "bkl046-ic1805-igaps-paired-background-variance-v1", "BKL046-IC1805-IGAPS-rumore-pose-appaiate-v1",
     "041554004f929f6433bdcf37319326b3d1f3ce686a572e14cfe5578e49a8884e"),
    ("epoch", "ce9a874ce7898a59fe775d74ee2b0e2f1151bfdc",
     "bkl046-ic1805-igaps-training-only-background-variance-v1", "BKL046-IC1805-IGAPS-varianza-indipendente-v1",
     "8f03978937eb0839be6ea15e36235c6b56a57a1a0d1f703ab21f334de3c8cfbc"),
    ("field", "13b88f0f166978b7d79114c3ed2536e280d9d998",
     "bkl046-igaps-cross-field-background-variance-v1", "BKL046-IGAPS-varianza-trasferimento-campi-v1",
     "507257eaee26f3548b051e55cb5d9210e93d613d8b613846d893d862ae28ceeb"),
)
ANCHORS = (
    ("ledger", "rendiconto-v103.json", "ee4d3036eaf598bab2a612a1e1b7722eab1f7fb9f72587a16eb2d8a296dccd53"),
    ("knowledge", "conoscenza-v103.json", "8d6c1d7436acd97704643a07dc7be70f5607ee195aa91ba538ece0f8a022ba04"),
)
PRIOR_ZIP = "88e80703da864bd737b8eb56f072826148f256806e39ff656fd5f7fd8fa1823f"
DOSSIER_DIGEST = "127ec442dad584f58af505128054e3ad9e9df696564161c92bf8fe803aa5c264"
SUBJECT = "0b029846da0412875e26595e2ead8361bc35fcef2c882ec2be95303b9582bdd1"


def digest(raw):
    return sha256(raw).hexdigest()


def data(value):
    return (json.dumps(value,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()


def put(path, raw):
    if path.exists():
        if path.read_bytes() != raw:
            raise ValueError(f"Replay differs: {path}")
    else:
        with path.open("xb") as out:
            out.write(raw)


def acquire(task, capture, online):
    key, commit, path = task
    full = f"docs/project/{path}"
    copy = capture/f"{key}.json"
    if online:
        url = f"repos/{REPO}/contents/{full}?ref={commit}"
        meta = json.loads(check_output(["gh","api",url]))
        if meta["path"] != full or meta["encoding"] != "base64":
            raise ValueError(f"GitHub locator differs: {full}")
        put(copy,data(dict(commit=commit,path=full,blob=meta["sha"],
                           base64="".join(meta["content"].split()))))
    record = json.loads(copy.read_bytes())
    raw = base64.b64decode(record.pop("base64"),validate=True)
    computed = sha1(f"blob {len(raw)}\0".encode()+raw,usedforsecurity=False).hexdigest()
    if record != dict(commit=commit,path=full,blob=computed):
        raise ValueError(f"Git metadata differs: {key}")
    return key, (raw,dict(record,sha256=digest(raw)))


def compare_archive(archives, archive_sha, members):
    for path in archives:
        if digest(path.read_bytes()) != archive_sha:
            raise ValueError(f"Archive hash differs: {path}")
        with ZipFile(path) as store:
            for name,raw in members.items():
                if store.namelist().count(name)!=1 or store.read(name)!=raw:
                    raise ValueError(f"Archive member differs: {path}: {name}")


def main(out, volume, mirror, online):
    capture = out/"git"
    capture.mkdir(exist_ok=True)
    tasks = [(k,V103,f"bkl046-residual-evidence-v103/{n}") for k,n,_ in ANCHORS]
    tasks += [(k,c,f"{f}/{leaf}") for k,c,f,_,_ in SOURCES
              for leaf in ("riepilogo.json","protocollo-finale.json")]
    tasks = [(k if i<len(ANCHORS) else k+"-"+Path(path).stem,c,path)
             for i,(k,c,path) in enumerate(tasks)]
    with ThreadPoolExecutor(max_workers=4) as pool:
        fetched = dict(pool.map(lambda task:acquire(task,capture,online),tasks))
    for key,_,expected in ANCHORS:
        if digest(fetched[key][0]) != expected:
            raise ValueError("v103 state differs")
    prior_name = "BKL046-rendiconto-v103.zip"
    compare_archive((volume/"BKL046-rendiconto-v103-preparazione"/prior_name,mirror/prior_name),
                    PRIOR_ZIP,{n:fetched[k][0] for k,n,_ in ANCHORS})
    ledger, old = [json.loads(fetched[k][0]) for k in ("ledger","knowledge")]
    if (ledger["coverage"] != COVERAGE or ledger["knowledgeSha256"] != ANCHORS[1][2]
        or ledger["finalKnowledgeAccepted"] or ledger["completeGithubTransferVerified"]
        or len(ledger["axes"])!=25 or not all(r["open"] for r in ledger["axes"])
        or len(ledger["ownerCriteria"])!=19
        or not all(r["status"]=="NOT_YET_SATISFIED" for r in ledger["ownerCriteria"])):
        raise ValueError("Status differs from authoritative prior ledger")
    reports, pins = {}, {}
    for key, _, _, folder, archive in SOURCES:
        summary, protocol = (fetched[key+"-"+name] for name in ("riepilogo","protocollo-finale"))
        zipname = folder+".zip"
        compare_archive((volume/folder/zipname,mirror/zipname),archive,
                        {"riepilogo.json":summary[0],"protocollo-finale.json":protocol[0]})
        report = json.loads(summary[0])
        if (report.get("scientificClosure",False) or report.get("scienceClosures",0)
            or report.get("nativeExecutions",0)):
            raise ValueError("Unexpected scientific execution or closure")
        reports[key] = report
        pins[key] = dict(summary=summary[1],protocol=protocol[1],archiveSha256=archive)
    field = [r for r in reports["field"]["rows"] if r["side"]==7]
    if len(field)!=3 or sorted(r["evaluated"] for r in field)!=[25,30,211]:
        raise ValueError("IGAPS evaluation scope changed")
    dossier = volume/f"DSG-Shared-BKL046-Stream34-revisione-v11-{SUBJECT[:12]}"/"fascicolo.json"
    raw = dossier.read_bytes()
    if digest(raw)!=DOSSIER_DIGEST:
        raise ValueError("Exact Stream34 dossier changed")
    current = json.loads(raw)
    lane_files = sorted(p.name for p in dossier.parent.iterdir() if p.is_file())
    if (current["subjectSha256"]!=SUBJECT or current["status"]!="PENDING_INDEPENDENT_REVIEW"
        or current["nativeAdmissionRequested"]
        or lane_files!=["candidata-v11.zip","confronto-versioni.json","fascicolo.json","riscontro-runtime.json"]):
        raise ValueError("Live review directory changed; re-evaluate independently")
    transition = dict(subjectSha256=SUBJECT,dossierSha256=DOSSIER_DIGEST,scope=current["scope"],
        localDossierState=current["status"], admissionRequested=False,
        requiredSequence=[
            "Verify authenticated separate trust pin and signed exact-subject ARB approval.",
            "Verify signed RQ approval pinning the actual ARB receipt.",
            "Validate authenticated deployment approval and current owner/peer enrollment.",
            "Recheck exact host/runtime/input/storage pins, process inventory and memory thresholds.",
            "Request authentic exclusive admission from the canonical coordinator before any native start.",
            "Retain all native File/hash/close, sample, process lifetime and failed-file outcomes separately.",
        ],
        note="Separate implementation clearance for an older subject does not authorize v11. "
             "Stream34 witnesses remain distinct from scientific closure on application images.")
    knowledge = dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V104",parentSha256=ANCHORS[1][2],
                     baseVersion=old["baseVersion"],baseDeliverySha256=old["baseDeliverySha256"],
                     sourcePins=pins,findings=reports,nativeTransition=transition,
                     scientificClosures=0,finalKnowledgeAccepted=False)
    kw = data(knowledge)
    axes = [dict(r,additionalEvidenceV104=list(pins),currentNextActionV104=transition)
            if r["id"]=="NOISE_FLUX/3" else r for r in ledger["axes"]]
    if sum("currentNextActionV104" in r for r in axes)!=1:
        raise ValueError("Axis mapping is not unique")
    ledger.update(schema="BKL046_RESIDUAL_EVIDENCE_V104_ADDENDUM",previousLedgerSha256=ANCHORS[0][2],
                  knowledgeSha256=digest(kw),additionalSourcePinsV104=pins,axes=axes)
    put(out/"conoscenza-v104.json",kw)
    put(out/"rendiconto-v104.json",data(ledger))


if __name__=="__main__":
    out,volume,mirror=map(Path,sys.argv[1:4])
    if sys.argv[4] not in ("online","offline"):
        raise ValueError("Expected online or offline")
    main(out,volume,mirror,sys.argv[4]=="online")
