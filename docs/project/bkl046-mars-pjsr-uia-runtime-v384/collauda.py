from base64 import b64encode
import os
import runpy
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from uuid import uuid4

api=runpy.run_path(str(Path(__file__).with_name("uia_adapter.py")))
bind_provider,PS=api["bind_provider"],api["PS"]
os.environ["DSG_TEST_INHERITANCE"]="must_not_reach_observer"
assert "DSG_TEST_INHERITANCE" not in api["process_environment"]()
assert set(api["process_environment"]())=={"SystemRoot","WINDIR","PATH","PSModulePath","TEMP","TMP"}

here=Path(__file__).parent
root=here.parent
proof_path=root/"BKL046-MARS-PJSR-fine-script-v365/terminale.py"
raw=proof_path.read_bytes()
assert sha256(raw).hexdigest()=="22741d3e1dc93c42f2be77545d738a0f915cae5d84dfde14867a41be0d010d3d"
terminal={}
exec(compile(raw,str(proof_path),"exec"),terminal)
registry=Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1/state/active.json")
before=registry.read_bytes()

profile={
    "console":{"name":"Console output","className":"TextBox","automationId":"DSGTranscript"},
    "command":{"name":"Console input","className":"TextBox","automationId":"DSGCommand"},
    "emptyWorkspace":{"name":"Empty workspace","className":"TextBox","automationId":"DSGEmptyWorkspace"},
}
scope=dict(operation=terminal["OPERATION"],reservation=str(uuid4()),request=uuid4().hex,nonce=uuid4().hex)
digest="b"*64
marker=terminal["expected_marker"](scope,digest)
probe=bind_provider(profile)

def scenario(mode):
    script=(here/"testimone-ui.ps1").read_text(encoding="utf-8-sig")
    inline="& {\n"+script+"\n} -Mode '"+mode+"' -Transcript '"+marker+"'"
    cmd=[PS,"-NoLogo","-NoProfile","-STA","-NonInteractive","-EncodedCommand",
         b64encode(inline.encode("utf-16le")).decode("ascii")]
    with subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW) as child:
        try:
            line=child.stdout.readline()
            assert line,child.stderr.read().decode(errors="replace")
            window=json.loads(line)
            if mode=="Ready":
                result=terminal["read_terminal"](scope,digest,window,revalidate=lambda:dict(window),observe=probe)
                assert result["imageWindowCount"]==0 and result["marker"]==marker
            else:
                try:
                    terminal["read_terminal"](scope,digest,window,revalidate=lambda:dict(window),observe=probe)
                except ValueError as exc:
                    expected="PJSR_TERMINAL_BUSY_OR_DOCUMENT" if mode=="Busy" else "PJSR_UIA_SELECTOR_NOT_UNIQUE_OR_VISIBLE"
                    assert str(exc)==expected,(mode,exc)
                else:
                    raise AssertionError(mode+" was accepted")
        except Exception:
            if child.poll() is None: child.kill()
            raise
        assert child.wait(timeout=12)==0
    return {"case":mode,"terminalAccepted":mode=="Ready"}

with ThreadPoolExecutor(max_workers=3) as pool:
    rows=list(pool.map(scenario,("Ready","Busy","WorkspaceChanged")))
assert registry.read_bytes()==before
row=dict(schema="BKL046_PJSR_LIVE_UIA_WITNESS_FIXTURE_V1",cases=rows,realWpfAutomationProvider=True,
         precompiledInterop=True,explicitEnvironment=True,actualPixInsightSelectorsQualified=False,canonicalUnchanged=True,pixInsightStarted=False)
raw=(json.dumps(row,sort_keys=True,indent=2)+"\n").encode()
with Path(sys.argv[1]).open("xb") as file:
    file.write(raw)
print(sha256(raw).hexdigest())
