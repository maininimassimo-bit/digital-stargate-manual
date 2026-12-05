from hashlib import file_digest
import json
from pathlib import Path
import sys

SOURCES=(
    ("stephan","BKL046-WFC3-Stephan-v1","e179020a357d8e6dfc799c9694a83e54ad6fd067fca445517e742abcce15e9f5"),
    ("ammassi","BKL046-WFC3-seconda-acquisizione-v1","c664e4c08282451fe93fdac1fbbc3dbf60b5faa3c9c991bdb8eb341f15254fba")
)

def digest(path):
    with path.open("rb") as f:
        return file_digest(f,"sha256").hexdigest()

def main():
    root=Path(sys.argv[1])
    outcome={}
    for key,name,expected in SOURCES:
        local=Path("O:/")/name/(name+".zip")
        mirror=Path("U:/coordinatore-r4-bkl046")/("DSG-Shared-"+name)/(name+".zip")
        if digest(local)!=expected or digest(mirror)!=expected:
            raise ValueError(f"Acquisition archive differs: {name}")
        outcome[key]=dict(file=local.name,sha256=expected,bytes=local.stat().st_size,verifiedCopies=2)
    with (root/"input-archivi.json").open("x",encoding="utf-8",newline="\n") as f:
        json.dump(outcome,f,indent=2,sort_keys=True)
        f.write("\n")

if __name__=="__main__":
    main()

