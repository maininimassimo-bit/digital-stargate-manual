"""Compose and test the F06 admission guard in an isolated copy of the proposed R18."""
import ast
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import sys


PINS={
    "installed":"d09aab4e9e1d20841503dbd6f4a520b7a2d4b738eeb06adecd339f7cf59b2335",
    "f06":"a746099b8ffcf45398ce1722772c51c2aff179d832f3fa2ed0af2b9a2206470c",
    "r18":"5929dd69f160edbf16f9b233c98c9cd353bb8870c117343ccd4cd7c322bec1eb",
}


def require(ok, label):
    if not ok:
        raise ValueError(label)


def digest(source):
    return sha256(source).hexdigest()


def read(path,kind):
    data=path.read_bytes()
    require(digest(data)==PINS[kind],f"Source pin drift: {kind}")
    return data.decode().replace("\r\n","\n")


def load(source):
    names={"__name__":"dsg_isolated_coordinator_test","__file__":"dsg_isolated_coordinator_test.py"}
    exec(compile(source,names["__file__"],"exec"),names)
    return names


def check_case(namespace,state,milestone,operation,expected,fail_parent=False):
    scanner_calls=[]
    def scanner():
        scanner_calls.append(True)
        return ()
    require(not state.exists(),"Fixture state unexpectedly exists")
    lease=namespace["Lease"](milestone,operation,state=state,scanner=scanner)
    try:
        try:
            lease.acquire()
        except RuntimeError as err:
            require(str(err)==expected and not state.exists() and not scanner_calls,
                    ("unexpected refusal",str(err),expected))
            return dict(outcome="DENIED_BEFORE_STATE_AND_SCAN")
        require(expected is None and (state/"active.json").is_file() and len(scanner_calls)==1,
                "Unexpected lease for the fixture")
        retained=False
        if fail_parent:
            try:
                lease.release_after_exit(7)
            except RuntimeError as err:
                require(str(err)=="PARENT_FAILED_RESERVATION_RETAINED","Unexpected release error")
                retained=(state/"active.json").is_file()
            require(retained,"Failed fixture parent should retain")
        else:
            lease.release_after_exit(0)
            require(not (state/"active.json").exists(), "Positive control not released")
        return dict(outcome="FIXTURE_ACQUIRED_AND_RETAINED" if retained else "FIXTURE_ACQUIRED_AND_RELEASED")
    finally:
        lease.close_handle()


def main(installed,f06,r18,output):
    canonical=installed.parent
    files=(installed,canonical/"CURRENT.json",canonical/"MANIFEST-R4.json")
    before={p.name:digest(p.read_bytes()) for p in files}
    newer=read(r18,"r18")
    reviewed=read(f06,"f06")
    exact=ast.parse(reviewed)
    statement=next(e for e in exact.body if isinstance(e,ast.Assign)
                   and isinstance(e.targets[0],ast.Name) and e.targets[0].id=="F06_OPERATION")
    guard=next(e for e in exact.body if isinstance(e,ast.FunctionDef) and e.name=="guarded_release_required")
    lease=next(e for e in exact.body if isinstance(e,ast.ClassDef) and e.name=="Lease")
    acquire=next(e for e in lease.body if isinstance(e,ast.FunctionDef) and e.name=="acquire")
    assignment=ast.get_source_segment(reviewed,statement)
    condition=ast.get_source_segment(reviewed,guard)
    guard_call=ast.get_source_segment(reviewed,acquire.body[0])
    require("F06_GUARDED_RELEASE_REQUIRED" in guard_call,"Reviewed guard changed")
    r18_tree=ast.parse(newer)
    classes=[e for e in r18_tree.body if isinstance(e,ast.ClassDef) and e.name=="Lease"]
    require(len(classes)==1,"Integration class changed")
    target=classes[0]
    methods=[e for e in target.body if isinstance(e,ast.FunctionDef) and e.name=="acquire"]
    require(len(methods)==1,"Integration method changed")
    lines=newer.splitlines(keepends=True)
    lines.insert(methods[0].body[0].lineno-1,"        "+guard_call+"\n")
    lines.insert(target.lineno-1,assignment+"\n\n\n"+condition+"\n\n\n")
    composition="".join(lines)
    combined=load(composition)
    expected="F06_GUARDED_RELEASE_REQUIRED"
    operation=ast.literal_eval(statement.value)
    require(f06.parent!=canonical and r18.parent!=canonical,"Stage overlaps canonical root")
    require(output.resolve()!=canonical.resolve() and canonical.resolve() not in output.resolve().parents,
            "Output must remain outside canonical root")
    probes=[
        ("installed-ordinary-f06",load(read(installed,"installed")),"BKL-051",operation,None,True),
        ("f06-reviewed-ordinary",load(reviewed),"BKL-051",operation,expected,False),
        ("r18-base-ordinary-f06",load(newer),"BKL-051",operation,None,True),
        ("integrated-ordinary-f06",combined,"BKL-051",operation,expected,False),
        ("integrated-normalized-f06",combined,"BKL-051"," "+operation.upper()+" ",expected,False),
        ("integrated-bkl046-control",combined,"BKL-046","DSG_BKL046_ISOLATED_CONTROL",None,False),
        ("integrated-bkl049-control",combined,"BKL-049","DSG_BKL049_ISOLATED_CONTROL",None,False),
        ("integrated-bkl051-non-f06-control",combined,"BKL-051","DSG_BKL051_ISOLATED_CONTROL",None,False),
        ("integrated-non-f06-failure",combined,"BKL-051","DSG_BKL051_FAILED_CONTROL",None,True),
    ]
    outputs={}
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        for i,(name,namespace,milestone,op,want,fail) in enumerate(probes):
            outputs[name]=check_case(namespace,Path(temp)/f"state-{i}",milestone,op,want,fail)
    after={p.name:digest(p.read_bytes()) for p in files}
    require(before==after,"Canonical source changed during offline diagnosis")
    result=dict(schema="DSG_R4_COMBINED_F06_PRESTATE_GUARD_FIXTURE_V1",pins=PINS,
                composedSha256=digest(composition.encode()),testedCases=outputs,canonicalSourceSha256=after,
                candidateFullyQualified=False,productionAuthorization=False,canonicalStateAccessed=False,
                admissionRequested=False,pixInsightStarted=False)
    (output/"coordinator.proposto.py").write_bytes(composition.encode())
    (output/"riscontro.json").write_bytes((json.dumps(result,ensure_ascii=False,indent=2,sort_keys=True)+"\n").encode())


if __name__=="__main__":
    main(*(Path(v) for v in sys.argv[1:]))

