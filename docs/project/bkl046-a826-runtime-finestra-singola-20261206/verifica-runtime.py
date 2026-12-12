"""Read the exact amd64 make_cube module and verify its parameter contract."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
import tarfile
import xml.etree.ElementTree as ET

ROOT=Path(__file__).parent.parent
COMBINE=ROOT/"BKL046-30Dor-A826-finestra-combinazione-20261205"
INGRESS=ROOT/"BKL046-30Dor-A826-scipost-ingressi-20261205"
BINARY=("cpl-plugin-muse_2.8.7+dfsg-3_amd64.deb","4133d6873d3613913382d65bda1389aac4234ad701a57d42f06884cf278cc77a")
SOURCE=("cpl-plugin-muse_2.8.7+dfsg.orig.tar.xz","c74a958eb3c02b3e209dcecff63700db557d2f3fd186a64d9b3df4aa5054c658")
PATCH=("cpl-plugin-muse_2.8.7+dfsg-3.debian.tar.xz","0d21c37beee4c100d8ad4fbe03e2bf96808ac41b70a59e10eaf1892ca133943c")
PLUGIN="usr/lib/x86_64-linux-gnu/cpl/plugins/muse-2.8.7/muse_scipost_make_cube.so"
REQUIRED=("muse_pixtable_load_restricted_wavelength","muse_postproc_cube_load_output_wcs",
          "muse_postproc_cube_resample_and_collapse","muse_wcs_position_celestial")


def digest(value):
    return sha256(value).hexdigest()


def read(root,pin):
    filename,expected=pin
    raw=(root/filename).read_bytes()
    if digest(raw)!=expected:
        raise ValueError(f"{filename}: fingerprint differs")
    return raw


def member(raw,wanted):
    if not raw.startswith(b"!<arch>\n"):
        raise ValueError("Invalid Debian ar")
    offset=8
    while offset<len(raw):
        header=raw[offset:offset+60]
        if len(header)!=60 or header[-2:]!=b"\x60\n":
            raise ValueError("Invalid ar header")
        filename=header[:16].decode("ascii").strip().rstrip("/")
        size=int(header[48:58])
        start=offset+60
        if start+size>len(raw):
            raise ValueError("Truncated ar")
        if filename==wanted:
            return raw[start:start+size]
        offset=start+size+(size%2)
    raise ValueError(f"No {wanted} member")


def main(output):
    with tarfile.open(fileobj=BytesIO(read(INGRESS,SOURCE)),mode="r:xz") as archive:
        xml=archive.extractfile("muse-2.8.7/recipes/muse_scipost_make_cube.xml").read()
    with tarfile.open(fileobj=BytesIO(read(INGRESS,PATCH)),mode="r:xz") as archive:
        series=archive.extractfile("debian/patches/series").read().decode().splitlines()
        for row in series:
            p=row.split("#",1)[0].strip()
            if p:
                body=archive.extractfile("debian/patches/"+p).read().decode()
                if any(line.startswith(("+++ ","--- ")) and "muse_scipost_make_cube" in line for line in body.splitlines()):
                    raise ValueError("Debian patches change make_cube source")
    with tarfile.open(fileobj=BytesIO(member(read(COMBINE,BINARY),"data.tar.xz")),mode="r:xz") as archive:
        plugin=archive.extractfile("./"+PLUGIN).read()
    if not plugin.startswith(b"\x7fELF\x02\x01") or int.from_bytes(plugin[18:20],"little")!=62:
        raise ValueError("Expected AMD64 ELF module")
    if any((name+"\0").encode() not in plugin for name in REQUIRED):
        raise ValueError("Missing compiled dependency")
    candidates={
        p.get("name"):{"default":p.findtext("default"),"values":[v.text for v in p.findall("enumeration/value")]}
        for p in ET.fromstring(xml).iter("parameter")
    }
    for option,value in [("format","Cube"),("resample","drizzle"),("crtype","median")]:
        if value not in candidates[option]["values"]:
            raise ValueError("Option not exposed by the recipe")
    result={"schema":"BKL046_A826_MAKE_CUBE_RUNTIME_PLAN_V1","packageSha256":BINARY[1],
            "sourceSha256":SOURCE[1],"debPatchesSha256":PATCH[1],"module":"/"+PLUGIN,
            "moduleSha256":digest(plugin),"moduleBytes":len(plugin),"requiredSymbols":list(REQUIRED),
            "recipeOptions":{name:candidates[name] for name in ("lambdamin","lambdamax","format","resample",
                                                                         "crtype","crsigma","rc","ld","pixfrac","dlambda")},
            "librarySha256":"0e2e6a2768616cac5e30cef0a31507a05915e56bdaaa88dbb96a1e4be8a67a57",
            "expectedDebianVersions":{"esorex":"3.13.6+ds-1","cpl-plugin-muse":"2.8.7+dfsg-3"},
            "installedIdentityChecked":False,"recipeExecuted":False,"scientificClosure":False}
    with output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(result,f,indent=2,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main(Path(sys.argv[1]))