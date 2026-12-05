import json
from pathlib import Path
import subprocess
import sys
import tempfile

folder, runtime, table, sha, exposure, alt, pilot, science = sys.argv[1:]
n = Path(folder)
s = Path(science)
scenarios = [
    ("wrongExposure", "pixel table observation differs", ["sample",table,alt,"24",sha]),
    ("wrongIfu", "pixel table IFU differs", ["sample",table,exposure,"23",sha]),
    ("wrongDigest", "pixel table checksum differs", ["sample",table,exposure,"24","0"*64]),
    ("actualNonconvergentPilot", "Sky archive lacks an unambiguous fit over all 24 IFUs",
     ["lot", str(n/"inventario.json"), str(s/"ingressi-statici.json"), str(s/"base-scientifica"),
      "--sky",pilot,"--sky-manifest",str(n/"inventario.json")]),
]
report = {}
with tempfile.TemporaryDirectory() as work:
    for label, expected, args in scenarios:
        dest=Path(work)/(label+".json")
        result=subprocess.run([sys.executable,"-I","-S","-B",str(n/"lega-prodotti.py"),
                               runtime,str(dest),*args],capture_output=True,text=True,timeout=60)
        if result.returncode != 1 or dest.exists() or expected not in result.stderr.splitlines()[-1]:
            raise RuntimeError(f"Unexpected result for {label}: {result}")
        report[label]={"refused":True,"diagnostic":expected}
with (n/"casi-negativi-prodotti.json").open("x",encoding="utf-8",newline="\n") as out:
    json.dump(report,out,sort_keys=True,indent=2)
    out.write("\n")
print(json.dumps(report))