"""Stage the exact science controller candidate without changing deployment pins."""
from hashlib import sha256
import json
from pathlib import Path
import sys

BASE=Path("O:/BKL046-MARS-ZTF-V9-Orientation-Plan-Bridge-20261207")
CLAIM=Path("O:/BKL046-MARS-ZTF-V9-R18-R2-Acquisizione-Fasi-20261208")
R18=Path("O:/BKL046-API-probe-R4-Soggetto-Comune-R18-R2-20261208")
BASE_PIN="ee2792a831a099b284217baa3d0d9a1f354ae7805142e6010bf7cec02dcd4eea"
OLD={
    "CURRENT":"da446f4272522fd192f6de3dab61fb63b22a0f4f8491772ae4475ca0cb2518dd",
    "MANIFEST-R4":"61d38f0160ba2650cea167e7e1a5fbe5af1d4b448ddc085f2f8845f36e7a4150",
    "coordinator":"d09aab4e9e1d20841503dbd6f4a520b7a2d4b738eeb06adecd339f7cf59b2335",
    "original-parent-adapter":"2fe08ef35c126f97b9fce3e382070acf21070ebe8c76fcf5519dc393024464a2",
    "operation-descriptor":"3ff4d09d4eccf9226f5fbd16fc0810e10f0d8a1a9f037fe354cff17cf2b960f7",
}
R18_MANIFEST="cd021f71c4809c836b8c6f294f2784c67d31575b95a348d299202e91eb23fab2"
R18_SUBJECT="accfec588da141221ce1ada16b37a9ab59131624e4b42f8dc73cedaa0b461478"


def digest(raw):
    return sha256(raw).hexdigest()


def require(condition,error):
    if not condition:
        raise ValueError(error)


def pinned(path,want):
    raw=path.read_bytes()
    require(digest(raw)==want,f"PIN:{path.name}")
    return raw


def encode(data):
    return (json.dumps(data,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()


def main(root,output):
    manifest=json.loads(pinned(BASE/"manifest.json",BASE_PIN))
    require(manifest["nativeAdmission"] is False,"BASE_SCOPE")
    subject=json.loads(pinned(R18/"soggetto.json",R18_SUBJECT))
    draft=json.loads(pinned(R18/"CURRENT.proposto.json",subject["proposedCurrentSha256"]))
    pinned(R18/"MANIFEST-R4.proposto.json",R18_MANIFEST)
    require(draft["state"]=="DRAFT_REQUIRES_COMMON_ARB_RQ" and draft["reviews"]=={} and
            draft["manifestSha256"]==R18_MANIFEST,"CURRENT_DRAFT")
    replacements={
        "launcher/autorita.cjs":pinned(CLAIM/"autorita.cjs","7f9155968d2b6c8402f5dc73bff77206aa04646a12c8be590b4a42f7e3fed365"),
        "launcher/ponte-stdio.cjs":pinned(CLAIM/"ponte-stdio.cjs","1f3e7cb34d8a49d86b41f01b2f0e32cb73f320880069e3befcaa0bd3f8f19c82"),
        "launcher/controllore_r4.py":pinned(root/"controllore_r4.py","89725339dd6e40fb193d2a49179d7a5e3c0bf94b815a43754a6856efb3c61af2"),
    }
    added={"launcher/acquisizione_controllore.py":pinned(root/"acquisizione_controllore.py",
                        "7ad3316793f923cce438ed864a2d5998c1af3149bf1f390ae15d274243e69bde")}
    files={}
    for entry in manifest["files"]:
        leaf=entry["file"]
        path=Path(leaf)
        require(not path.is_absolute() and ".." not in path.parts and path.as_posix()==leaf and leaf not in files,
                "BASE_PATH")
        data=pinned(BASE/path,entry["sha256"])
        require(len(data)==entry["bytes"],"BASE_LENGTH")
        files[leaf]=replacements.get(leaf,data)
    require(len(files)==164 and replacements.keys()<=files.keys() and not (added.keys()&files.keys()),"PACKAGE_CLOSURE")
    files.update(added)
    audit={}
    for subject_id,value in OLD.items():
        pin=value.encode()
        audit[subject_id]=dict(sha256=value,paths=[leaf for leaf,raw in sorted(files.items()) if pin in raw])
    require(all(row["paths"] for row in audit.values()),"REBIND_SCOPE")
    report=dict(schema="BKL046_MARS_V9_CONTROLLER_CANDIDATE_V1",
                stage="REVIEW_CANDIDATE_REQUIRES_OPERATIONAL_R4_REBIND",
                baseManifestSha256=BASE_PIN,commonTechnicalSubjectSha256=R18_SUBJECT,
                proposedCommonManifestSha256=R18_MANIFEST,verifiedOperativeCurrentSha256=None,
                descriptorSha256=OLD["operation-descriptor"],operativeSignaturesPresent=False,
                changed=sorted(replacements),added=sorted(added),previousPins=audit,
                installedFilesWritten=False,nativeAdmissionRequested=False,
                files=[dict(file=leaf,sha256=digest(raw),bytes=len(raw)) for leaf,raw in sorted(files.items())])
    output.mkdir()
    for leaf,raw in files.items():
        path=output/leaf
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(raw)
    (output/"manifest-candidata.json").write_bytes(encode(report))
    print(json.dumps({"files":len(files),"manifestSha256":digest(encode(report))},sort_keys=True))


if __name__=="__main__":
    main(*(Path(x) for x in sys.argv[1:]))