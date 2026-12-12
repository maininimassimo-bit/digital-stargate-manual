from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import sys
import zipfile

HERE=Path(__file__).parent
ROOT=HERE.parent
SOURCES={
    "BKL046-MARS-v12-attestazione-SCM-candidata-20261204":(
        "prepara.py","collauda.py","riscontro.json","candidata/manifest.json",
        "candidata/worker-config.json","candidata/service/service-config.json",
        "candidata/service/r4_originals.py","candidata/service/workload.py"),
    "BKL046-MARS-v12-scambio-SCM-replica-20261204":("scambia.py","collauda.py","riscontro.json"),
    "BKL046-MARS-v12-attestazione-ricevuta-20261204":(
        "verifica-ricevuta.py","verifica-chiave.cjs","fixture.py","collauda.cjs","riscontro.json"),
    "BKL046-MARS-SCM-catena-storica-verificata-20261204":("verifica.py","riscontro.json"),
    "BKL046-MARS-v12-oggetto-recupero-20261203":("oggetto.json",),
    "BKL046-MARS-v12-fascicolo-commissioning-20261204":(
        "ispeziona-output.py","collauda-output.py","riscontro-output.json","fascicolo.py"),
}
REPORT_PINS={
    "BKL046-MARS-v12-attestazione-SCM-candidata-20261204/candidata/manifest.json":
        "85d24cdb6ae122e5dc9c040ca7a9c8c57dc59d1214eb5e3037363829c71f6b79",
    "BKL046-MARS-v12-attestazione-SCM-candidata-20261204/riscontro.json":
        "6f62ad5b1cb7ceb516b7f0446a756f36b0baadc65e754b12cce4f53bdcc9d82e",
    "BKL046-MARS-v12-scambio-SCM-replica-20261204/riscontro.json":
        "4e096fd0a774ec026665aed1aa498cb416b1101dcfbca65af4ff127ef5f0f89a",
    "BKL046-MARS-v12-attestazione-ricevuta-20261204/riscontro.json":
        "1fb9a3777f4a25042f0d72d458ef46b23e7ef089bfba43b50a03eb3f4011418e",
    "BKL046-MARS-SCM-catena-storica-verificata-20261204/riscontro.json":
        "36d26007ee6ba91e0b4a751a4d895f1bff3a355d78547918b74649913fac2a96",
    "BKL046-MARS-v12-oggetto-recupero-20261203/oggetto.json":
        "3032fe8ef24187e615529fa93a34b18a51eea333d3497b0a3c313b2eb169497c",
}
PUBLIC_COMMITS=[
    "54aebc50b05112b5106da79f5e65a7ad559a2ef7",
    "b0865b1be6c4d0a48c8a2165376623fbe9392088",
    "068ed8fd255cdf33e2bc931d3c15dc9401c9a1aa",
    "6738fab0f4aa45543159b1c0ed814286fbb4b863",
]


def need(value,message):
    if not value:
        raise ValueError(message)


def digest(data):
    return sha256(data).hexdigest()


def encode(row):
    return (json.dumps(row,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()


def stable(path,raw):
    if path.exists():
        need(raw==path.read_bytes(),"STAGED_RECORD_DIFFERS")
    else:
        with path.open("xb") as file:
            file.write(raw)


def collect():
    entries={}
    for folder,names in SOURCES.items():
        for name in names:
            relative=f"{folder}/{name}"
            path=PurePosixPath(relative)
            need(not path.is_absolute() and ".." not in path.parts and relative not in entries,"PATH_SCOPE")
            for ancestor in [ROOT.joinpath(*path.parts[:i]) for i in range(1,len(path.parts)+1)]:
                need(not ancestor.lstat().st_file_attributes&1024,"REPARSE_POINT")
            data=ROOT.joinpath(*path.parts).read_bytes()
            need(0<len(data)<=65536,"CONTENT_SCOPE")
            if relative in REPORT_PINS:
                need(digest(data)==REPORT_PINS[relative],"FROZEN_REPORT_PIN")
            entries[relative]=data
    candidate_dir="BKL046-MARS-v12-attestazione-SCM-candidata-20261204/candidata"
    manifest=json.loads(entries[f"{candidate_dir}/manifest.json"])
    for name,pin in manifest["stagedFiles"].items():
        need(digest(entries[f"{candidate_dir}/{name}"])==pin,"CANDIDATE_FILE_PIN")
    need(manifest["authorizesAnyAction"] is False,"UNEXPECTED_AUTHORITY")
    return entries,manifest


def verify_archive(path,entries):
    with zipfile.ZipFile(path) as archive:
        need(archive.testzip() is None and sorted(archive.namelist())==sorted(entries),"ZIP_MEMBERS")
        for key,data in entries.items():
            need(archive.read(key)==data,"ZIP_READBACK")


def main():
    report=Path(sys.argv[1])
    entries,manifest=collect()
    subjects={"schema":"BKL046_MARS_V12_SCM_REVIEW_DOSSIER_V1","reservation":manifest["reservation"],
              "bootId":manifest["bootId"],"attempt":manifest["attempt"],"publicEvidenceCommits":PUBLIC_COMMITS,
              "members":{k:{"sha256":digest(v),"bytes":len(v)} for k,v in sorted(entries.items())},
              "pending":["protected output inventory with elevated token",
                         "production transition assembly under both locks and exact review",
                         "independent ARB then RQ and authorized deployment",
                         "fresh real service receipt and independent SCM process observation",
                         "production trust and distinct signed recovery mandates"],
              "productionDeploymentApproved":False,"serviceStartAuthorized":False,"recoveryAuthorized":False}
    raw=encode(subjects)
    stable(HERE/"soggetto.json",raw)
    entries["soggetto.json"]=raw
    archive=HERE/"MARS-v12-fascicolo-commissioning.zip"
    if not archive.exists():
        with zipfile.ZipFile(archive,"x") as package:
            for name,data in sorted(entries.items()):
                entry=zipfile.ZipInfo(name,date_time=(2026,12,4,0,0,0))
                entry.external_attr=0o100644<<16
                package.writestr(entry,data)
    verify_archive(archive,entries)
    raw_report=encode({"schema":"BKL046_MARS_V12_SCM_REVIEW_DOSSIER_CHECK_V1",
                       "archivesVerified":len(entries),"candidateSha256":REPORT_PINS[
                        "BKL046-MARS-v12-attestazione-SCM-candidata-20261204/candidata/manifest.json"],
                       "subjectSha256":digest(raw),"zipSha256":digest(archive.read_bytes()),
                       "liveProtectedOutputKnown":False,"registryWritten":False,"serviceStarted":False})
    stable(report,raw_report)
    print(raw_report.decode(),end="")


if __name__=="__main__":
    main()