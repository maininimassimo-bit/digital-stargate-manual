from hashlib import sha256
import json
from pathlib import Path
import sys


SOURCE=Path("O:/BKL046-MARS-custodia-v12/verifica-staging.py")
PIN="0a71e9ccd475c2bb5506e482f5635a787ffcb51e0661e790fb465eac09628e51"
SELECTOR="e756e96861f6ec7b97bbc09f7758bbf6e660cb00c351ab853e7009ae14b16d05"
ACTIVE="dd924326222921e870ff0d2dfeb41d82f353358127f3f5000ea76c7ed24107a9"


def main():
    directory,report=map(Path,sys.argv[1:])
    directory=directory.resolve(strict=True)
    metadata=json.loads((directory/"staging-riscontro.json").read_bytes())
    raw=SOURCE.read_bytes()
    if sha256(raw).hexdigest()!=PIN:
        raise ValueError("Frozen verifier changed")
    source=raw.decode()
    updates={
        'HERE=Path(__file__).resolve().parent':f'HERE=Path({str(directory)!r})',
        'DEST=Path("C:/Program Files/DSG-MARS-UI-v12")':'DEST=Path("C:/Program Files/DSG-MARS-UI-v13")',
        'INV="f046d94b7ca54b50ddb929b0ee5cacab0ddcc731f79a80c38eb5b0125431c0da"':f'INV={metadata["inventorySha256"]!r}',
        '8928901db1f608b24d46a610f5707625073d586c0977b2129ccfc5321fe64a5a':ACTIVE,
        'BKL046_MARS_PROTECTED_PROGRAM_V12_VERIFY_STAGING':'BKL046_MARS_PROTECTED_PROGRAM_V13_VERIFY_STAGING',
    }
    for old,new in updates.items():
        if source.count(old)!=1:
            raise ValueError(f"Unknown verifier boundary: {old}")
        source=source.replace(old,new)
    namespace={"__name__":"pinned_staging_verifier","__file__":str(SOURCE)}
    exec(compile(source,str(SOURCE),"exec"),namespace)
    part=namespace["PART"]
    namespace["read"](part/"selettore.ps1",SELECTOR)
    staged_supervisor=namespace["read"](part/"supervisore.py")
    if SELECTOR.encode() not in staged_supervisor:
        raise ValueError("Supervisor selector binding missing")
    if sha256(staged_supervisor).hexdigest().encode() not in namespace["read"](part/"ingresso.py"):
        raise ValueError("Supervisor ingress binding missing")
    args=sys.argv
    try:
        sys.argv=[str(SOURCE),str(report)]
        namespace["main"]()
    finally:
        sys.argv=args


if __name__=="__main__":
    main()
