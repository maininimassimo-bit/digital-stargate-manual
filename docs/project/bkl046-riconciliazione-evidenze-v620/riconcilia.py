"""Reconcile PR #659 additions without changing scientific or Owner status."""
from collections import Counter
from hashlib import sha1,sha256
import json
from pathlib import Path
import re

HERE=Path(__file__).parent
ROOT=HERE.parent
HEAD="1a7c47e1e4aac695041d7983fcd295976c536418"
BASE="827bd822fcc8e661f057fa3cf8648cb2c8e3c561"
TREE="6a762c1068bd6c0db0efb98e5b86992550bf0388"
VERSION=re.compile(r"-v([0-9]+)$",re.I)

def digest(raw):
    return sha256(raw).hexdigest()

def pinned(path,pin):
    raw=path.read_bytes()
    if digest(raw)!=pin:
        raise ValueError(f"Pin differs for {path.name}")
    return json.loads(raw)

def verify_inventory(tree, delta):
    by_path={row["path"]:row for row in tree["tree"]}
    folders={}
    for folder in ROOT.iterdir():
        version=VERSION.search(folder.name)
        if folder.is_dir() and version:
            folders.setdefault(int(version[1]),[]).append(folder)
    inventory=[]
    for diff in sorted(delta["files"],key=lambda row:row["path"]):
        path=diff["path"]
        prefix, section, project, *rest=path.split("/")
        version=VERSION.search(project)
        if (prefix,section)!=("docs","project") or not version or diff["status"]!="added":
            raise ValueError(f"Unexpected path in delta: {path}")
        ordinal=int(version[1])
        stored=by_path[path]
        local=[]
        for folder in folders.get(ordinal,[]):
            named=folder.joinpath(*rest)
            candidates=[named] if named.is_file() else list(folder.glob("*/"+rest[-1]))
            for candidate in candidates:
                if not candidate.is_file() or candidate.stat().st_size!=stored["size"]:
                    continue
                raw=candidate.read_bytes()
                if sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()==stored["sha"]:
                    local.append(raw)
        if not local or stored["sha"]!=diff["sha"]:
            raise ValueError(f"No verified local counterpart for {path}")
        inventory.append({"version":ordinal,"path":path,"bytes":stored["size"],
                          "gitBlob":stored["sha"],"sha256":digest(local[0])})
    if set(item["version"] for item in inventory)!=set(range(583,620)) or len(inventory)!=191:
        raise ValueError("Unexpected verified version or file count")
    return inventory,by_path

def delivery(inventory,by_path):
    parent=ROOT/"BKL046-conoscenza-inventario-consegna-v590"
    prior=pinned(parent/"inventario-locale.json","80e5917c24bdfa9222bf07933344dbb0b742f2da38295740e4a61eb2db9ffb84")
    old_tree=pinned(parent/"albero.json","3d81b8412f781a15d4b2c16be9cc6173409e9abcd6f19a8258fef99d511dc400")
    old={row["path"]:row["sha"] for row in old_tree["tree"] if row["type"]=="blob"}
    previous=prior["reports"]
    if len(previous)!=708 or [row["ordinal"] for row in previous]!=list(range(708)):
        raise ValueError("Historical order differs")
    v591=json.loads((ROOT/"BKL046-conoscenza-background-neutralization-v591/riscontro-v591.json").read_bytes())
    reliable={(row["path"].split("/")[-1],row["sha256"]) for row in inventory if row["version"]==591}
    additions=set()
    for row in v591["reports"]:
        n=row["ordinal"]
        if previous[n]["sha256"]!=row["sha256"] or (row["file"],row["sha256"]) not in reliable:
            raise ValueError(f"Original not verified for ordinal {n}")
        additions.add(n)
    if additions!=set(range(305,317)):
        raise ValueError("Unexpected BN historical transfer")
    exact,portable=set(),set()
    for report in previous:
        for key,destination in (("exactPaths",exact),("portablePaths",portable)):
            paths=report[key]
            if any(path not in old or by_path[path]["sha"]!=old[path] for path in paths):
                raise ValueError("Historical public artifact moved or changed")
            if paths:
                destination.add(report["ordinal"])
    if exact & additions or portable & additions or exact & portable or len(exact)!=31 or len(portable)!=6:
        raise ValueError("Historical delivery count differs")
    exact|=additions
    return {"reportsLocal":708,"exactOriginalsOnGit":len(exact),"portableOnGit":len(portable),
            "withoutVerifiedGitCounterpart":708-len(exact)-len(portable),
            "originalsStillDue":708-len(exact),"exactHistoricalOrdinalsZeroBased":sorted(exact),
            "portableHistoricalOrdinalsZeroBased":sorted(portable),"fullKnowledgeFileVerifiedRemotely":False}

