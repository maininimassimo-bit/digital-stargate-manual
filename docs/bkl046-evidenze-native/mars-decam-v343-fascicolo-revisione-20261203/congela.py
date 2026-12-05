"""Freeze the exact MARS v343 implementation and replica evidence for independent review."""
from hashlib import file_digest,sha256
import json
import os
from pathlib import Path
import runpy
import sys
import zipfile

STAGES = {
    "geometria": ("BKL046-MARS-DR2-DECam-descrittore-geometria-20261203",
                 "92b9971487e58887e23260cbdd51ebe20ad7ed283d98c831d0f404bc7e1347fe"),
    "custodia": ("BKL046-MARS-DECam-v343-custodia-Gaia-20261203",
                 "9f2a0810a051654398d01bdf318d51ff60bd4d57ec6ade251b2a5c3cf55b7443"),
    "launcher": ("BKL046-MARS-DECam-v343-cablaggio-r3-20261203",
                 "b28ecd1919af9730412bdf82efd407890074c12d8b345e3a51601d633be64508"),
    "generazione": ("BKL046-MARS-DECam-v343-generazione-avvio-20261203",
                   "5719177d84abc6fb39519e760b009a5d007efeff7157f70d439c35184371256c"),
    "fd3": ("BKL046-MARS-DECam-v343-FD3-preflight-20261203",
            "8370dd1d133c953f160ce86924b486860b4f22279e5c673ca9ab56d1f3507088"),
    "r4-replica": ("BKL046-MARS-DECam-v343-R4-replica-20261203",
                   "d476b7594ef74a294c52a32360c815de2a98ca672ec1e9e2b34c5c43474628e4"),
    "uscita-qt": ("BKL046-MARS-DECam-v343-esito-Qt-replica-20261203",
                  "f020a28f249796362bb6b6a212ee03933fa6f2fb5cb55b4f52a6f1a1e5355aa8"),
}
R4_PINS = {
    "CURRENT.json":"da446f4272522fd192f6de3dab61fb63b22a0f4f8491772ae4475ca0cb2518dd",
    "MANIFEST-R4.json":"61d38f0160ba2650cea167e7e1a5fbe5af1d4b448ddc085f2f8845f36e7a4150",
    "coordinator.py":"d09aab4e9e1d20841503dbd6f4a520b7a2d4b738eeb06adecd339f7cf59b2335",
    "original-parent-adapter.cjs":"2fe08ef35c126f97b9fce3e382070acF21070ebe8c76fcf5519dc393024464a2".lower(),
}
ZIP = "857b7fd3e041a309b1b987023361f5ec6c3dc7bf9d384a878a753b37d8ef1559"
DESCRIPTOR = "87de96a7244cae86df004de20f01e372c4c9ccc5421d292d11b8cec9c3fe5b32"


def require(ok, label):
    if not ok:
        raise ValueError(label)


def digest(raw):
    return sha256(raw).hexdigest()


