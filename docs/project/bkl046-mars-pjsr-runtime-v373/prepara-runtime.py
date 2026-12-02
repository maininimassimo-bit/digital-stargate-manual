"""Stage exact local runtime bytes for a service-independent candidate. No installation."""
from hashlib import file_digest
import json
from pathlib import Path
import shutil
import stat
import sys

HERE=Path(__file__).parent
SOURCE=Path("C:/Program Files/WindowsApps/OpenAI.CodexPrimaryRuntime.v26-1130-87-0_26.1130.87.0_x64__3k8sg7r9htsxt/dependencies")
STAGE=HERE/"runtime"
REPARSE=stat.FILE_ATTRIBUTE_REPARSE_POINT


def file_pin(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


def regular(path,*,is_dir):
    item=path.lstat()
    matches=stat.S_ISDIR(item.st_mode) if is_dir else stat.S_ISREG(item.st_mode)
    if not matches or item.st_file_attributes&REPARSE or path.resolve(strict=True)!=path:
        raise ValueError(f"RUNTIME_SOURCE_TYPE:{path.name}")
    return item


def collect(directory,*,standard_library=False):
    for path in sorted(directory.iterdir(),key=lambda x:x.name.casefold()):
        if standard_library and (path.name in {"site-packages","__pycache__"} or path.suffix==".pyc"):
            continue
        if path.is_dir():
            regular(path,is_dir=True)
            yield from collect(path,standard_library=standard_library)
        else:
            regular(path,is_dir=False)
            yield path


def sources():
    python=SOURCE/"python"
    node=SOURCE/"node/bin"
    for path in (SOURCE,python,python/"DLLs",python/"Lib",SOURCE/"node",node):
        regular(path,is_dir=True)
    for path in sorted(python.iterdir()):
        if path.name in {"python.exe","LICENSE.txt"} or path.suffix==".dll":
            yield path,Path("python")/path.name
    for folder in ("DLLs","Lib"):
        for path in collect(python/folder,standard_library=(folder=="Lib")):
            yield path,Path("python")/path.relative_to(python)
    for path in sorted(node.iterdir()):
        if path.name=="node.exe" or path.suffix==".dll":
            yield path,Path("node")/path.name


def build():
    STAGE.mkdir()
    manifest=[]
    for source,relative in sources():
        before=regular(source,is_dir=False)
        digest=file_pin(source)
        target=STAGE/relative
        target.parent.mkdir(parents=True,exist_ok=True)
        with source.open("rb") as source_stream,target.open("xb") as target_stream:
            shutil.copyfileobj(source_stream,target_stream,1024*1024)
        after=regular(source,is_dir=False)
        staged=regular(target,is_dir=False)
        if (before.st_dev,before.st_ino,before.st_size,before.st_mtime_ns)!=(
                after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns) or (
                staged.st_nlink!=1 or staged.st_size!=before.st_size or file_pin(target)!=digest):
            raise ValueError(f"RUNTIME_COPY_DRIFT:{relative.as_posix()}")
        manifest.append({"path":relative.as_posix(),"bytes":staged.st_size,"sha256":digest})
    names={row["path"] for row in manifest}
    if not {"python/python.exe","python/python312.dll","python/Lib/os.py","node/node.exe"}<=names:
        raise ValueError("RUNTIME_REQUIRED_OBJECTS")
    layout={"schema":"BKL046_MARS_PJSR_RUNTIME_CANDIDATE_V1","sourcePackage":SOURCE.parent.name,
            "files":manifest}
    with (HERE/"runtime-manifest.json").open("xb") as file:
        file.write((json.dumps(layout,sort_keys=True,indent=2)+"\n").encode())
    print(json.dumps({"filesCopied":len(manifest),"bytes":sum(row["bytes"] for row in manifest)}))


if __name__=="__main__":
    build()
