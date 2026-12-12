from ast import literal_eval
from io import BytesIO
import json
from pathlib import Path
import runpy
import subprocess
import sys
import types
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED


HERE = Path(__file__).resolve().parent
OLD = Path("O:/BKL051-M51-F06-candidata-loader-sigillato-20261204")
BUILDER = Path("O:/BKL051-M51-F06-overlay-revisione-20261204/congela-launcher.py")
BUILDER_PIN = "22af10e896184e2db04826a678347b540ae4c7ada90c9f2c4bf9850d7478848a"
OLD_ZIP = "61182370f9b5cb4eec714b1e2796430d98a3910229766d8ff8ecb8a3a59c9530"
OLD_SUBJECT = "3bc62de1a69ce8114881938aa71de6eaedacbf4e03bbe27201fea85281dff08e"
HANDOFF = "launcher/handoff.cjs"


def need(condition,message):
    if not condition:
        raise ValueError(message)


def main():
    root = Path(sys.argv[1])
    need(root.drive=="O:" and not root.exists(),"F06_NEW_OFFLINE_STAGE")
    from hashlib import sha256
    need(sha256(BUILDER.read_bytes()).hexdigest()==BUILDER_PIN,"F06_PINNED_BUILDER")
    mod = runpy.run_path(str(BUILDER))
    sha,encode,checked,write = (mod[k] for k in ("sha","encode","checked","write"))
    with ZipFile(BytesIO(checked(OLD/"F06-M51-loader-sigillato-candidata.zip",OLD_ZIP))) as archive:
        need(len(archive.namelist()) == len(set(archive.namelist())) == 158,"F06_ARCHIVE_SCOPE")
        files = {name:archive.read(name) for name in archive.namelist()}
    old_subject = files["review-subject.json"]
    need(sha(old_subject)==OLD_SUBJECT,"F06_SUBJECT")
    historical = json.loads(old_subject)
    original_members = json.loads(files["launcher/launcher-manifest.json"])
    need(original_members==historical["launcherMembersSha256"] and len(original_members)==24,"F06_LAUNCHER_SCOPE")
    for name,pin in original_members.items():
        need(sha(files["launcher/"+name])==pin,"F06_ARCHIVED_MODULE")
    changed = {HANDOFF}
    raw = files[HANDOFF]
    anchor = b"""   return new Promise((resolve,reject)=>{
      pipe.once('error',reject);
      pipe.end(frame,()=>resolve());
   });"""
    raw = raw.replace(b"\r\n",b"\n")
    need(raw.count(anchor)==1,"F06_PINNED_HANDOFF_EDIT")
    replacement = b"""   return new Promise((resolve,reject)=>{
      const deadline=process.hrtime.bigint()+15000000000n;
      let settled=false;
      const error=()=>Error('F06_HANDOFF_TIMEOUT');
      const timer=setTimeout(()=>finish(error()),15000);
      const childClosed=()=>finish(Error('F06_HANDOFF_PARENT_EXITED'));
      const pipeClosed=()=>finish(Error('F06_HANDOFF_PIPE_CLOSED'));
      function finish(failure){
         if(settled)return;
         settled=true;
         clearTimeout(timer);
         child.removeListener('exit',childClosed);\n         child.removeListener('close',childClosed);
         pipe.removeListener('close',pipeClosed);
         pipe.removeListener('error',finish);
         if(failure){
            pipe.once('error',()=>{});
            pipe.destroy();
            reject(failure);
         }else resolve();
      }
      child.once('exit',childClosed);\n      child.once('close',childClosed);
      pipe.once('close',pipeClosed);
      pipe.once('error',finish);
      try {
         pipe.end(frame,()=>{
            if(process.hrtime.bigint()>=deadline)finish(error());
            else if(child.exitCode!==null||child.signalCode!==null)childClosed();
            else finish();
         });
      } catch(failure){finish(failure);}
   });"""
    files[HANDOFF] = raw.replace(anchor,replacement)
    members=dict(original_members)
    members["handoff.cjs"]=sha(files[HANDOFF])
    files["launcher/launcher-manifest.json"]=encode(members)
    archive_entry = "package/"+mod["ENTRY"]
    entry = files[archive_entry]
    fields = mod["assignment_map"](entry)

    def json_assignment(name):
        return json.loads(literal_eval(fields[name].value.args[0]))

    old_material = json_assignment("MATERIAL")
    deployment = json_assignment("DEPLOYMENT")
    node = deployment["nodeRecord"]
    checked(Path(node["path"]),node["sha256"],node["byteLength"])
    sentinel=files["review-only.invalid.json"]
    need(json.loads(sentinel)==dict(protocol="DSG_OFFLINE_INVALID_AUTHORITY_SENTINEL",operationRef=mod["OPERATION"]),
         "F06_OFFLINE_SENTINEL")
    need(sha(sentinel)==deployment["trustSha256"] and deployment["verifierSha256"]==members["authority.cjs"],
         "F06_BOUND_TEST_AUTHORITY")
    root.mkdir()
    ledger=root/"ledger"
    ledger.mkdir()
    identity=ledger.lstat()
    policy=dict(ledger=dict(path=ledger.as_posix(),identity=f"{identity.st_dev & 0xFFFFFFFF}:{identity.st_ino}:{identity.st_birthtime_ns}"),
                trustSha256=sha(sentinel),verifierSha256=members["authority.cjs"])
    bound_entry=mod["rebind"](entry,old_material,deployment,policy,members)
    files[archive_entry]=bound_entry
    index=json.loads(files["package/sources.json"])
    index["root"]=str(root/"package")
    need(len(index["modules"])==125,"F06_SOURCE_COUNT")
    for row in index["modules"]:
        raw=files["package/"+row["path"]]
        if row["path"]==mod["ENTRY"] or "package/"+row["path"] in changed:
            row.update(sha256=sha(raw),byteLength=len(raw))
        need(sha(raw)==row["sha256"] and len(raw)==row["byteLength"],"F06_SOURCE_PIN")
    index_raw=encode(index)
    files["package/sources.json"]=index_raw
    manifest=json.loads(files["package/bootstrap-manifest.json"])
    checked(Path(sys.executable),manifest["pythonExecutableSha256"])
    need(historical["bootstrapBinding"]==mod["binding"](manifest) and sys.version==manifest["pythonVersion"],
         "F06_BOOTSTRAP_BASE")
    manifest.update(loaderPath=str(root/"package"/"loader.py"),sourcesManifestPath=str(root/"package"/"sources.json"),
                    sourcesManifestSha256=sha(index_raw))
    files["package/bootstrap-manifest.json"]=encode(manifest)
    binding=mod["binding"](manifest)
    subject=encode(dict(protocol=mod["SUBJECT"],bootstrapBinding=binding,launcherMembersSha256=members))
    files["review-subject.json"]=subject
    files["rejected-historical-subject.json"]=encode(dict(subjectSha256=OLD_SUBJECT,bootstrapBinding=historical["bootstrapBinding"]))
    allowed=changed|{archive_entry,"launcher/launcher-manifest.json","package/bootstrap-manifest.json",
             "package/sources.json","review-subject.json","rejected-historical-subject.json"}
    with ZipFile(OLD/"F06-M51-loader-sigillato-candidata.zip") as archive:
        need({name for name,raw in files.items() if raw!=archive.read(name)}==allowed,"F06_UNEXPECTED_DIFF")
    for name,raw in files.items():
        parts=name.split("/")
        need(all(p and p not in (".","..") and ":" not in p and "\\" not in p for p in parts),"F06_MEMBER_PATH")
        write(root/name,raw)

    loader_path=root/"package"/"loader.py"
    verifier=types.ModuleType("f06_deadline_review_sources")
    verifier.__file__=str(loader_path)
    exec(compile(checked(loader_path,manifest["loaderSha256"]),str(loader_path),"exec"),verifier.__dict__)
    sources=verifier.VerifiedSources(index_raw,sha(index_raw)).install()
    from tools.scientific_transients._calibration_pair_operator_entry import MATERIAL
    from tools.scientific_transients.review_subject import review_subject
    need(encode(MATERIAL)==encode(old_material) and sources.assert_intact()
         and review_subject(binding,members)==sha(subject),"F06_PYTHON_BOUND_SUBJECT")
    node_result=subprocess.run([node["path"],str(root/"check.cjs"),str(root)],capture_output=True,timeout=30)
    need(node_result.returncode==0,node_result.stderr.decode(errors="replace"))
    checked_node=json.loads(node_result.stdout)
    need(checked_node["verifiedLauncherModules"]==24 and checked_node["subjectSha256"]==sha(subject)
         and checked_node["historicalSubjectRejected"] and checked_node["sentinelRejectedByAuthority"],
         "F06_NODE_BOUND_SUBJECT")

    local=root/"F06-M51-candidata-loader-e-handoff-limitato.zip"
    with ZipFile(local,"x",compression=ZIP_DEFLATED) as archive:
        for name,raw in sorted(files.items()):
            archive.writestr(ZipInfo(name,(2026,12,4,0,0,0)),raw,compress_type=ZIP_DEFLATED)
    with ZipFile(local) as archive:
        need(set(archive.namelist())==set(files) and all(archive.read(name)==raw for name,raw in files.items()),"F06_ZIP_READBACK")
    stored=HERE/local.name
    write(stored,local.read_bytes())
    summary=dict(schema="BKL051_F06_M51_BOUNDED_HANDOFF_REBOUND_V1",oldArchiveSha256=OLD_ZIP,
                 oldSubjectSha256=OLD_SUBJECT,subjectSha256=sha(subject),archiveSha256=sha(stored.read_bytes()),
                 releaseContainsProductionAuthority=False,nativeTrialStarted=False,admissionRequested=False,
                 launcherModules=24,pythonModules=125,changedEntries=sorted(allowed),
                 archivedOnPhysicalK=True,node=checked_node,pythonSubjectVerified=True)
    write(HERE/"riscontro-handoff-limitato.json",(json.dumps(summary,indent=2,sort_keys=True)+"\n").encode())
    print(json.dumps({"subjectSha256":sha(subject),"archiveSha256":summary["archiveSha256"]}))


if __name__=="__main__":
    main()