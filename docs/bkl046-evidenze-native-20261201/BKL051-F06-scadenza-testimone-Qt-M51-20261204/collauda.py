from hashlib import sha256
from pathlib import Path
import json
import subprocess
import sys
import tempfile
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED


HERE = Path(__file__).resolve().parent
PHYSICAL = HERE.parent
SOURCE = PHYSICAL / "BKL051-F06-candidata-v10.zip"
CANDIDATE = HERE / "F06-M51-operazione-candidata.zip"
SOURCE_SHA = "7c42814e79f61e076049faed542a9c2ac2f9e6cf12c75a8248564edbc8f68b5f"
CANDIDATE_SHA = "284f0c871892e4be320ccd5b0ef90e1407d7ba30bbeeda6b22f6635849ea39d9"
SUBJECT_SHA = "a37d298581f9b01742dbcd97e047b44cda43371f1f42ad5af86cd4ab966bf899"
R4 = Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1/state")
OPERATION = "05664aa9514d4debb235d72284e00693"
LEGACY_OPERATION = "3711a439a3db4040b7eb7cfcf1cd19e0"


def need(ok,message):
    if not ok:
        raise ValueError(message)


def digest(raw):
    return sha256(raw).hexdigest()


def replace_once(source, old, new):
    need(source.count(old)==1,"F06_GUI_FIXTURE_EDIT")
    return source.replace(old,new)


def harness(raw):
    source = raw.decode("utf-8").replace("\r\n","\n")
    injection = r"""
const Module=require('node:module');
const vm=require('node:vm');
const gatePath=require.resolve('./console-review-gate.cjs');
const gateModule=new Module(gatePath,module);
gateModule.filename=gatePath;
gateModule.paths=module.paths;
let fixtureOffset=0n;
vm.compileFunction(fs.readFileSync(gatePath,'utf8'),['require','module','process'])(
    gateModule.require.bind(gateModule),gateModule,{hrtime:{bigint:()=>process.hrtime.bigint()+fixtureOffset}});
require.cache[gatePath]=gateModule;
"""
    source = replace_once(source,"const {makeOperatorSession}",injection+"\nconst {makeOperatorSession}")
    source = replace_once(source,"const operation = '"+LEGACY_OPERATION+"';","const operation = '"+OPERATION+"';")
    source = replace_once(source,"    let reservation;","    fixtureOffset=0n;\n    let reservation;")
    source = replace_once(source,
      "async verifyConsole(evidence,bound){await graphicalReady; return graphical.verifyConsole(evidence,bound);},",
      """async verifyConsole(evidence,bound){
            await graphicalReady;
            const result=await graphical.verifyConsole(evidence,bound);
            if(mode==='late')fixtureOffset=60_001_000_000n;
            return result;
        },""")
    source = replace_once(source,"const expected=mode==='mutated'?",
                          "const expected=mode==='late'?/CONSOLE_GATE_TIMEOUT/:mode==='mutated'?")
    source = replace_once(source,"['success','expired','drift','rejected','mutated']","['success','late']")
    source = replace_once(source,"peer.child.stdin.end();await peer.exited;",
                          "peer.child.stdio[4]?.destroy();peer.child.stdin.end();await peer.exited;")
    source = replace_once(source,"return {child,exited,read,send};",
                          "return {child,exited,read,send,readError:()=>Buffer.concat(stderr).toString()};")
    source = replace_once(source,"    }finally{\n        for(const peer",
                          "    }catch(error){\n        const detail=parent?.readError();\n        if(detail)console.error(detail);\n        throw error;\n    }finally{\n        for(const peer")
    return source.encode()


