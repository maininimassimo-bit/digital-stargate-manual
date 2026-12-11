from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from urllib.request import urlopen


PRODUCTS=tuple(f"{field}{kind}.fits.gz" for field in (119,153) for kind in (".fl","h3.mn","du.mn"))
ROOT=Path(__file__).parent
BASE="https://amundsen.swarthmore.edu/SHASSA/Images/"


def read(name):
    for domain in (BASE,BASE.replace("amundsen.swarthmore.edu","amundsen.astro.swarthmore.edu")):
        url=domain+name
        try:
            with urlopen(url,timeout=18) as reply:
                raw=reply.read(4_000_001)
            assert raw[:2]==b"\x1f\x8b" and len(raw)<=4_000_000
            with (ROOT/name).open("xb") as file:
                file.write(raw)
            return dict(file=name,bytes=len(raw),sha256=sha256(raw).hexdigest(),source=url)
        except OSError as err:
            error=str(err)
    return dict(file=name,diagnostic=error)


if __name__=="__main__":
    with ThreadPoolExecutor(max_workers=4) as pool:
        result=list(pool.map(read,PRODUCTS))
    (ROOT/"acquisizione.json").write_text(json.dumps(result,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    print([(a["file"],a.get("bytes"),a.get("diagnostic")) for a in result])