def main():
    before=pinned(ROOT/"BKL046-riconciliazione-evidenze-v582/matrice-v582.json",
                  "f86e48aaa5b1a92b5b4ca44694efcf99111c2028281dfdb058c9c3b6b634b670")
    delta=pinned(HERE/"delta-git.json","e0b50519d99488a3f7424cb3d796c717e3cd2b474ad7933a7b167321bd3e6967")
    tree=pinned(HERE/"albero.json","e911677a7c19bbab211f81b6475d1826887423ff112edd21b7227a21a180d049")
    if (delta["head"],delta["base"],delta["total"],delta["status"])!=(HEAD,BASE,37,"ahead") or (
            tree["sha"]!=TREE or tree["truncated"]):
        raise ValueError("Git range differs")
    if len(before["axesOpen"])!=25 or len(before["ownerCriteriaOpen"])!=19 or before["scientificClosures"]:
        raise ValueError("Previous scope differs")
    inventory,by_path=verify_inventory(tree,delta)
    archive=delivery(inventory,by_path)
    additions=[
        {"scope":"PSF_PIXEL","evidence":[584,585],"level":"historical arithmetic, synthetic independent formulation",
         "remaining":"Held-out observed source morphology, physical reference and native replication"},
        {"scope":"NOISE_FLUX","evidence":[583,586,587,588,589],"level":"synthetic uncertainty and DECam injection",
         "remaining":"Absolute observed source truth, physical calibration and intended-domain coverage"},
        {"scope":"DIFFUSE_BACKGROUND","evidence":[587,588,589,591,592],
         "level":"historical build 1706 behavior and measured synthetic or injection response",
         "remaining":"Native 1719 capture and repeat under frozen protocol, independent real morphology"},
        {"scope":"VERSION_BACKEND","evidence":list(range(593,620)),
         "level":"pinned components, fixture and isolated R4 protocols, and actual GUI test witnesses",
         "remaining":"Review and qualify integrated launcher, reconcile MARS hold, admitted native captures"},
    ]
    info={"schema":"BKL046-EVIDENCE-MATRIX-v620","head":HEAD,"base":BASE,"tree":TREE,
          "previousMatrix":"f86e48aaa5b1a92b5b4ca44694efcf99111c2028281dfdb058c9c3b6b634b670",
          "scopeCounts":before["scopeCounts"],"openAxes":before["axesOpen"],
          "openOwnerCriteria":before["ownerCriteriaOpen"],"criteriaPromoted":0,"scientificClosures":0,
          "newEvidenceByFamily":additions,"delivery":archive,"verifiedPublicEvidence":inventory}
    raw=(json.dumps(info,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
    output=HERE/"matrice-v620.json"
    if not output.exists():
        with output.open("xb") as file:
            file.write(raw)
    if output.read_bytes()!=raw:
        raise ValueError("Matrix is not reproducible")
    print(json.dumps({"matrixSha256":digest(raw),"files":len(inventory),
        "versions":len(Counter(r["version"] for r in inventory)),"delivery":archive}))

if __name__=="__main__":
    main()
