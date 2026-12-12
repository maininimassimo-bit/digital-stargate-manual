"""Exercise the pinned Windows combine watcher in temporary project replicas."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

PIN = "ef0e3e1f3126506120d98fc869617990060294f58346c4b9677cf0d20f0e0fab"
HERE = Path(__file__).parent
PY_STUB = """
import hashlib, json, sys
from pathlib import Path
a = sys.argv[1:]
here = Path(__file__).parent
name = Path(__file__).name
with (here/'calls.txt').open('a') as f:
    f.write(name+'\\n')
if name == 'lega-tabelle-combinazione.py':
    assert a[3::4] == ['--pose']*4
    assert a[4::4] == ['1','2','3','4']
    for i, (src, dst) in enumerate(zip(a[5::4], a[6::4], strict=True),1):
        assert Path(src).name == f'pacchetto-posa-{i:02}' and Path(dst).name == f'risultato-posa{i:02}'
    Path(a[2]).write_text('{}')
elif name == 'prepara-ingressi-combinazione.py':
    dest = Path(a[4])
    dest.mkdir()
    (dest/'consegna-combinazione.json').write_text('{}')
elif name == 'prepara-seed-combinazione.py':
    dest = Path(a[4])
    dest.mkdir()
    (dest/'seed-verificato.json').write_text('{}')
elif name == 'rileggi-combinazioni.py':
    assert Path(a[2]).is_file() and a[5] == hashlib.sha256(Path(a[4]).read_bytes()).hexdigest()
    dest = Path(a[7])
    dest.mkdir()
    (dest/'verifica-combinazioni.json').write_text('{}')
elif name == 'attribuisci-contrasto-posa.py':
    exact = hashlib.sha256((Path(a[2])/'verifica-combinazioni.json').read_bytes()).hexdigest()
    assert a[3] == exact
    Path(a[4]).write_text(json.dumps({'archiveReceiptSha256':exact}))
"""
PS_STUB = """
param($Package,$Binding,$Seed,$Work,[switch]$Launch)
if(!$Launch){throw 'Il ramo di avvio non e stato eseguito'}
Add-Content -LiteralPath (Join-Path (Split-Path -Parent $Package) 'calls.txt') -Value 'avvia-combinazioni.ps1'
$null=New-Item -ItemType Directory -Path $Work
[IO.File]::WriteAllText((Join-Path $Work 'serial.log'),'SIMULATED')
"""
EXPECTED_ORDER = ["lega-tabelle-combinazione.py", "prepara-ingressi-combinazione.py",
                  "prepara-seed-combinazione.py", "avvia-combinazioni.ps1",
                  "rileggi-combinazioni.py", "attribuisci-contrasto-posa.py"]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, data):
    path.write_text(json.dumps(data), encoding="utf-8")


def scenario(template, root, name):
    combine = root/"BKL046-30Dor-A826-finestra-combinazione-20261205"
    post = root/"BKL046-30Dor-A826-scipost-ingressi-20261205"
    ref = root/"BKL046-30Dor-A826-scipost-confronto-posa01-20261205"
    local = root/"local"
    for folder in (combine/"griglia-eso-verificata", post, ref, local):
        folder.mkdir(parents=True)
    for leaf in [*EXPECTED_ORDER, "ricevuta-griglia.json", "pycdlib-1.14.0-py2.py3-none-any.whl"]:
        if leaf.endswith(".whl"):
            path, anchor = local/leaf, r"\$wheel"
        elif leaf.endswith(".json"):
            path, anchor = combine/"griglia-eso-verificata"/leaf, r'"\$grid\\'+re.escape(leaf)+'"'
        else:
            path, anchor = combine/leaf, r'"\$combined\\'+re.escape(leaf)+'"'
        stub = PY_STUB if leaf.endswith(".py") else PS_STUB if leaf.endswith(".ps1") else "{}"
        path.write_text(stub, encoding="utf-8")
        template, count = re.subn("("+anchor+r"=')[A-F0-9]{64}(')",
                                  lambda m:m[1]+digest(path)+m[2], template)
        if count != 1:
            raise ValueError(f"Pin placeholder differs: {leaf}")
    template = template.replace("[datetime]::UtcNow.AddMinutes($WaitMinutes)", "[datetime]::UtcNow.AddSeconds(1)")
    template = template.replace("Start-Sleep -Seconds 15", "Start-Sleep -Milliseconds 100")
    for n in range(1,5):
        tag = f"{n:02}"
        folder = post/f"risultato-posa{tag}"
        folder.mkdir()
        seal = folder/"riscontro-scipost.json"
        write(seal, {"stage":f"pose{tag}_pst","archiveContentVerified":True,"verifiedInputIfus":24,
                     "counterDelta":{"oom_kill":int(name == "oom" and n == 3)}})
        comparison = ref/f"riscontro-posa{tag}-ridotta.json"
        if name != "missingComparison" or n != 4:
            write(comparison, {"archiveReceiptSha256":digest(seal),"raw":f"pose{tag}"})
        if name == "partialComparison" and n == 4:
            comparison.write_text('{"archiveReceiptSha256":')
        if name == "changedReceipt" and n == 4:
            seal.write_bytes(seal.read_bytes()+b" ")
    script = root/"replica.ps1"
    script.write_text(template,encoding="utf-8")
    run = subprocess.run(["pwsh","-NoProfile","-File",str(script),"-Project",str(root),
                          "-Python",sys.executable,"-Runtime",str(local),"-Local",str(local)],
                         capture_output=True,text=True,encoding="utf-8",timeout=30)
    calls = combine/"calls.txt"
    invoked = calls.exists()
    if name == "success":
        assert run.returncode == 0 and invoked and calls.read_text().splitlines() == EXPECTED_ORDER, (name,run)
        assert "COMBINAZIONI_A826_LETTE_E_CONFRONTATE" in run.stdout
    elif name in ("oom", "changedReceipt"):
        assert run.returncode != 0 and not invoked, (name,run)
        assert ("Ricevuta scipost non valida" if name == "oom" else "Impronta inattesa") in run.stderr, (name,run)
    else:
        assert run.returncode == 0 and not invoked and "WAITING_FOR_FOUR_SCIPOST_RECEIPTS" in run.stdout, (name,run)
    return dict(scenario=name, downstreamInvoked=invoked)


def main():
    monitor = HERE/"passa-da-quattro-pose-a-combinazione.ps1"
    if digest(monitor) != PIN:
        raise ValueError("Monitor bytes changed")
    with tempfile.TemporaryDirectory(prefix="DSG-combine-harness-") as temp:
        cases = [scenario(monitor.read_text(encoding="utf-8"),Path(temp)/name,name)
                 for name in ("success","changedReceipt","oom","partialComparison","missingComparison")]
    report = dict(schema="BKL046_A826_COMBINE_HANDOFF_ORCHESTRATION_FIXTURE_V1",
                  monitorSha256=PIN, scenarios=cases, nativeQemuLaunched=False,
                  realReceiptsModified=False, fixtureOnly=True,
                  substituted=["downstream pins and executables","waiting clock"])
    with Path(sys.argv[1]).open("x", encoding="utf-8", newline="\n") as f:
        json.dump(report,f,indent=2,sort_keys=True)
        f.write("\n")


if __name__ == "__main__":
    main()
