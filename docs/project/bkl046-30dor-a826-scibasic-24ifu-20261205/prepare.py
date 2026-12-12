"""Pack the complete FITS inputs in historic SOF order and hash each stream in flight."""
from hashlib import sha256
import io
import json
from pathlib import Path
import sys
import tarfile

root,graph,work,archive=map(Path,sys.argv[1:])
raw=graph.read_bytes()
graph_pin="6e3847226f5bb89b5351bb99f482f379910c647ac28c22a27ae4c7841afe9255"
if sha256(raw).hexdigest()!=graph_pin:
    raise ValueError("Unexpected graph")
doc=json.loads(raw)
row=doc["orderedStages"][0]
if (row["id"],row["recipe"],row["args"])!=("MUSE.2014-08-19T08:39:12.569","muse_scibasic",["--nifu=-1"]):
    raise ValueError("Unexpected stage")
reports=[]
class HashSource:
    def __init__(self,source):
        self.source=source
        self.digest=sha256()
    def read(self,size):
        content=self.source.read(size)
        self.digest.update(content)
        return content

class HashSink:
    def __init__(self,sink):
        self.sink=sink
        self.digest=sha256()
    def write(self,data):
        n=self.sink.write(data)
        if n!=len(data):
            raise OSError("Short archive write")
        self.digest.update(data)
        return n

with (archive/"ingressi.tar").open("xb") as file:
    sink=HashSink(file)
    with tarfile.open(fileobj=sink,mode="w|",format=tarfile.USTAR_FORMAT,bufsize=4*1024*1024) as tar:
        for i,edge in enumerate(row["sof"],1):
            tag=edge["role"]
            rec=doc["archiveInputs"][edge["asset"]]
            source=root/rec["path"]
            name=f"{i:02d}-{tag.lower()}.fits"+(".fz" if source.suffix==".fz" else "")
            if source.stat().st_size!=rec["bytes"]:
                raise ValueError(f"Different size: {source}")
            info=tarfile.TarInfo(name)
            info.size=rec["bytes"]
            with source.open("rb") as f:
                reader=HashSource(f)
                tar.addfile(info,reader)
                if f.read(1) or reader.digest.hexdigest()!=rec["sha256"]:
                    raise ValueError(f"Source mismatch: {source}")
            reports.append(dict(tag=tag,name=name,source=rec))
            print(f"{tag}: {info.size}",flush=True)
    total=file.tell()

def store(name,text):
    with (work/name).open("x",encoding="utf-8",newline="\n") as f:
        f.write(text)
store("stage.sof","".join(f"/mnt/dsg-scratch/input/{r['name']} {r['tag']}\n" for r in reports))
store("SHA256SUMS","".join(f"{r['source']['sha256']}  {r['name']}\n" for r in reports))
store("input-bytes.txt",f"{total}\n")
store("inputs.json",json.dumps(dict(stage=row["id"],graphSha256=graph_pin,
                                  tarSha256=sink.digest.hexdigest(),tarBytes=total,inputs=reports),
                             indent=2,sort_keys=True)+"\n")
print(f"TAR {total} {sink.digest.hexdigest()}",flush=True)
