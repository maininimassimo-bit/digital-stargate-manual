from hashlib import sha256
import ast
import importlib
import json
from pathlib import Path
import subprocess
import sys
import types
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

NODE_CHECK = """
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const [root,prior,trust]=process.argv.slice(1);
const hash=raw=>crypto.createHash('sha256').update(raw).digest('hex');
const dir=path.join(root,'launcher');
const subjectRaw=fs.readFileSync(path.join(root,'review-subject.json'));
const subject=JSON.parse(subjectRaw);
const manifest=fs.readFileSync(path.join(dir,'launcher-manifest.json'));
const verify=require(path.join(dir,'pinned-loader.cjs')).verifyPackage;
const config={directory:dir,manifestSha256:hash(manifest),bootstrapBinding:subject.bootstrapBinding,
    expectedSubjectSha256:hash(subjectRaw)};
assert.equal(verify(config).moduleCount,24);
const priorConfig={...config,expectedSubjectSha256:prior};
assert.throws(()=>verify(priorConfig),/F06_PACKAGE_SUBJECT/);
const trustRaw=fs.readFileSync(trust);
require(path.join(dir,'authority.cjs')).readTrust(trustRaw,hash(trustRaw));
console.log(JSON.stringify({verifiedLauncherMembers:24,priorSubjectRejected:true,ephemeralTrustParsed:true}));
"""


def digest(data):
    return sha256(data).hexdigest()


def read(path, pin, length=None):
    raw=path.read_bytes()
    if digest(raw)!=pin or (length is not None and len(raw)!=length):
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def archive_review(stage, archive):
    root = stage/"candidate"
    files = {path.relative_to(root).as_posix():path for path in root.rglob("*") if path.is_file()}
    files["REVIEW-ONLY-public-keys.json"] = stage/"REVIEW-ONLY-public-keys.json"
    hashes = {}
    with ZipFile(archive,"x",compression=ZIP_DEFLATED) as z:
        for name,path in sorted(files.items()):
            raw=path.read_bytes()
            hashes[name]=digest(raw)
            item=ZipInfo(name)
            item.compress_type=ZIP_DEFLATED
            z.writestr(item,raw)
    with ZipFile(archive) as z:
        if len(z.namelist())!=len(hashes) or set(z.namelist())!=set(hashes):
            raise ValueError("Review archive entries differ")
        for name,pin in hashes.items():
            if digest(z.read(name))!=pin:
                raise ValueError("Review archive readback differs")
    return len(hashes),digest(archive.read_bytes())


def main(stage,node,archive):
    state = Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1/state/active.json")
    before = digest(state.read_bytes())
    root = stage/"candidate"
    pkg = root/"package"
    report = json.loads((root/"receipt-review-only.json").read_bytes())
    manifest_path=pkg/"bootstrap-manifest.json"
    manifest = json.loads(read(manifest_path, report["bootstrapManifestSha256"]))
    loader_raw=read(Path(manifest["loaderPath"]),manifest["loaderSha256"])
    index_raw=read(Path(manifest["sourcesManifestPath"]),manifest["sourcesManifestSha256"])
    boot=read(pkg/"bootstrap.py",manifest["bootstrapSha256"])
    if digest(Path(sys.executable).read_bytes())!=manifest["pythonExecutableSha256"] or sys.version!=manifest["pythonVersion"]:
        raise ValueError("Python runtime mismatch")
    entry = next(ast.literal_eval(node.value) for node in ast.parse(boot).body
                 if isinstance(node,ast.Assign) and node.targets[0].id=="ENTRY")
    if digest(entry.encode("ascii"))!=manifest["entrySha256"]:
        raise ValueError("Bootstrap entry mismatch")
    library=types.ModuleType("_dsg_pinned_source_loader")
    exec(compile(loader_raw,manifest["loaderPath"],"exec"),library.__dict__)
    loader=library.VerifiedSources(index_raw,manifest["sourcesManifestSha256"]).install()
    entry_module=importlib.import_module(manifest["entryModule"])
    verdict=importlib.import_module("tools.scientific_transients.calibration_pair_events")
    contract=importlib.import_module("tools.scientific_transients.native_dark_entry")
    changed=loader.sources[verdict.__name__][2]
    if changed!="9af1b22b85d975e335e5c1ddbbb39511ddef6198ce894c61f0fc665cbdef8c66":
        raise ValueError("Integrated event code differs")
    if len(loader.sources)!=125 or not loader.assert_intact():
        raise ValueError("Verified source map differs")
    rows=entry_module.MATERIAL["nativeLibraries"]
    if {r["name"] for r in rows}!=set(contract.CALIBRATION_PAIR_LIBRARIES):
        raise ValueError("Native library set differs")
    for row in rows:
        path=Path(row["path"])
        if path.parent!=pkg/"native":
            raise ValueError("Native library is outside qualified package")
        read(path,row["sha256"],row["byteLength"])
    native=next(r for r in rows if r["name"]=="native_calibration_pair_statistics.jsh")
    if native["sha256"]!="137b63c99242010e7f4eb02d64e94a111484f1f3fdd48396d18a9f67ec628bf2":
        raise ValueError("Integrated numeric code differs")
    trust=stage/"REVIEW-ONLY-public-keys.json"
    node_report=json.loads(subprocess.check_output([str(node),"-e",NODE_CHECK,str(root),
                           "a5b14d2adfed2ea708a14906317d45f9f5947f7fe2aa74574f107bb3894b38e5",
                           str(trust)],timeout=15))
    if digest(state.read_bytes())!=before or any((root/"output").iterdir()) or any((root/"ledger").iterdir()):
        raise ValueError("Review state drift")
    members, archive_hash=archive_review(stage,archive)
    print(json.dumps(dict(report, **node_report, archiveSha256=archive_hash, archivedFiles=members,
        verifiedPythonSources=len(loader.sources), invocationsSent=[],entryImportedButNotCalled=True,
        canonicalStateUnchanged=True, scientificClosures=0),indent=2))


if __name__=="__main__":
    main(*(Path(value) for value in sys.argv[1:]))
