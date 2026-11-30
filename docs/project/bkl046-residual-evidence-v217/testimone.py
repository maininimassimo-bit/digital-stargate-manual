import json
from pathlib import Path
from types import SimpleNamespace
import sys

root=Path(__file__).resolve().parent
sys.path[:0]=[str(root),"O:/BKL046-Drizzle-layout-finestra-v1","O:/BKL046-Drizzle-R4-FD3-v1"]
import native_identity
import parent_barrier
import parent_host

folder,scenario=Path(sys.argv[1]),sys.argv[2]

def fixture(directory,frame,*args,**kwargs):
    if scenario=="parent-failed":
        raise SystemExit(37)
    outcome=dict(schema="BKL046_LAYOUT_ORIGINAL_NORMAL_EXIT_V1",reservation=frame["reservation"],childExitCode=0)
    if scenario!="missing-exit-evidence":
        (directory/"normal-exit.json").write_text(json.dumps(outcome),encoding="utf-8")
    return outcome

modules=dict(native_identity=native_identity,parent_barrier=parent_barrier,
             parent=SimpleNamespace(run_original_parent=fixture),
             collector=SimpleNamespace(read_stable=lambda file,limit:(file.read_bytes(),None)))
try:
    parent_host.run(folder,{"subjectSha256":"a"*64,"descriptorSha256":"b"*64},
                    modules=modules,node=None,verifier=None,observe_console=None)
except (ValueError,FileNotFoundError) as error:
    print(str(error),file=sys.stderr)
    raise SystemExit(3)