def stage(root):
    need(digest(SOURCE.read_bytes())==SOURCE_SHA and digest(CANDIDATE.read_bytes())==CANDIDATE_SHA,
         "F06_GUI_ARCHIVE_PIN")
    with ZipFile(SOURCE) as old,ZipFile(CANDIDATE) as new:
        need(len(old.namelist())==len(set(old.namelist())) and len(new.namelist())==len(set(new.namelist())),
             "F06_GUI_DUPLICATE_MEMBER")
        subject=new.read("review-subject.json")
        need(digest(subject)==SUBJECT_SHA,"F06_GUI_SUBJECT")
        modules=json.loads(subject)["launcherMembersSha256"]
        need(len(modules)==24,"F06_GUI_MODULES")
        for name,value in modules.items():
            raw=new.read("launcher/"+name)
            need(Path(name).name==name and digest(raw)==value,"F06_GUI_MODULE_PIN")
            (root/name).write_bytes(raw)
        fixture=root/"collaudo-gui"
        fixture.mkdir()
        sources = {}
        for file in old.namelist():
            if not file.startswith("collaudo-gui/") or file.count("/")!=1 or file.endswith("/"):
                continue
            name=file.split("/")[-1]
            need(name==Path(name).name,"F06_GUI_LEAF")
            raw=old.read(file)
            if name in modules:
                raw=new.read("launcher/"+name)
            if name=="collauda.cjs":
                raw=harness(raw)
            if name=="r4-fixture.py":
                text=raw.decode("utf-8").replace("\r\n","\n")
                text=replace_once(text,'"rejected-","mutated-"','"rejected-","mutated-","late-"')
                text=replace_once(text,LEGACY_OPERATION,OPERATION)
                text=replace_once(text,"state=state))","state=state, scanner=lambda: []))")
                raw=text.encode()
            if name in ("testimone.py","parent-testimone.py"):
                raw=raw.replace(LEGACY_OPERATION.encode(),OPERATION.encode())
            if name=="testimone.py":
                text=raw.decode("utf-8").replace("\r\n","\n")
                for script in ("window.ps1","read-console.ps1"):
                    old_pin=digest(old.read("collaudo-gui/"+script))
                    text=replace_once(text,old_pin,modules[script])
                raw=text.encode()
            (fixture/name).write_bytes(raw)
            sources[name]=digest(raw)
        need(len(sources)==21,"F06_GUI_FIXTURE_MEMBERS")
    return fixture,sources


def canonical():
    active=(R4/"active.json").read_bytes()
    reservation=json.loads(active)["reservation"]
    names=("active.json",f"{reservation}-acquired.json",f"{reservation}-original.json")
    return reservation,{name:digest((R4/name).read_bytes()) for name in names},(R4/f"{reservation}-released.json").exists()


def main():
    node,target=map(Path,sys.argv[1:])
    observed=canonical()
    with tempfile.TemporaryDirectory(prefix="f06-qt-corrected-",dir="O:/") as work:
        root=Path(work)
        staged,sources=stage(root)
        result=staged/"evidence"
        run=subprocess.run([node,staged/"collauda.cjs",sys.executable,result],capture_output=True,timeout=140)
        if run.returncode!=0:
            raise ValueError(run.stderr.decode(errors="replace")[-3500:])
        evidence=json.loads((result/"riscontro.json").read_bytes())
        need(evidence["admissionRequested"] is False and evidence["pixInsightStarted"] is False,"F06_GUI_SCOPE")
        accepted,late=evidence["cases"]
        need(accepted["mode"]=="success" and accepted["issuedActions"]==accepted["releaseCalls"]==1
             and accepted["witnessedExit"] and not accepted["retained"],"F06_GUI_NORMAL_RESULT")
        need(late["mode"]=="late" and late["issuedActions"]==late["releaseCalls"]==0 and late["retained"]
             and late["liveBeforeCleanup"] and not late["witnessedExit"],"F06_GUI_LATE_RESULT")
        need(canonical()==observed,"F06_CANONICAL_R4_CHANGED")
        archive=target.with_suffix(".zip")
        with ZipFile(archive,"x",compression=ZIP_DEFLATED) as out:
            for file in sorted(result.rglob("*")):
                if file.is_file():
                    out.writestr(ZipInfo(file.relative_to(result).as_posix(),(2026,12,4,0,0,0)),
                                 file.read_bytes(),compress_type=ZIP_DEFLATED)
        with ZipFile(archive) as check:
            need(all(check.read(name)==(result/name).read_bytes() for name in check.namelist()),"F06_GUI_ARCHIVE_REREAD")
        report=dict(schema="BKL051_F06_CONSOLE_DEADLINE_QT_V1",candidateSha256=CANDIDATE_SHA,
                    subjectSha256=SUBJECT_SHA,fixtureSourceSha256=SOURCE_SHA,fixtureMembers=sources,
                    archiveSha256=digest(archive.read_bytes()),canonicalRecordsByteIdentical=True,
                    actualQt=True,virtualMonotonicOffsetUsed=True,canonicalAdmission=False,nativeExecutions=0,
                    cases=[{key:row[key] for key in ("mode","session","dimensions","issuedActions","witnessedExit",
                           "releaseCalls","retained","liveBeforeCleanup","commands")} for row in (accepted,late)])
    with target.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")
    print(json.dumps(report["cases"]))


if __name__=="__main__":
    main()