"""Verify historical publication bytes against the current Git tree."""
from collections import Counter,defaultdict
from hashlib import file_digest,sha1,sha256
import json
from pathlib import Path
import re
from zipfile import ZipFile

HEAD = "80a7ebf6487017272da903ef88af860878cdcc02"
TREE = "1f3f664a2f37fd520bd199cb6706ea77755449d1"
TREE_SHA = "3d81b8412f781a15d4b2c16be9cc6173409e9abcd6f19a8258fef99d511dc400"
REPORTS_SHA = "8f70099108fc3a0ca90341f681eb5d9d763096af7528d4ec6043779a34f1ec60"
CAPSULE_SHA = "16276ed6372b09cec3f600cb0a0f77359b95c47c6367b42d98e0dd09d4d345fd"
KNOWLEDGE_SHA = "7b11789d0616b54cb002c506f0bd2c4e4cfb123a0569f8c409a09da67b2e567e"
PORTABLE_SHA = "ff3c13941aadcec55092e07ea0e3481a3ca2f43ab698965933d33af8defe790c"
HINTS = {
    "absoluteDriveStrings": re.compile(rb'"[A-Za-z]:(?:\\\\|/)'),
    "uncStrings": re.compile(rb'"\\\\\\\\[A-Za-z0-9.]'),
    "emailLikeStrings": re.compile(rb'[A-Za-z0-9_.+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+){1,4}'),
    "referencesToExternalUrls": re.compile(rb'https?://'),
    "embeddedFitsOrNumpyFilenames": re.compile(rb'\.(?:fits(?:\.fz|\.gz)?|npz|npy)"',re.I),
}
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent


def metadata(path,pin):
    raw = path.read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError(f"Pin differs: {path.name}")
    return json.loads(raw)


def check_archive(path,pin):
    with path.open("rb") as stream:
        if file_digest(stream,"sha256").hexdigest()!=pin:
            raise ValueError(f"Archive differs: {path.name}")


