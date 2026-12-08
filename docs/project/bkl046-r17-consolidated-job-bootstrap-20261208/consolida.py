from pathlib import Path
import ast, re, sys

root=Path(sys.argv[1])
sources=root/"componenti"
overlay=root/"innesto"
def body(name,start):
    raw=(sources/name).read_text(encoding="utf-8")
    return raw[raw.index(start):].strip()+"\n"
def write(name,text):
    tree=ast.parse(text,filename=name)
    definitions=[node.name for node in tree.body if isinstance(node,(ast.ClassDef,ast.FunctionDef))]
    assert len(definitions)==len(set(definitions)),definitions
    (overlay/name).write_bytes(text.encode())
job=body("job_api.py","import ctypes as c")
event=body("revocation_event.py","create_event=")
legacy=(sources/"launch_custody.py").read_text(encoding="utf-8")
owned=body("probe_job_process.py","def require(")
owned=re.sub(r"\brequire\(","require_job(",owned).replace("job_api.","")
write("launch_custody.py",legacy+"\n\n"+job+"\n"+event+"\n"+owned)
anchor=body("anchor_budget.py","from dataclasses")
plan=body("budget_plan.py","import hashlib")
receiver=body("parent_job_budget.py","_LIMIT =")
header="""\"\"\"Read and validate the reviewed plan and one original guardian job handoff.\"\"\"
import ctypes
from hashlib import sha256
import json
import os

from .launch_custody import (OriginalLaunchCustody, parse_handle, ExtendedLimits,
                             checked, query_job, require_not_revoked)
"""
write("parent_handoff.py",header+"\n"+anchor+"\n"+plan+"\n"+receiver)
changes={
    "probe_parent_factory.py":{
        "from .probe_job_process import OriginalJobProcess":"from .launch_custody import OriginalJobProcess",
        "from .budget_plan import read_reviewed_seconds":"from .parent_handoff import read_reviewed_seconds",
        "from .anchor_budget import attach_to_parent":"from .parent_handoff import attach_to_parent",
    },
    "probe_parent_run.py":{"parent_job_budget,budget_plan":"parent_handoff",
                           "budget_plan.read_reviewed_seconds":"parent_handoff.read_reviewed_seconds",
                           "parent_job_budget.accept_and_confirm":"parent_handoff.accept_and_confirm"},
}
for name in ("probe_original_exit.py","primitive_binding.py","probe_providers.py"):
    changes[name]={"from .probe_job_process import OriginalJobProcess":"from .launch_custody import OriginalJobProcess"}
for name,mapping in changes.items():
    text=(sources/name).read_text(encoding="utf-8")
    for old,new in mapping.items():
        assert text.count(old)==1,old
        text=text.replace(old,new)
    write(name,text)
