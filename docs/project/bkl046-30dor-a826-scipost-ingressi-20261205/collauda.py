import json
from pathlib import Path
import subprocess
import sys
import tempfile

root, folder, graph = map(Path, sys.argv[1:])
def no_ifu(graph):
    graph["orderedStages"][6]["sof"].pop(0)
def duplicate_ifu(graph):
    graph["orderedStages"][6]["sof"][0]["product"] = "PIXTABLE_OBJECT_0001-02.fits"
def wrong_exposure(graph):
    graph["orderedStages"][6]["sof"][0]["producer"] = graph["orderedStages"][3]["id"]
def wrong_sky(graph):
    graph["orderedStages"][6]["sof"][-1]["product"] = "SKY_LINES.fits"
def wrong_checksum(graph):
    graph["archiveInputs"]["MU_GEXT_140101A_extinct_table.fits"]["sha256"] = "0"*64
results = {}
with tempfile.TemporaryDirectory() as work:
    for mutate in (no_ifu, duplicate_ifu, wrong_exposure, wrong_sky, wrong_checksum):
        data = json.loads(graph.read_bytes())
        mutate(data)
        entry = Path(work) / (mutate.__name__ + ".json")
        entry.write_text(json.dumps(data),encoding="utf-8")
        output = Path(work) / (mutate.__name__ + "-report.json")
        result = subprocess.run([sys.executable,"-I","-S","-B",str(folder/"inventario-scipost.py"),
                                 str(root),str(entry),str(output)], capture_output=True,text=True,timeout=30)
        last = result.stderr.splitlines()[-1]
        if result.returncode != 1 or output.exists() or not last.startswith("ValueError: "):
            raise RuntimeError(f"Unexpected result for {mutate.__name__}: {result}")
        results[mutate.__name__] = last.removeprefix("ValueError: ")
with (folder/"casi-negativi.json").open("x", encoding="utf-8",newline="\n") as out:
    json.dump(results,out,indent=2,sort_keys=True)
    out.write("\n")
print(json.dumps(results))