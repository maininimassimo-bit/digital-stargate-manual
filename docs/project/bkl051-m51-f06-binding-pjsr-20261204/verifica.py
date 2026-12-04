from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile

NODE, BASE, OUT = map(Path,sys.argv[1:4])
ARCHIVE_INPUTS=sys.argv[4:]
BASE_PIN="1ecd2290f1b8eda562ea6aff7fd12d5a439f5a7849073318fae7503ad283bc90"
NATIVE_PIN="091512c20e82cac0a59507f8fd685041dddab6d4f32d5623b38e7781d7c6bf14"


def sha(raw):
    return sha256(raw).hexdigest()


def once(source,old,new):
    if source.count(old)!=1:
        raise ValueError("Scoped replacement source differs")
    return source.replace(old,new)


def native_candidate(raw,known):
    if sha(raw)!=NATIVE_PIN:
        raise ValueError("Archived PJSR binding differs")
    source=raw.decode("utf-8")
    scope=("   var m51Leaves="+json.dumps(known["rows"],separators=(",",":"))+";\n"
           "   need(storage!==undefined && operationRef==="+json.dumps(known["operationRef"])+" &&\n"
           "      binding.proposalCanonicalSha256==="+json.dumps(known["proposalSha256"])+" &&\n"
           "      group.groupRef==='CAL-SERIES-04' && group.acquisitionDate==='2026-03-22' &&\n"
           "      group.frameKind==='FLAT' && group.exposureSeconds==='2.0' && group.filter==='L-Pro' &&\n"
           "      group.sources.length===10 && group.sources.every(function(item,index){\n"
           "         return item.inputRef===m51Leaves[index].inputRef && item.sha256===m51Leaves[index].sha256;\n"
           "      }),'M51_REVIEW_SCOPE');\n")
    output=once(source,"   if (storage !== undefined) {",scope+"   if (storage !== undefined) {")
    for old in ("group.sources.length===5","storage.sources.length===5"):
        output=once(output,old,old[:-1]+"10")
    return output.encode("utf-8")


def witness_render(package,files,proposal):
    binding=json.loads(files["calibration-binding.json"])
    config=json.loads(files["runtime-config.json"])
    producer=json.loads(files["producer-plan.json"])
    known=dict(operationRef=proposal["operationRef"],proposalSha256=binding["proposalCanonicalSha256"],
               rows=[{k:row[k] for k in ("inputRef","sha256")} for row in proposal["selectedRows"]])
    original=(package/"native/native_calibration_runtime_binding.jsh").read_bytes()
    candidate=native_candidate(original,known)
    runtime=OUT/"native_calibration_runtime_binding_m51.jsh"
    runtime.write_bytes(candidate)
    # Native paths are temporary and stay in the local fixture only.
    with tempfile.TemporaryDirectory(prefix="M51-js-",dir=OUT) as work:
        root=Path(work)
        old=root/"historical.jsh"
        fixture=root/"rendered-data.json"
        old.write_bytes(original)
        fixture.write_text(json.dumps(dict(binding=binding,plan=producer,config=config),ensure_ascii=True),"ascii")
        result=subprocess.run([str(NODE),str(OUT/"collauda.cjs"),str(old),str(runtime),str(fixture)],
                              capture_output=True,text=True,timeout=30,check=True)
    tested=json.loads(result.stdout)
    if tested["nativeBindingsAccepted"]!=10:
        raise ValueError("Candidate PJSR did not retain all ten bindings")
    return tested


def main():
    raw=BASE.read_bytes()
    if sha(raw)!=BASE_PIN:
        raise ValueError("Prior locked intake study differs")
    original=raw.decode("utf-8")
    seam='            if (len(plan["pairs"])!=5 or config["operationRef"]!=OPERATION or'
    original=once(original,seam,'            js_result=witness_render(package,files,proposal)\n'+seam)
    original=once(original,'                        nativeExecutions=0,admissionRequested=False,scientificClosures=0)',
                  '                        pjsr=js_result,nativeExecutions=0,admissionRequested=False,scientificClosures=0)')
    scope={"__name__":"m51_pjsr_linked_locked_fixture","witness_render":witness_render}
    backup=sys.argv
    try:
        sys.argv=[backup[0],*ARCHIVE_INPUTS]
        exec(compile(original,"pinned-locked-intake-fixture","exec"),scope)
        report=scope["main"]()
    finally:
        sys.argv=backup
    report["schema"]="BKL051_M51_F06_PJSR_BINDING_FIXTURE_V1"
    report["sourceLockedIntakeSha256"]=BASE_PIN
    report["archivedPjsrSha256"]=NATIVE_PIN
    report["candidatePjsrSha256"]=sha((OUT/"native_calibration_runtime_binding_m51.jsh").read_bytes())
    print(json.dumps(report,indent=2,sort_keys=True,allow_nan=False))


if __name__=="__main__":
    main()