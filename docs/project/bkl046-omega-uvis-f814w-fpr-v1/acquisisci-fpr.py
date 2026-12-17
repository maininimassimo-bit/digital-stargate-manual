from hashlib import file_digest
import json
from pathlib import Path
from shutil import copyfileobj
from urllib.request import urlopen
from sys import argv
base=Path(argv[1])
source="https://cdn.gea.esac.esa.int/Gaia/gfpr/Crowded_fields/crowded_field_source/"
name="CrowdedFieldSource_001.csv.gz"
def digest(path,alg):
    with path.open("rb") as f:return file_digest(f,alg).hexdigest()
with urlopen(source+"_MD5SUM.txt",timeout=20) as request:
    raw=request.read(4096)
pin,leaf=raw.decode("ascii").split()
assert leaf.lstrip("*")==name and len(pin)==32
with (base/"_MD5SUM.txt").open("xb") as f:f.write(raw)
path=base/name
partial=path.with_suffix(".partial")
with urlopen(source+name,timeout=45) as request,partial.open("xb") as output:
    assert int(request.headers["Content-Length"])==198449669
    copyfileobj(request,output,1024**2)
assert partial.stat().st_size==198449669 and digest(partial,"md5")==pin
partial.rename(path)
out=dict(source=source+name,bytes=path.stat().st_size,md5=pin,sha256=digest(path,"sha256"))
with (base/"fonte-esa.json").open("x",encoding="utf-8") as f:json.dump(out,f,indent=2);f.write("\n")
print(json.dumps(out))