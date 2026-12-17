"""Identify the archived MUSE combine plug-in and check historical parameters."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
import tarfile
import xml.etree.ElementTree as ET

root,work,out=map(Path,sys.argv[1:])


def pinned(path,want):
    data=path.read_bytes()
    if sha256(data).hexdigest()!=want:
        raise ValueError(f"{path.name}: artifact differs")
    return data


def ar_member(data,name):
    if not data.startswith(b"!<arch>\n"):
        raise ValueError("Invalid Debian archive")
    offset=8
    while offset<len(data):
        header=data[offset:offset+60]
        if len(header)!=60 or header[-2:]!=b"\x60\n":
            raise ValueError("Invalid ar header")
        leaf=header[:16].decode("ascii").strip().rstrip("/")
        length=int(header[48:58])
        start=offset+60
        if start+length>len(data):
            raise ValueError("Truncated ar member")
        if leaf==name:
            return data[start:start+length]
        offset=start+length+length%2
    raise ValueError(f"Missing ar member {name}")


pin_source="c74a958eb3c02b3e209dcecff63700db557d2f3fd186a64d9b3df4aa5054c658"
pin_patches="0d21c37beee4c100d8ad4fbe03e2bf96808ac41b70a59e10eaf1892ca133943c"
pin_binary="4133d6873d3613913382d65bda1389aac4234ad701a57d42f06884cf278cc77a"
pin_history="f02364c8dbcd3b26d72a8028dceee6ad59f37a4f2a4e6bd408b912a9f0d50720"
source=root/"BKL046-30Dor-A826-scipost-ingressi-20261205"
orig=pinned(source/"cpl-plugin-muse_2.8.7+dfsg.orig.tar.xz",pin_source)
patches=pinned(source/"cpl-plugin-muse_2.8.7+dfsg-3.debian.tar.xz",pin_patches)
binary=pinned(work/"cpl-plugin-muse_2.8.7+dfsg-3_amd64.deb",pin_binary)
history=json.loads(pinned(root/"BKL046-30Dor-A826-protocollo-replica-20261204/parametri-storici.json",pin_history))
with tarfile.open(fileobj=BytesIO(orig),mode="r:xz") as tar:
    parameters={node.attrib["name"]:node for node in ET.fromstring(
        tar.extractfile("muse-2.8.7/recipes/muse_exp_combine.xml").read()).iter("parameter")}
with tarfile.open(fileobj=BytesIO(patches),mode="r:xz") as tar:
    series=tar.extractfile("debian/patches/series").read().decode().splitlines()
    contributors=[]
    for line in series:
        name=line.strip()
        if not name or name.startswith("#"):
            continue
        patch=tar.extractfile("debian/patches/"+name).read().decode()
        if any(line.startswith(("+++ ","--- ")) and "muse_exp_combine" in line for line in patch.splitlines()):
            contributors.append(name)
    if contributors:
        raise ValueError("Debian patches alter the recipe files: "+str(contributors))

with tarfile.open(fileobj=BytesIO(ar_member(binary,"data.tar.xz")),mode="r:xz") as tar:
    path="usr/lib/x86_64-linux-gnu/cpl/plugins/muse-2.8.7/muse_exp_combine.so"
    member=tar.extractfile("./"+path).read()
if not member.startswith(b"\x7fELF\x02\x01") or int.from_bytes(member[18:20],"little")!=62:
    raise ValueError("Expected a 64-bit AMD64 ELF module")
symbols=("muse_xcombine_weights","muse_xcombine_tables","muse_postproc_cube_load_output_wcs")
if any(symbol.encode()+b"\x00" not in member for symbol in symbols):
    raise ValueError("Compiled dependency differs")
defaults={name:parameters[name].findtext("default") for name in
          ("format","save","weight","crtype","crsigma","ld","pixfrac","resample")}
stages=[stage for stage in history["orderedCommands"] if "muse_exp_combine" in stage["argv"]]
if len(stages)!=1:
    raise ValueError("Historical combination absent or repeated")
stage=stages[0]
argv=stage["argv"]
effective=stage["effectiveFromLog"]
past_args=argv[argv.index("muse_exp_combine")+1:-1]
if past_args!=["--format=sdpCube","--save=cube,combined"]:
    raise ValueError("Historical option set differs")
if "sdpCube" not in {e.text for e in parameters["format"].findall("enumeration/value")}:
    raise ValueError("Candidate does not support sdpCube")
dust=effective["cosmicRejection"]
sampling=effective["resampling"]
xy,z=map(float,defaults["pixfrac"].split(","))
if (defaults["weight"]!="exptime" or defaults["crtype"]!=dust["statistic"]
    or float(defaults["crsigma"])!=dust["sigma"] or defaults["resample"]!=sampling["method"]
    or [xy,xy,z]!=sampling["fraction"] or int(defaults["ld"])!=sampling["ld"]):
    raise ValueError("Candidate weight, rejection or drizzle settings differ")
result={"sourceSha256":pin_source,"patchArchiveSha256":pin_patches,"packageSha256":pin_binary,
        "historicalParametersSha256":pin_history,"historicalArguments":past_args,
        "candidateDefaults":defaults,"candidatePlugin":"/"+path,"pluginSha256":sha256(member).hexdigest(),
        "pluginBytes":len(member),"compiledDependencies":list(symbols),
        "scope":"archived Debian AMD64 module and historical parameters",
        "guestPluginIdentityVerified":False,"combineExecuted":False,"scientificEquivalenceVerified":False}
with out.open("x",encoding="utf-8",newline="\n") as file:
    json.dump(result,file,sort_keys=True,indent=2)
    file.write("\n")
print(result["pluginSha256"])