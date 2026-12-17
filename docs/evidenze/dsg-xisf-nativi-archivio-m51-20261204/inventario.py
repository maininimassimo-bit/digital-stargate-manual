from collections import Counter
import json
from zipfile import ZipFile, BadZipFile
from pathlib import Path
import struct
import subprocess
import sys
import xml.etree.ElementTree as ET

ROOT=Path(sys.argv[1])
RG=sys.argv[2]
NS="{http://www.pixinsight.com/xisf}"

def header(stream):
    prefix=stream.read(16)
    if len(prefix)!=16 or prefix[:8]!=b"XISF0100":
        raise ValueError("header signature")
    length=struct.unpack_from("<I",prefix,8)[0]
    if not 1<=length<=2*1024**2:
        raise ValueError("header length")
    body=stream.read(length)
    if len(body)!=length or b"<!DOCTYPE" in body.upper() or b"<!ENTITY" in body.upper():
        raise ValueError("header boundaries")
    return ET.fromstring(body)

def main():
    result=subprocess.run([RG,"--files",str(ROOT),"-0","-g","*.xisf","-g","!**/.git/**",
                           "-g","!**/site-packages/**"],capture_output=True)
    if result.returncode not in (0,1):
        raise RuntimeError("Directory enumeration failed")
    found,errors,apps= [],Counter(),Counter()
    scanned=0
    archive_count=0

    def inspect(name,stream):
        nonlocal scanned
        scanned+=1
        try:
            tree=header(stream)
            images=tree.findall(NS+"Image")
            props=list(tree.iter(NS+"Property"))
            creator=next((node.get("value",node.text or "") for node in props
                          if node.get("id")=="XISF:CreatorApplication"),"absent")
            apps["PixInsight" if "pixinsight" in creator.lower() else "other" if creator!="absent" else "absent"]+=1
            spfc=[node for node in props if node.get("id","").startswith("PCL:SPFC:")]
            if spfc:
                found.append(dict(path=name,creatorPixInsight="pixinsight" in creator.lower(),
                                  imageCount=len(images),geometry=[img.get("geometry") for img in images],
                                  spfc=[dict(id=node.get("id"),type=node.get("type"),
                                             location=node.get("location","scalar").split(":")[0]) for node in spfc]))
        except (ValueError,OSError,ET.ParseError) as error:
            errors[str(error) if isinstance(error,ValueError) else type(error).__name__]+=1

    def excluded(name):
        return "m27" in name.lower() or any(segment.startswith("bkl051")
                    for segment in name.lower().replace("/","\\").split("\\"))

    for name in sorted(v for v in result.stdout.decode("utf-8").split("\0") if v):
        if not excluded(name):
            try:
                with Path(name).open("rb") as stream:
                    inspect(name,stream)
            except OSError:
                errors["OpenError"]+=1
    for path in sorted(ROOT.glob("*.zip")):
        if excluded(path.name) or not any(token in path.name.upper() for token in ("MARS","XISF","PJSR","V571")):
            continue
        try:
            with ZipFile(path) as archive:
                archive_count+=1
                for member in archive.infolist():
                    if member.filename.lower().endswith(".xisf") and not excluded(member.filename):
                        with archive.open(member) as stream:
                            inspect(f"{path}!{member.filename}",stream)
        except (OSError,ValueError,BadZipFile):
            errors["ArchiveError"]+=1
    print(json.dumps(dict(scanned=scanned,archiveCount=archive_count,creatorCounts=dict(apps),spfc=found,
                          errors=dict(errors),declaredCreatorDoesNotEstablishProvenance=True),indent=2,sort_keys=True))

if __name__=="__main__":
    main()
