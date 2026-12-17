"""Exercise the pinned sequential scipost continuation using temporary fixtures."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

PIN = "3b69fb697ce25ee81e2d05bffbc9305ed03336e1b719a4cf86ee218dad160526"
HERE = Path(__file__).parent
PY_STUB = """
import hashlib, json, os, sys
from pathlib import Path
name = Path(__file__).name
a = sys.argv[1:]
def write(path, data):
    path.write_text(json.dumps(data))
def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
post = Path(os.environ["DSG_TEST_POST"])
with (post/"calls.txt").open("a") as out:
    out.write(name+"\\n")
if name == "lega-prodotti.py":
    write(Path(a[1]), {"pose":int(a[7])})
elif name == "prepara-trasferimento.py":
    dest = Path(a[6])
    dest.mkdir()
    assert json.loads(Path(a[2]).read_text())["pose"] == int(a[5])
    write(dest/"consegna.json", {"pose":int(a[5])})
elif name == "prepara-seed-scipost.py":
    write(Path(a[0])/"seed-verificato.json",{})
elif name == "rileggi-risultato-scipost.py":
    work = Path(a[0])
    assert work.read_text() == "SIMULATED"
    pose = json.loads(Path(a[2]).read_text())["pose"]
    dest = Path(a[5])
    dest.mkdir()
    (dest/"DATACUBE_FINAL.fits").write_text(f"cube{pose}")
    write(dest/"riscontro-scipost.json",
          {"stage":f"pose{pose:02}_pst","archiveContentVerified":True,"verifiedInputIfus":24,
           "counterDelta":{"oom_kill":int(os.environ["DSG_TEST_CASE"]=="oomSecondPose" and pose==2)}})
elif name == "confronta-posa01.py":
    pose = int(a[4])
    dest = Path(a[6])
    write(Path(a[2]), {"raw":f"pose{pose:02}", "archiveReceiptSha256":digest(dest/"riscontro-scipost.json"),
                       "candidateSha256":digest(dest/"DATACUBE_FINAL.fits")})
