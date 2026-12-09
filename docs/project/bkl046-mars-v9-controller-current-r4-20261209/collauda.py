"""Exercise the exact candidate controller entry without starting its native side."""
import ast
import json
import os
from pathlib import Path
import runpy
import sys
import tempfile


root=Path(__file__).parent.resolve()
fixture=root/"fixture"
reference=Path(sys.argv[1])
ops=runpy.run_path(str(root/"r4_binding.py"))
proof=json.loads((root/"riscontro-composizione.json").read_bytes())["marsProposal"]
proposal=(fixture/"proposal.json").read_bytes()
proposal_pin=proof["reviewProposalSha256"]
runtime=proof["runtime"]["path"]
assert ops["pin"](proposal)==proposal_pin
original=ast.parse(reference.read_bytes())
candidate=ast.parse((root/"controlla_sonda.py").read_bytes())


def nodes(tree):
    return {f.name:f for f in tree.body if isinstance(f,ast.FunctionDef)}


base, revised = nodes(original), nodes(candidate)
for name in base.keys() - {"installation","run_orientation"}:
    assert ast.dump(base[name]) == ast.dump(revised[name])
calls=[]


def witness(**kwargs):
    calls.append(kwargs)
    return "CONTROLLER_WITNESS"


scope=dict(os=os, R4=fixture, require=ops["require"], verified_command=ops["verified_command"],_run=witness)
exec(compile(ast.Module(body=[revised["installation"],revised["run_orientation"]],
                       type_ignores=[]),str(root/"controlla_sonda.py"),"exec"),scope)
arguments=dict(python=runtime,r4_proposal=proposal,r4_proposal_sha256=proposal_pin,parent_argv=["fixture"],
               work_base=root,controller_claim=object(),dispatch=object(),preflight=object(),seconds=10)
assert scope["run_orientation"](**arguments) == "CONTROLLER_WITNESS"
assert len(calls)==1 and calls[0]["state"]==fixture/"state" and calls[0]["require_permit"] is True
argv=calls[0]["guardian_argv"]
assert ops["pin"](ops["canonical"](argv))==proof["argvSha256"]
assert argv[-2:]==["--registry-current-sha256",proof["currentSha256"]]
assert argv[5:9]==["--milestone","BKL-046","--operation",proof["operation"]]
assert not any("custody" in part for part in argv)


def reject(overrides,reason):
    previous_count=len(calls)
    try:
        scope["run_orientation"](**dict(arguments,**overrides))
    except ValueError as exc:
        assert str(exc)=="MARS_CONTROLLER_R4_"+reason,str(exc)
    else:
        raise AssertionError(reason)
    assert len(calls)==previous_count


reject({"r4_proposal_sha256":"0"*64},"PROPOSAL_PIN")
reject({"python":sys.executable},"RUNTIME_SCOPE")
scope["R4"]=ops["CANONICAL"]
reject({},"CURRENT_PIN")
with tempfile.TemporaryDirectory(prefix="mars-controller-binding-",dir=root) as work:
    alternate=Path(work)
    scope["R4"]=alternate
    members=("CURRENT.json","MANIFEST-R4.json","coordinator.py","original-parent-adapter.cjs")
    for name in members:
        (alternate/name).write_bytes((fixture/name).read_bytes())
    for name,reason in (("CURRENT.json","CURRENT_PIN"),("MANIFEST-R4.json","MANIFEST_PIN"),
                        ("coordinator.py","INSTALLED_MEMBER"),("original-parent-adapter.cjs","INSTALLED_MEMBER")):
        path=alternate/name
        raw=path.read_bytes()
        path.write_bytes(raw+b" ")
        reject({},reason)
        path.write_bytes(raw)

print(json.dumps(dict(preflightCases=8,controllerCommandMatched=True,controllerPermitPreserved=True,
                      invalidCasesReachedWitness=False,
                      unchangedGuardianLoopComparedByAst=True,canonicalStateAccessed=False,
                      processStarted=False,pixInsightStarted=False,admissionRequested=False),sort_keys=True))

