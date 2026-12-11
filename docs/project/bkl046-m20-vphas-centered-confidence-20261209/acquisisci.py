from concurrent.futures import ThreadPoolExecutor
from hashlib import file_digest
import json
from pathlib import Path
import tempfile
from urllib.request import urlopen

ROOT=Path(__file__).parent
FILES={
    "haScience":"ADP.2016-08-09T11:09:49.570",
    "rScience":"ADP.2016-08-09T11:09:49.553",
    "haWeight":"ADP.2016-08-09T11:09:49.548",
    "rWeight":"ADP.2016-08-09T11:09:49.552",
}


def get(entry):
    role,pid=entry
    url="https://dataportal.eso.org/dataPortal/file/"+pid
    with tempfile.TemporaryDirectory(dir=ROOT) as folder:
        scratch=Path(folder)/"product"
        count=0
        with urlopen(url,timeout=45) as reply,scratch.open("xb") as file:
            length=reply.headers.get("Content-Length")
            for block in iter(lambda:reply.read(4<<20),b""):
                count+=len(block)
                if count>800_000_000:
                    raise ValueError(f"{role}: unexpected size")
                file.write(block)
        if length is not None:
            assert count==int(length)
        assert count%2880==0
        with scratch.open("rb") as stream:
            assert stream.read(8)==b"SIMPLE  "
            stream.seek(0)
            pin=file_digest(stream,"sha256").hexdigest()
        target=ROOT/(role+".archive.fits")
        scratch.rename(target)
    return dict(role=role,pid=pid,url=url,file=target.name,bytes=count,sha256=pin)


if __name__=="__main__":
    with ThreadPoolExecutor(max_workers=4) as pool:
        results=list(pool.map(get,FILES.items()))
    with (ROOT/"acquisizione.json").open("x",encoding="utf-8",newline="\n") as out:
        json.dump(results,out,indent=2,sort_keys=True)
        out.write("\n")
    print([(row["role"],row["bytes"]) for row in results],flush=True)
