"""Author-only fixture entry. It refuses the canonical state and substitutes a GUI witness."""
import base64
from hashlib import sha256
import ctypes as ct
import json
import msvcrt
import os
from pathlib import Path
import sys

root,node,trust,coord,helpers,lease_file,state=map(Path,sys.argv[1:8])
node_pin,helper_pin,trust_pin=sys.argv[8:]
sys.path.insert(0,str(Path(__file__).resolve().parent))
from native_parent import NativeParent
from owned_window import OriginalChild,WindowCallback,bind,creation,get_current_process,ui,wt
from win32_command_primitives import style
from parent_channel import action_reader,serve
from collaudo import load,COORD_SHA,COLLECT_SHA,BINDING_SHA
assert state.name=="state-replica" and root.parent==state.parent
here=Path(__file__).resolve().parent
coord_mod=load(coord,"r4_fixture",COORD_SHA)
load(helpers/"guardian_binding.py","guardian_binding",BINDING_SHA)
collector=load(helpers/"collect_guardian_binding.py","collector",COLLECT_SHA)
witness=load(lease_file,"lease_witness","72a3b3f075e11005506d0ed8e7b0f40b61925fc391f73acffaad794995e0be6b")
TITLE="BKL046 IGAPS parent channel fixture"
PS=Path(r"C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe")

def picked(window):
    enum=bind(ui,"EnumChildWindows",[wt.HWND,WindowCallback,wt.LPARAM],wt.BOOL)
    classname=bind(ui,"GetClassNameW",[wt.HWND,wt.LPWSTR,ct.c_int],ct.c_int)
    control_id=bind(ui,"GetDlgCtrlID",[wt.HWND],ct.c_int)
    seen=[]
    @WindowCallback
    def inspect(hwnd,_):
        text=ct.create_unicode_buffer(256)
        if classname(hwnd,text,len(text)) and text.value.startswith("WindowsForms10.EDIT.") and not style(hwnd,-16)&0x0800:
            seen.append(dict(hwnd=str(hwnd),className=text.value,controlId=control_id(hwnd)))
        return True
    enum(int(window["hwnd"]),inspect,0)
    assert len(seen)==1
    return seen[0]


def make(run,binding,read_lease,authorize):
    marker="DSG_BKL046_IGAPS_TERMINAL_V1 "+" ".join(binding[k] for k in
        ("requestId","reservation","subjectSha256","admissionBindingSha256","inventorySha256"))
    def spawn():
        script=(here/"testimone.ps1").read_text()
        code="& {\n"+script+"\n} -Title '"+TITLE+"' -Journal '"+str(run/"witness.txt")+"' -Marker '"+marker+"'"
        packet=base64.b64encode(code.encode("utf-16-le")).decode("ascii")
        instance=OriginalChild()
        instance.launch(PS,sha256(PS.read_bytes()).hexdigest(),
                       ["-NoProfile","-NonInteractive","-EncodedCommand",packet],no_console=True)
        return instance
    class FixtureParent(NativeParent):
        def select(self,title):
            options=super().select(title)
            return dict(original=options,selector=picked(self.window()))
    return FixtureParent(run,binding,read_lease,authorize,spawn)

birth=creation(get_current_process())
msvcrt.setmode(3,os.O_BINARY)
with os.fdopen(3,"wb",buffering=0) as fd:
    fd.write(f"{os.getpid()} {birth}\n".encode("ascii"))

def session(binding):
    expected=dict(binding,pid=binding["originalParent"]["pid"],
                  creationFiletime=binding["originalParent"]["creationFiletime"])
    return witness.LeaseWitness(state,expected,collector,collector.ProcessObservers(coord_mod.toolhelp))

serve(sys.stdin.buffer.readline,lambda value:print(json.dumps(value,separators=(",",":")),flush=True),
      action_reader(node,here/"verify_parent_action.cjs",node_pin,helper_pin,trust,trust_pin),session,make,root)