def file_hash(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


def encode(data):
    return (json.dumps(data,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()


def write(path,raw):
    with path.open("xb") as stream:
        stream.write(raw)


def main(h, physical, coordinator, node, output):
    before=(coordinator/"state"/"active.json").read_bytes()
    reports={}
    artefacts={}
    for key,(name,pin) in STAGES.items():
        local=(physical/name/"riscontro.json").read_bytes()
        source=(h/name/"riscontro.json").read_bytes()
        require(local==source and digest(source)==pin,"REPORT_PIN:"+name)
        reports[key]=json.loads(source)
        artefacts[f"evidence/{key}.json"]=source
    candidate=physical/STAGES["launcher"][0]
    source_zip=candidate/"sorgenti-candidate.zip"
    require(file_hash(source_zip)==ZIP and file_hash(h/candidate.name/source_zip.name)==ZIP,"WIRED_ARCHIVE_PIN")
    with zipfile.ZipFile(source_zip) as archive:
        members=reports["launcher"]["members"]
        require(set(archive.namelist())=={*members,"riscontro.json"}
                and digest(archive.read("riscontro.json"))==STAGES["launcher"][1],"WIRED_ARCHIVE_SCOPE")
        for path,pin in members.items():
            raw=archive.read(path)
            require(digest(raw)==pin and (candidate/path).read_bytes()==raw,"WIRED_MEMBER_PIN")
            artefacts[f"candidate/{path}"]=raw
    for name,pin in R4_PINS.items():
        raw=(coordinator/name).read_bytes()
        require(digest(raw)==pin,"INSTALLED_R4_PIN:"+name)
        artefacts[f"r4/{name}"]=raw
    entry_path=candidate/"parent"/"ingresso.py"
    entry=runpy.run_path(str(entry_path))
    require(entry["DESCRIPTOR"]==DESCRIPTOR,"WRONG_PARENT_SCOPE")
    # Keep the actual Python modules loaded by the candidate, including imports
    # from the existing package that are absent from its source archive.
    python_modules={}
    for module in list(sys.modules.values()):
        location=getattr(module,"__file__",None)
        if not location:
            continue
        path=Path(location)
        if not path.is_absolute() or path.suffix!=".py" or not path.is_relative_to(physical):
            continue
        name=path.relative_to(physical).as_posix()
        raw=path.read_bytes()
        python_modules[name]=digest(raw)
        artefacts[f"imported-o/{name}"]=raw
    require(all(any(name.endswith("/"+leaf) for name in python_modules) for leaf in
                ("lifecycle_gaia.py","avvio_gaia.py","preflight_comune.py","custodia_gaia.py",
                 "custodia_preferenze.py","r4_live.py","original_parent.py","chiusura_gaia.py")),
            "PYTHON_MODULE_SCOPE")
    require(reports["r4-replica"]["canonicalActiveUnchanged"] and
            reports["uscita-qt"]["accepted"]["originalHandleVerified"] and
            not reports["uscita-qt"]["nativeStarted"],"EVIDENCE_SCOPE")
    plan=json.loads(artefacts["candidate/descrittore-candidato-Gaia-v3.json"])
    require(digest(artefacts["candidate/descrittore-candidato-Gaia-v3.json"])==DESCRIPTOR
            and plan["fieldsInOrder"]==["Orion","M20"],"FIELD_SCOPE")
    profile=json.loads(artefacts["candidate/riscontro-profilo-candidato.json"])
    settings=Path(os.environ["APPDATA"])/"Pleiades"
    require(not (settings/profile["settingsSlotFile"]).exists(),"SLOT_ALREADY_OCCUPIED")
    require({item.name:file_hash(item) for item in settings.glob("*.settings")}==profile["existingSettingsSha256"],
            "ORDINARY_PROFILE_CHANGED")
    require((coordinator/"state"/"active.json").read_bytes()==before,"CANONICAL_RECORD_CHANGED")
    subject={"schema":"BKL046_MARS_DECAM_V343_TECHNICAL_REVIEW_SUBJECT_V1","operation":plan["operation"],
        "descriptorSha256":DESCRIPTOR,"launcherSourceArchiveSha256":ZIP,
        "state":"TECHNICAL_CANDIDATE_REQUIRES_INDEPENDENT_REVIEW_AND_NATIVE_PREFLIGHT",
        "installedR4":R4_PINS,
        "runtime":{"nodeSha256":file_hash(node),"pythonSha256":file_hash(Path(sys.executable)),
                   "pixInsightSha256":plan["runtime"]["PixInsight.exe"]["sha256"]},
        "catalog":{"mars":plan["runtime"]["MARS"],"gaiaDr3Sp":plan["gaiaDr3Sp"]},
        "loadedPythonModules":python_modules,
        "materialsVerifiedInPriorScopedTests":list(STAGES),
        "nativeOutstanding":["Reconcile the retained admission before any canonical admission",
                             "Approve independent reviews of the exact production deployment subject",
                             "Attest the isolated slot and Gaia readback under the real process",
                             "Run SPFC then MGC on the bound positive and negative inputs"],
        "members":{name:{"sha256":digest(raw),"bytes":len(raw)} for name,raw in sorted(artefacts.items())}}
    subject_raw=encode(subject)
    package=output/"fascicolo-v343.zip"
    with zipfile.ZipFile(package,"x",compression=zipfile.ZIP_DEFLATED) as archive:
        for name,raw in sorted({**artefacts,"soggetto.json":subject_raw}.items()):
            item=zipfile.ZipInfo(name)
            item.compress_type=zipfile.ZIP_DEFLATED
            archive.writestr(item,raw)
    with zipfile.ZipFile(package) as archive:
        require(set(archive.namelist())=={*artefacts,"soggetto.json"},"FROZEN_ARCHIVE_SCOPE")
        for name,raw in artefacts.items():
            require(archive.read(name)==raw,"FROZEN_ARCHIVE_READBACK")
        require(archive.read("soggetto.json")==subject_raw,"FROZEN_SUBJECT_READBACK")
    write(output/"soggetto.json",subject_raw)
    write(output/"riscontro.json",encode({"archiveSha256":file_hash(package),"subjectSha256":digest(subject_raw),
        "verifiedMembers":len(artefacts),"loadedPythonModules":len(python_modules),"canonicalActiveSha256":digest(before),
        "canonicalAdmission":False,"pixInsightStarted":False,"scientificClosures":0}))


if __name__=="__main__":
    main(*(Path(x) for x in sys.argv[1:]))
