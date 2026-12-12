"""Local offline recovery archive for the frozen v1.146 document and historical reports."""
from hashlib import file_digest, sha256
import json
from pathlib import Path
import tempfile
import sys
import zipfile

MEMBERS = {
    "publisher/v571.zip": ("DSG-Shared-BKL046-v571-capsula-b35286574ee8/BKL046-v571-v1146-capsula-locale.zip",
                          "16276ed6372b09cec3f600cb0a0f77359b95c47c6367b42d98e0dd09d4d345fd", 35754463),
    "publisher/verifica.py": ("DSG-Shared-BKL046-v571-capsula-b35286574ee8/capsule.py",
                             "996be9a9c2eb340e47a7b02642990054b608cdfb2aaed5d041ce2e4d734f492b",6344),
    "reports/originali.zip": ("BKL046-conoscenza-capsula-autonoma-20261203/BKL046-v1146-708-originali.zip",
                             "2ff8995eede97b63081dabd9acadd66b021cb5b4e92e096c17ceed8c2bba5ad4",25770278),
    "reports/verifica.py": ("BKL046-conoscenza-capsula-autonoma-20261203/capsula.py",
                            "2539f80f5ec94fadddbe9161cd8fc12d380f7ba7285198ad0638e9b7b95664a2",6492),
}
KNOWLEDGE_SHA = "7b11789d0616b54cb002c506f0bd2c4e4cfb123a0569f8c409a09da67b2e567e"
KNOWLEDGE_BYTES = 1153824341
ROOT_MANIFEST = dict(schema="BKL046_OFFLINE_KNOWLEDGE_AND_REPORTS_V1",
                     knowledgeSha256=KNOWLEDGE_SHA, knowledgeBytes=KNOWLEDGE_BYTES,
                     originalReports=708,
                     files={key:dict(sha256=pin,bytes=size) for key,(_,pin,size) in MEMBERS.items()},
                     scientificClosures=0, deliveryFromGitHubAlone=False)

def require(condition, label):
    if not condition:
        raise ValueError(label)

def canonical(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False)+"\n").encode("utf-8")

def digest(path):
    with path.open("rb") as source:
        return file_digest(source, "sha256").hexdigest()

def copy(reader, writer, total, expected):
    sha = sha256()
    remaining = total
    while remaining:
        block = reader.read(min(remaining, 1024*1024))
        require(block, "TRUNCATED_MEMBER")
        remaining -= len(block)
        sha.update(block)
        writer.write(block)
    require(not reader.read(1) and sha.hexdigest() == expected, "MEMBER_DIGEST")

def build(root, bundle):
    with zipfile.ZipFile(bundle,"x") as package:
        package.writestr(zipfile.ZipInfo("manifest.json"),canonical(ROOT_MANIFEST))
        for name, (relative,pin,size) in MEMBERS.items():
            src = root / relative
            require(src.stat().st_size == size, "SOURCE_SIZE")
            info = zipfile.ZipInfo(name)
            info.file_size = size
            with src.open("rb") as reader, package.open(info,"w") as writer:
                copy(reader,writer,size,pin)

def verify(bundle, output):
    with tempfile.TemporaryDirectory(prefix="bkl046-v1146-readback-", dir=output.parent) as temp:
        folder = Path(temp)
        with zipfile.ZipFile(bundle) as package:
            require(sorted(package.namelist()) == sorted(["manifest.json",*MEMBERS]), "BUNDLE_MEMBER_SET")
            require(package.read("manifest.json") == canonical(ROOT_MANIFEST), "BUNDLE_MANIFEST")
            restored = {}
            for name, (_,pin,size) in MEMBERS.items():
                target = folder / name
                target.parent.mkdir(exist_ok=True)
                require(package.getinfo(name).file_size == size, "MEMBER_SIZE")
                with package.open(name) as reader, target.open("xb") as writer:
                    copy(reader,writer,size,pin)
                require(digest(target) == pin, "RESTORE_DIGEST")
                restored[name] = target

        def load(name):
            script = restored[name]
            pin = MEMBERS[name][1]
            raw = script.read_bytes()
            require(sha256(raw).hexdigest() == pin, "VERIFIER_PIN")
            scope = {"__name__":"archived_verifier", "__file__":str(script)}
            exec(compile(raw,str(script),"exec"),scope)
            return scope["verify"]

        publisher_out = folder/"publisher-result.json"
        load("publisher/verifica.py")(restored["publisher/v571.zip"],publisher_out)
        publisher = json.loads(publisher_out.read_bytes())
        knowledge = publisher["verifiedMembers"]["objects/Conoscenza-PixInsight-v1.146.json"]
        require(knowledge == {"bytes":KNOWLEDGE_BYTES,"sha256":KNOWLEDGE_SHA}, "KNOWLEDGE_MEMBER")
        original = load("reports/verifica.py")(restored["reports/originali.zip"])
        require(original["exactOriginals"]==708 and original["uncompressedBytes"]==925181579, "REPORT_SCOPE")
    summary = dict(schema=ROOT_MANIFEST["schema"], capsuleSha256=digest(bundle),
                   capsuleBytes=bundle.stat().st_size, restoredKnowledge=knowledge,
                   originalReports=original["exactOriginals"], originalReportBytes=original["uncompressedBytes"],
                   publisherObjects=publisher["verifiedPublisherObjects"],
                   reusedDependencies=publisher["verifiedReusedDependencies"],
                   originalArchiveSha256=original["capsuleSha256"],
                   offlineReadbackVerified=True, deliveryFromGitHubAlone=False, scientificClosures=0)
    with output.open("xb") as out:
        out.write(canonical(summary))

if __name__ == "__main__":
    mode, *args = sys.argv[1:]
    {"build":build,"verify":verify}[mode](*(Path(arg) for arg in args))