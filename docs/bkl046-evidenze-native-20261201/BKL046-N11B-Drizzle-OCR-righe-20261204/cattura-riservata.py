"""Run a held-out receipt-vector batch through the exact archived capture harness."""
from hashlib import sha256
from pathlib import Path
import sys

HERE=Path(__file__).parent
PREVIOUS=HERE.parent/"BKL046-N11B-Drizzle-OCR-testimone-WinForms-20261204"/"collauda.py"
PIN="c602171ddd23a47b53ce50c026fefa8b3456d7dee9c1c9533c7a4e71a2b7cb7f"
BATCHES={"a":("c470f963-767d-4c55-b576-a02cdd6f522c","456"),
         "b":("286cf89b-af2a-4504-9ed1-5b7496a53f05","789")}

def main():
    scratch,batch=Path(sys.argv[1]),sys.argv[2]
    reservation,keys=BATCHES[batch]
    raw=PREVIOUS.read_bytes()
    if sha256(raw).hexdigest()!=PIN:
        raise ValueError("Pinned capture harness changed")
    source=raw.decode("utf-8-sig")
    literals=("c8715644-b8ae-4d18-823d-317e01801971",'for x in "123"')
    if not all(source.count(literal)==1 for literal in literals):
        raise ValueError("Expected fixture substitutions changed")
    source=source.replace(literals[0],reservation).replace(literals[1],f'for x in "{keys}"')
    sys.argv=[str(PREVIOUS),str(scratch)]
    exec(compile(source,str(PREVIOUS),"exec"),{"__name__":"__main__","__file__":str(PREVIOUS)})

if __name__=="__main__":
    main()