"""
PS_STUB = """
param($Package,$Binding,$Work,[switch]$Launch)
if(!$Launch){throw 'Il ramo di avvio non e stato eseguito'}
Add-Content -LiteralPath (Join-Path $env:DSG_TEST_POST 'calls.txt') -Value 'avvia-scipost.ps1'
$null=New-Item -ItemType Directory -Path $Work
[IO.File]::WriteAllText((Join-Path $Work 'serial.log'),'SIMULATED')
"""
ORDER = ["lega-prodotti.py", "prepara-trasferimento.py", "prepara-seed-scipost.py",
         "avvia-scipost.ps1", "rileggi-risultato-scipost.py", "confronta-posa01.py"]
DIRS = {
    "sky":"BKL046-30Dor-A826-sof-cielo-20261205",
    "post":"BKL046-30Dor-A826-scipost-ingressi-20261205",
    "science":"BKL046-30Dor-A826-scibasic-quattro-pose-20261205",
    "ref":"BKL046-30Dor-A826-scipost-confronto-posa01-20261205",
}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, data):
    path.write_text(json.dumps(data),encoding="utf-8")


def scenario(template, root, name):
    local = root/"local"
    folders = {k:root/v for k,v in DIRS.items()}
    for directory in (local,*folders.values()):
        directory.mkdir(parents=True)
    post, ref, sky = (folders[k] for k in ("post","ref","sky"))
    rules = [
        ("sky","completo.json"),("science","ingressi-statici.json"),("post","inventario.json"),
        *((("ref" if leaf=="confronta-posa01.py" else "post"),leaf) for leaf in ORDER),
        ("local","pycdlib-1.14.0-py2.py3-none-any.whl"),
    ]
    for key, leaf in rules:
        path = (local if key=="local" else folders[key])/leaf
        path.write_text(PY_STUB if leaf.endswith(".py") else PS_STUB if leaf.endswith(".ps1") else "{}",
                        encoding="utf-8")
        anchor = r"\$wheel" if key=="local" else r'"\$'+key+r'\\'+re.escape(leaf)+'"'
        template, count = re.subn("("+anchor+r"=')[A-F0-9]{64}(')",lambda m:m[1]+digest(path)+m[2],template)
        assert count == 1, leaf
    for n in (2,3,4):
        path = post/f"riscontro-pose-selezione-reale-{n:02}.json"
        write(path,{"pose":n})
        anchor = f"number={n};prior="
        template, count = re.subn("("+anchor+r"')[a-f0-9]{64}(')",lambda m:m[1]+digest(path)+m[2],template)
        assert count == 1
    original = "if($mem.AvailableBytes -ge 6GB -and $freeCommit -ge (5120MB+1536MB) -and"
    assert original in template
    template = template.replace(original,"if($true -or ")
    template = template.replace("[datetime]::UtcNow.AddMinutes($WaitMinutes)","[datetime]::UtcNow.AddSeconds(1)")
    template = template.replace("Start-Sleep -Seconds 15","Start-Sleep -Milliseconds 100")
    result = post/"risultato-posa01"
    result.mkdir()
    first = result/"riscontro-scipost.json"
    cube = result/"DATACUBE_FINAL.fits"
    cube.write_text("cube1")
    write(first,{"stage":"pose01_pst","archiveContentVerified":True,"verifiedInputIfus":24,
                 "counterDelta":{"oom_kill":0}})
    comparison = ref/"riscontro-posa01-ridotta.json"
    if name != "missingFirst":
        write(comparison,{"raw":"pose01","archiveReceiptSha256":digest(first),
                          "candidateSha256":digest(cube)})
    if name=="alteredFirst":
        first.write_bytes(first.read_bytes()+b" ")
    ev = sky/"risultato-completo"
    ev.mkdir()
    selected_fit = "FIT_INCOMPLETE" if name=="nonConvergedSky" else "CONVERGED_IN_RECIPE_LOG"
    write(ev/"verifica-cielo.json",{"readyForControlledDownstreamComparison":True,"fitState":selected_fit})
    write(sky/"confronto-log-completo.json",{"execution":{"fitState":selected_fit},"executedIfus":24})
    script = root/"replica.ps1"
    script.write_text(template,encoding="utf-8")
    import os
    env = dict(os.environ,DSG_TEST_CASE=name,DSG_TEST_POST=str(post))
    run = subprocess.run(["pwsh","-NoProfile","-File",str(script),"-Project",str(root),
                          "-Python",sys.executable,"-Runtime",str(local),"-Local",str(local)],
                         capture_output=True,text=True,encoding="utf-8",timeout=30,env=env)
    log = post/"calls.txt"
    calls = log.read_text().splitlines() if log.exists() else []
    if name=="success":
        assert run.returncode == 0 and calls == ORDER*3, (name,run,calls)
        assert "SCIPOST_POSE_02_04_VERIFICATE" in run.stdout
    elif name=="oomSecondPose":
        assert run.returncode != 0 and calls == ORDER and "pressione di memoria" in run.stderr, (name,run,calls)
    elif name=="missingFirst":
        assert run.returncode == 0 and not calls and "WAITING_FOR_FIRST_SCIPOST" in run.stdout, (name,run,calls)
    else:
        expected = "Impronta inattesa" if name=="alteredFirst" else "requisiti per scipost"
        assert run.returncode != 0 and not calls and expected in run.stderr, (name,run,calls)
    return dict(scenario=name, mockedOperations=len(calls), reachedFinalPose=name=="success")


def main():
    monitor = HERE/"passa-da-posa01-a-pose02-04.ps1"
    if digest(monitor) != PIN:
        raise ValueError("Monitor bytes changed")
    with tempfile.TemporaryDirectory(prefix="DSG-scipost-harness-") as temp:
        cases = [scenario(monitor.read_text(encoding="utf-8"),Path(temp)/name,name)
                 for name in ("success","oomSecondPose","nonConvergedSky","alteredFirst","missingFirst")]
    report = dict(schema="BKL046_A826_SCIPOST_HANDOFF_ORCHESTRATION_FIXTURE_V1",
                  monitorSha256=PIN, scenarios=cases, nativeQemuLaunched=False,
                  realReceiptsModified=False, fixtureOnly=True,
                  substituted=["downstream pins and executables","waiting clock","capacity condition"])
    with Path(sys.argv[1]).open("x", encoding="utf-8", newline="\n") as f:
        json.dump(report,f,indent=2,sort_keys=True)
        f.write("\n")


if __name__ == "__main__":
    main()