def keep(file,obj):
    data = (json.dumps(obj,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
    if not file.exists():
        with file.open("xb") as stream:
            stream.write(data)
    if file.read_bytes()!=data:
        raise ValueError(f"Nonreproducible output: {file.name}")
    return sha256(data).hexdigest()


def audit_knowledge():
    path = ROOT/"DSG-Shared-BKL046-v571-capsula-b35286574ee8/BKL046-v571-v1146-capsula-locale.zip"
    check_archive(path,CAPSULE_SHA)
    with ZipFile(path) as z:
        leaf = "objects/Conoscenza-PixInsight-v1.146.json"
        size = z.getinfo(leaf).file_size
        with z.open(leaf) as content:
            sha256sum,git = sha256(),sha1(f"blob {size}\0".encode())
            while block:=content.read(4<<20):
                sha256sum.update(block)
                git.update(block)
        verified = json.loads(z.read("verification/Verifica-indipendente-conoscenza-v1.146-v1.json"))
        if (sha256sum.hexdigest()!=KNOWLEDGE_SHA or verified["knowledgeSha256"]!=KNOWLEDGE_SHA
                or verified["reportsEmbedded"]!=708 or verified["scientificClosures"]!=0):
            raise ValueError("Knowledge file or verification differs")
        return {"sha256":KNOWLEDGE_SHA,"bytes":size,"gitBlob":git.hexdigest(),"reportsEmbedded":verified["reportsEmbedded"]}


def audit_reports(blobs):
    portable_root = ROOT/"BKL046-conoscenza-fondo-stimato-v587"
    portable = metadata(portable_root/"manifest.json",PORTABLE_SHA)
    copies = {r["ordinal"]:r for r in portable["reports"] if r["localPathsReplaced"]}
    path = ROOT/"DSG-Shared-BKL046-v1146-report-bytes-0de09c8607a6/BKL046-v1146-report-source-bytes.zip"
    check_archive(path,REPORTS_SHA)
    items = []
    with ZipFile(path) as z:
        manifest = json.loads(z.read("manifest.json"))
        if [r["ordinal"] for r in sorted(manifest["reports"],key=lambda r:r["ordinal"])]!=list(range(708)):
            raise ValueError("Report index differs")
        for r in manifest["reports"]:
            n,pin = r["ordinal"],r["sha256"]
            data = z.read(f"objects/{pin}.json")
            if sha256(data).hexdigest()!=pin:
                raise ValueError(f"Archived report differs: {n}")
            oid = sha1(f"blob {len(data)}\0".encode()+data).hexdigest()
            exact = blobs.get((oid,len(data)),[])
            copied = []
            if n in copies:
                entry = copies[n]
                content = (portable_root/entry["file"]).read_bytes()
                if sha256(content).hexdigest()!=entry["sha256"] or entry["originalSha256"]!=pin or content==data:
                    raise ValueError("Portable copy does not match provenance")
                poid = sha1(f"blob {len(content)}\0".encode()+content).hexdigest()
                copied = blobs.get((poid,len(content)),[])
                if not copied:
                    raise ValueError("Published portable copy missing")
            state = "EXACT_IN_GIT_TREE" if exact else "PORTABLE_IN_GIT_TREE" if copied else "NO_VERIFIED_MATCH_IN_GIT_TREE"
            items.append({"ordinal":n,"file":r["filename"],"sha256":pin,"bytes":len(data),"state":state,
                          "exactPaths":sorted(exact),"portablePaths":sorted(copied),
                          "reviewHints":[name for name,pattern in HINTS.items() if pattern.search(data)]})
    return sorted(items,key=lambda r:r["ordinal"])


def main():
    tree = metadata(HERE/"albero.json",TREE_SHA)
    if tree["sha"]!=TREE or tree["truncated"]:
        raise ValueError("Incorrect Git tree")
    blobs = defaultdict(list)
    for row in tree["tree"]:
        if row["type"]=="blob":
            blobs[row["sha"],row["size"]].append(row["path"])
    knowledge = audit_knowledge()
    knowledge["exactPaths"] = sorted(blobs.get((knowledge["gitBlob"],knowledge["bytes"]),[]))
    items = audit_reports(blobs)
    if len({r["sha256"] for r in items})!=len(items):
        raise ValueError("Duplicate historical bytes under distinct ordinals")
    statuses = dict(Counter(r["state"] for r in items))
    pending = [r for r in items if r["state"]!="EXACT_IN_GIT_TREE"]
    overall = dict(Counter(k for r in pending for k in r["reviewHints"]))
    private_hash = keep(HERE/"inventario-locale.json",
                        {"ordinalBase":0,"head":HEAD,"archiveSha256":REPORTS_SHA,"knowledge":knowledge,"reports":items})
    public = {"schema":"BKL046-knowledge-delivery-audit-v590","head":HEAD,"gitTree":TREE,"gitTreeResponseSha256":TREE_SHA,
              "ordinalsBase":0,"historicalReportsBytes":sum(r["bytes"] for r in items),"historicalReportCount":len(items),
              "knowledge":{"sha256":knowledge["sha256"],"bytes":knowledge["bytes"],
                           "exactMatchInCheckedGitTree":bool(knowledge["exactPaths"])},
              "counts":statuses,"currentTreeVerifiedExactOrdinals":[r["ordinal"] for r in items if r["exactPaths"]],
              "currentTreeVerifiedPortableOrdinals":[r["ordinal"] for r in items if not r["exactPaths"] and r["portablePaths"]],
              "remainingOriginals":len(pending),"reviewHintsAmongRemainingOriginals":overall,
              "reviewHintsAreNotRightsOrDisclosureClearance":True,"privateInventorySha256":private_hash,
              "completeGithubTransferVerified":False,"scientificClosures":0}
    sha = keep(HERE/"riscontro.json",public)
    print(json.dumps({"sha256":sha,"counts":statuses,"knowledgeMatch":bool(knowledge["exactPaths"]),
                      "hints":overall,"remaining":len(pending)}))


if __name__ == "__main__":
    main()
