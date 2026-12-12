from hashlib import sha1,sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile, ZipInfo

STORE, INDEX, OUT = map(Path,sys.argv[1:])
SUBJECT="4ed8b8d81306b071e700f0930575e7e0de1830f3b28c3963a3c4a3817c5a2994"
EVIDENCE_HEAD="8667d16661678e85dce09ae23fad7c9d9686dc36"


def sha(data):
    return sha256(data).hexdigest()


def git_blob(data):
    return sha1(b"blob "+str(len(data)).encode("ascii")+b"\x00"+data).hexdigest()


def encode(value):
    return json.dumps(value,ensure_ascii=True,indent=2,sort_keys=True,allow_nan=False).encode("ascii")+b"\n"


def file_check(directory,name,git):
    expected="docs/project/"+directory.lower()+"/"+name
    if git["filename"]!=expected or git["status"]!="added" or Path(name).name!=name:
        raise ValueError(f"GitHub component scope differs: {name}")
    file=STORE/directory/name
    data=file.read_bytes()
    if git_blob(data)!=git["sha"]:
        raise ValueError(f"Archived component differs from Git tree: {file.name}")
    return data


def main():
    raw=INDEX.read_bytes()
    references=json.loads(raw)
    if len(references)!=18 or len({row["folder"] for row in references})!=18 or references[-1]["commit"]!=EVIDENCE_HEAD:
        raise ValueError("Component inventory differs")
    blobs={}
    manifest=[]
    for row in references:
        if not row["files"]:
            raise ValueError("Empty tracked component")
        pins=[]
        for git in row["files"]:
            name=git["filename"].rsplit("/",1)[-1]
            data=file_check(row["folder"],name,git)
            key=row["folder"]+"/"+name
            if key in blobs:
                raise ValueError("Duplicate archive key")
            blobs[key]=data
            pins.append(dict(path=key,byteLength=len(data),sha256=sha(data),gitBlob=git["sha"]))
        manifest.append(dict(component=row["folder"],commit=row["commit"],files=pins))

    subject=blobs["BKL046-MARS-ZTF-soggetto-scientifico-20261204/soggetto.json"]
    if sha(subject)!=SUBJECT or json.loads(subject)["nativeLaunchAuthority"]:
        raise ValueError("Unexpected scientific subject")
    r4=json.loads(blobs["BKL046-MARS-ZTF-R4-replica-integrata-20261204/riscontro.json"])
    if (r4["canonicalAdmissionRequested"] or not r4["replicaReservationBoundToPipe"]
            or not r4["cases"]["normal"]["releaseReceiptVerified"]
            or any(v["releaseReceiptVerified"] for k,v in r4["cases"].items() if k!="normal")):
        raise ValueError("Replica scope differs")
    fits_receipt=json.loads(blobs["BKL046-MARS-ZTF-ingressi-codificati-20261204/riscontro.json"])
    working_fits=[]
    for field in ("Orion","M20"):
        pin=fits_receipt["fields"][field]["output"]
        path=STORE/"BKL046-MARS-ZTF-ingressi-codificati-20261204"/pin["name"]
        data=path.read_bytes()
        if sha(data)!=pin["sha256"] or len(data)!=pin["byteLength"]:
            raise ValueError(f"Prepared FITS differs: {field}")
        working_fits.append({"role":field,**pin})
    package=dict(schema="BKL046_MARS_ZTF_COMPONENT_REVIEW_PACKAGE_V1",
                 evidenceHead=EVIDENCE_HEAD,previousScienceSubjectSha256=SUBJECT,
                 gitIndexSha256=sha(raw),components=manifest,workingFitsExternal=working_fits,
                 knownNativePrerequisites=[
                     "Approved original v12 recovery and separate v13 UI qualification.",
                     "Exact production launcher and callbacks assembled and bound to the reviewed trusted runtime.",
                     "Distinct independent signed revisions and frozen numerical allowances.",
                     "Native DR3/SP profile, exact wavelength/QE readback, orientation, XISF write policy and available capacity.",
                     "Canonical R4 admission, real original process exit and verified receipt.",
                 ],
                 admitsNativeLaunch=False,productionSignaturesPresent=False,scientificClosures=0)
    body=encode(package)
    (OUT/"fascicolo.json").write_bytes(body)
    archive=OUT/"fascicolo-componenti.zip"
    all_data={"fascicolo.json":body,**blobs}
    with ZipFile(archive,"w") as z:
        for name,data in sorted(all_data.items()):
            z.writestr(ZipInfo(name),data)
    with ZipFile(archive) as z:
        if z.testzip() is not None or len(z.infolist())!=len(all_data):
            raise ValueError("Archive structure differs")
        for name,expected in all_data.items():
            if sha(z.read(name))!=sha(expected):
                raise ValueError("Archive entry differs")
    result=dict(packageSha256=sha(archive.read_bytes()),subjectSha256=sha(body),
                verifiedGitFiles=len(blobs),components=len(manifest),verifiedExternalFits=2,
                eligibleForNativeLaunch=False)
    print(encode(result).decode("ascii").strip())


if __name__=="__main__":
    main()