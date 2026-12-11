"""Build and recheck a non-deployable technical review artifact."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

ROOT=Path(__file__).resolve().parent
MIRROR=Path("U:/coordinatore-r4-bkl046")
HEX="0123456789abcdef"

def digest(value):
    return sha256(value).hexdigest()

def encode(value):
    return (json.dumps(value,sort_keys=True,indent=2)+"\n").encode()

def pinned(file,pin):
    data=file.read_bytes()
    if digest(data)!=pin:
        raise ValueError(f"fixed input differs: {file.name}")
    return data

def archive(files):
    output=BytesIO()
    with ZipFile(output,"w",ZIP_DEFLATED) as bundle:
        for leaf,raw in sorted(files.items()):
            item=ZipInfo(leaf,(2020,1,1,0,0,0))
            item.compress_type=ZIP_DEFLATED
            bundle.writestr(item,raw)
    return output.getvalue()

def verify(raw,subject_sha):
    with ZipFile(BytesIO(raw)) as package:
        names=package.namelist()
        if len(names)!=len(set(names)):
            raise ValueError("duplicate archive member")
        subject_raw=package.read("subject.json")
        if digest(subject_raw)!=subject_sha:
            raise ValueError("technical subject changed")
        subject=json.loads(subject_raw)
        pins=subject["memberSha256"]
        if set(names)!={"subject.json"}|set(pins):
            raise ValueError("archive member set differs")
        for leaf,pin in pins.items():
            if digest(package.read(leaf))!=pin:
                raise ValueError("archive member changed")
    return subject

def main():
    protocol=(ROOT/"protocollo.json").read_bytes()
    spec=json.loads(protocol)
    files={leaf:pinned(Path(row["path"]),row["sha256"]) for leaf,row in spec["members"].items()}
    for tag,item in spec["evidence"].items():
        name=item["dir"]+".zip"
        local=pinned(Path("O:/")/item["dir"]/name,item["archive"])
        assert local==pinned(MIRROR/name,item["archive"])
        with ZipFile(BytesIO(local)) as parent:
            evidence=parent.read("riepilogo.json")
        row=json.loads(evidence)
        assert not row["admissionRequested"] and row["nativeExecutions"]==row["scientificClosures"]==0
        files[f"evidence/{tag}.json"]=evidence
    files["protocollo.json"]=protocol
    scope=dict(schema="BKL046_DRIZZLE_TECHNICAL_REVIEW_SUBJECT_V1",scope="LAYOUT_12_BYTES_ONLY",
               operation=spec["operation"],memberSha256={key:digest(data) for key,data in files.items()},
               r4ManifestSha256=spec["r4ManifestSha256"],pixInsightExeSha256=spec["pixSha256"],
               openItems=spec["openItems"],launchAuthorized=False,productionSubject=False)
    subject=encode(scope)
    pin=digest(subject)
    files["subject.json"]=subject
    packet=archive(files)
    assert verify(packet,pin)==scope
    for replacement in (dict(files,**{"runtime/prepara.py":b"changed"}),dict(files,**{"unexpected.cjs":b"extra"})):
        try:
            verify(archive(replacement),pin)
        except ValueError:
            pass
        else:
            raise AssertionError("altered package accepted")
    out=Path(sys.argv[1])
    out.mkdir()
    (out/"subject.json").write_bytes(subject)
    (out/"fascicolo-tecnico.zip").write_bytes(packet)
    summary=dict(schema="BKL046_DRIZZLE_TECHNICAL_REVIEW_READBACK_V1",sourceMembers=len(spec["members"]),
        evidenceReports=len(spec["evidence"]),archiveMembers=len(files),subjectSha256=pin,
        technicalArchiveSha256=digest(packet),openItems=spec["openItems"],rejectsChanges=True,
        productionSubject=False,admissionRequested=False,nativeExecutions=0,scientificClosures=0)
    (out/"riepilogo.json").write_bytes(encode(summary))
    print(json.dumps(summary,sort_keys=True))

if __name__=="__main__":
    main()
