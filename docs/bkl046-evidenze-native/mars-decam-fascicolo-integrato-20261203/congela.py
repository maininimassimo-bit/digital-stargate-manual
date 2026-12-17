"""Freeze the tested DECam source and evidence as one exact review subject."""
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT=Path("O:/")
OUT=Path(__file__).parent
FILES={
    "late_binding": ("BKL046-MARS-DECam-vincolo-tentativo-20261203", ("lega.py", "riscontro.json")),
    "profile_assembly": ("BKL046-MARS-DECam-assemblaggio-profilo-20261203", ("assembla.py", "libreria-decam.js")),
    "inputs": ("BKL046-MARS-DECam-ingressi-piano-20261203", ("piano-candidato.json",)),
    "startup": ("BKL046-MARS-DECam-avvio-monouso-20261203", ("avvio.py", "collaudo.json")),
    "pipe": ("BKL046-MARS-DECam-attesta-mailbox-20261203", ("pipe_locale.py",)),
    "peer": ("BKL046-MARS-DECam-SPFC-pipe-20261203", ("attesta.py",)),
    "ntfs": ("BKL046-MARS-DECam-identita-NTFS-20261203", ("custodia_output.py","identita_artefatti.py","reply_upload.py","spfc_pipe.py")),
    "profile": ("BKL046-MARS-DECam-profilo-pipe-20261203", ("profilo_padre.py",)),
    "mailbox": ("BKL046-MARS-DECam-pubblicazione-padre-20261203", ("trasporto.py",)),
    "consent": ("BKL046-MARS-DECam-consenso-pipe-20261203", ("duplex.py",)),
    "acceptance": ("BKL046-MARS-DECam-produttore-ponte-v347", ("accettazione-padre.py",)),
    "science": ("BKL046-MARS-DECam-sequenza-v1", ("sequenza.py","verifica_esiti.py")),
    "terminal": ("BKL046-MARS-DECam-ricevuta-terminale-20261203", ("padre.py","terminale.py","riscontro.json")),
    "window": ("BKL046-MARS-DECam-chiusura-terminale-20261203", ("chiusura.py", "riscontro.json")),
    "win32_window": ("BKL046-MARS-DECam-Gaia-chiusura-v1", ("chiusura_gaia.py","finestra.ps1")),
    "observation": ("BKL046-MARS-DECam-Gaia-parent-R4-v1", ("original_parent.py",)),
    "r4_transport": ("BKL046-MARS-DECam-trasporto-R4-v1", ("r4_live.py",)),
    "integrated": ("BKL046-MARS-DECam-flusso-chiusura-R4-20261203", ("ciclo.py","collauda.py","testimone.py","riscontro.json")),
}
R4_PINS={
    "CURRENT.json":"da446f4272522fd192f6de3dab61fb63b22a0f4f8491772ae4475ca0cb2518dd",
    "MANIFEST-R4.json":"61d38f0160ba2650cea167e7e1a5fbe5af1d4b448ddc085f2f8845f36e7a4150",
    "coordinator.py":"d09aab4e9e1d20841503dbd6f4a520b7a2d4b738eeb06adecd339f7cf59b2335",
    "original-parent-adapter.cjs":"2fe08ef35c126f97b9fce3e382070acf21070ebe8c76fcf5519dc393024464a2",
}
EVIDENCE_COMMIT="70db50ab5438b8cdeac487cecd9f779a9f3b916e"

def digest(data):
    return sha256(data).hexdigest()

def encode(data):
    return (json.dumps(data,sort_keys=True,ensure_ascii=True,indent=2,allow_nan=False)+"\n").encode()

def save(path,data):
    if path.exists():
        if path.read_bytes()!=data:
            raise ValueError(f"Existing review artifact differs: {path.name}")
        return
    with path.open("xb") as file:
        file.write(data)

def main():
    r4=Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1")
    for name,pin in R4_PINS.items():
        assert digest((r4/name).read_bytes())==pin,name
    members={}
    pins=[]
    for role,(directory,names) in FILES.items():
        for name in names:
            body=(ROOT/directory/name).read_bytes()
            target=f"{role}/{name}"
            members[target]=body
            pins.append(dict(path=target,sha256=digest(body),byteLength=len(body)))
    evidence=json.loads(members["integrated/riscontro.json"])
    assert evidence["installedR4Isolated"] and evidence["realOrdinaryWindowClose"]
    assert not evidence["canonicalAdmissionRequested"] and not evidence["nativePixInsight"]
    assert [row["case"] for row in evidence["cases"]]==["valid","bad-baseline","expired-close"]
    assert evidence["cases"][0]["windowClosedOrdinarily"] and evidence["cases"][0]["originalExitCode"]==0
    assert all(row["isolatedReservationRetained"] for row in evidence["cases"][1:])
    plan=json.loads(members["inputs/piano-candidato.json"])
    subject=dict(schema="BKL046_DECAM_INTEGRATED_OFFLINE_REVIEW_SUBJECT_V1",
         operation="BKL046_MARS_DECAM_REFERENCE_DIAGNOSTIC_001",descriptorSha256=plan["descriptorSha256"],
         evidenceCommit=EVIDENCE_COMMIT,files=sorted(pins,key=lambda row:row["path"]),installedR4=R4_PINS,
         scope="Exact integrated source and offline evidence for review. External dependencies remain required.",
         productionLauncherQualified=False,canonicalAdmissionRequested=False,scientificClosures=0,
         requiredBeforeNative=[
           "Reconcile the historical reservation only under the approved exclusive procedure.",
           "Qualify available output and scratch capacity on the actual native launch volume.",
           "Review and bind the actual DECam authority service and original parent entry to this subject.",
           "Verify installed runtime, original window provider, isolated profile and read-only input custody.",
           "Obtain the canonical coordinator admission before starting PixInsight.",
         ])
    subject_raw=encode(subject)
    save(OUT/"soggetto.json",subject_raw)
    members["soggetto.json"]=subject_raw
    archive=OUT/"fascicolo-decam-integrato.zip"
    if not archive.exists():
        with ZipFile(archive,"x",compression=ZIP_DEFLATED,compresslevel=9) as output:
            for name,data in sorted(members.items()):
                entry=ZipInfo(name,date_time=(2026,12,3,0,0,0))
                entry.compress_type=ZIP_DEFLATED
                output.writestr(entry,data)
    with ZipFile(archive) as check:
        assert check.namelist()==sorted(members)
        assert all(check.read(name)==data for name,data in members.items())
    print(json.dumps(dict(subjectSha256=digest(subject_raw),archiveSha256=digest(archive.read_bytes()),
                          members=len(members),replicatedCases=len(evidence["cases"])),sort_keys=True))

if __name__=="__main__":
    main()
