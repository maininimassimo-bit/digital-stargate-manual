"""Materialize and inspect only the path bindings of the frozen CFA fixture."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape
import zipfile

FIXTURE="47581e2337bd18aa047e7bd95bfb796f98da930a770d426ee5e16cf005a90728"
NS="{http://www.pixinsight.com/xdrz}"
NAME=re.compile(r"(?:inputs|sidecars)/[A-Za-z0-9._-]+\.(?:xisf|xdrz)\Z")
META={"protocollo.json","casi.json","manifest.json"}
MARKER="binding.json"

def require(ok, code):
    if not ok:
        raise ValueError(code)

def ordinary(path, directory):
    s=path.lstat()
    require(not (s.st_file_attributes&stat.FILE_ATTRIBUTE_REPARSE_POINT),"REPARSE_POINT")
    require((stat.S_ISDIR(s.st_mode) if directory else stat.S_ISREG(s.st_mode)),"WRONG_FILE_KIND")
    if not directory:
        require(s.st_nlink==1,"MULTIPLE_FILE_LINKS")
    return s

def digest(data):
    return sha256(data).hexdigest()

def close_write(path,value):
    with path.open("xb") as stream:
        stream.write(value)
        stream.flush()
        os.fsync(stream.fileno())

def fixture_archive(fixture):
    archive=fixture.read_bytes()
    require(digest(archive)==FIXTURE,"FIXTURE_SHA256")
    with zipfile.ZipFile(fixture) as z:
        names=z.namelist()
        require(len(names)==len(set(names))==148,"FIXTURE_MEMBERS")
        require(all(name in META or NAME.fullmatch(name) for name in names),"MEMBER_PATH")
        files={name:z.read(name) for name in names}
    pins=json.loads(files["manifest.json"])
    require(set(pins)==set(files)-{"manifest.json"},"MANIFEST_MEMBERS")
    for name,pin in pins.items():
        raw=files[name]
        require(len(raw)==pin["bytes"] and digest(raw)==pin["sha256"],"MEMBER_SHA256")
    return files

def bind_sidecar(raw,files,root):
    text=raw.decode()
    original=ET.fromstring(text)
    require(original.tag==NS+"xdrz","XDRZ_ROOT")
    tags=("SourceImage","CFASourceImage")
    changed=[]
    for tag in tags:
        matches=original.findall(NS+tag)
        require(len(matches)==1,"XDRZ_PATH_ELEMENT")
        old=matches[0].text
        require(old in files and old.startswith("inputs/") and old.endswith(".xisf"),"XDRZ_SOURCE")
        absolute=(root/old).as_posix()
        require(PurePosixPath(old).parts[0]=="inputs","XDRZ_SOURCE")
        old_xml=escape(old)
        new_xml=escape(absolute)
        require(text.count(old_xml)==1,"XDRZ_PATH_DUPLICATE")
        text=text.replace(old_xml,new_xml,1)
        changed.append((tag,old_xml,new_xml,absolute))
    parsed=ET.fromstring(text)
    recovered=text
    for tag,old_xml,new_xml,absolute in changed:
        require(parsed.findtext(NS+tag)==absolute and recovered.count(new_xml)==1,"XDRZ_ABSOLUTE")
        recovered=recovered.replace(new_xml,old_xml,1)
    require(recovered.encode()==raw,"XDRZ_NON_PATH_CHANGE")
    return text.encode()

def expected_files(files,root):
    return {name:(bind_sidecar(raw,files,root) if name.endswith(".xdrz") else raw)
            for name,raw in files.items()}

def inspection(root,expected, marker_required):
    state=ordinary(root,True)
    now={p.name for p in root.iterdir()}
    desired={"inputs","sidecars",*META}
    require(now==desired|({MARKER} if marker_required else set()),"BINDING_TOPLEVEL_MEMBERS")
    for folder in ("inputs","sidecars"):
        ordinary(root/folder,True)
        actual={p.relative_to(root).as_posix() for p in (root/folder).iterdir()}
        require(actual=={n for n in expected if n.startswith(folder+"/")},"BINDING_TREE_MEMBERS")
    fingerprints={}
    for name,bytes_expected in sorted(expected.items()):
        path=root/name
        ordinary(path,False)
        raw=path.read_bytes()
        require(raw==bytes_expected,"BINDING_BYTES")
        fingerprints[name]=dict(bytes=len(raw),sha256=digest(raw))
    result=dict(schema="BKL046_CFA_ABSOLUTE_FIXTURE_BINDING_V1",fixtureSha256=FIXTURE,
                host=os.environ["COMPUTERNAME"],directoryDevice=state.st_dev,directoryInode=state.st_ino,
                root=root.as_posix(),files=fingerprints,absoluteBindings=96,
                nativeExecutions=0,admissionRequested=False)
    if marker_required:
        ordinary(root/MARKER,False)
        require(json.loads((root/MARKER).read_bytes())==result,"BINDING_MARKER")
    return result

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("mode",choices=("materialize","inspect"))
    parser.add_argument("fixture",type=Path)
    parser.add_argument("root",type=Path)
    a=parser.parse_args()
    require(os.name=="nt" and os.environ.get("COMPUTERNAME","").upper()=="DSG-SHARED","REQUIRED_HOST")
    require(a.root.is_absolute() and a.root.drive.upper()=="O:" and
            a.root.parent==Path("O:/") and a.root.name.startswith("BKL046-Variable15-bound-"),
            "BINDING_DESTINATION")
    root=a.root.absolute()
    ordinary(root.parent,True)
    source=fixture_archive(a.fixture)
    expected=expected_files(source,root)
    require(sum(name.endswith(".xdrz") for name in expected)==96,"XDRZ_COUNT")
    if a.mode=="materialize":
        root.mkdir(exist_ok=False)
        ordinary(root,True)
        for folder in ("inputs","sidecars"):
            (root/folder).mkdir(exist_ok=False)
            ordinary(root/folder,True)
        for name,value in sorted(expected.items()):
            close_write(root/name,value)
        result=inspection(root,expected,False)
        close_write(root/MARKER,(json.dumps(result,sort_keys=True,indent=2)+"\n").encode())
    result=inspection(root,expected,True)
    print(json.dumps({key:value for key,value in result.items() if key!="files"}|
                     {"filesVerified":len(result["files"]),
                      "bindingSha256":digest((root/MARKER).read_bytes())},sort_keys=True))

if __name__=="__main__":
    main()
