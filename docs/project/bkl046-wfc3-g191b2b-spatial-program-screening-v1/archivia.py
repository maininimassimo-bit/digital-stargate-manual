from hashlib import file_digest, sha256
import json
from pathlib import Path
from shutil import copyfileobj
import sys
from zipfile import ZIP_DEFLATED, ZipFile


def digest(path):
    with path.open("rb") as source:
        return file_digest(source, "sha256").hexdigest()


def main():
    root, mirror = map(Path, sys.argv[1:])
    if (root/"riscontro.json").read_bytes() != (root/"replay.json").read_bytes():
        raise ValueError("Two separate executions differ")
    receipt = json.loads((root/"acquisizione.json").read_bytes())
    plan = json.loads((root/"protocollo.json").read_bytes())
    observed = {item["file"] for row in receipt["records"] for item in row["entries"]}
    if any(f"{key}_flc.fits" not in observed for key in plan["individualCatalogRecords"]):
        raise ValueError("An individual catalog entry is absent from its association")
    pins = {}
    for row in receipt["records"]:
        obs = row["observation"]
        pins[f"source/{obs}-query.json"] = row["querySha256"]
        pins[f"source/{obs}-products.json"] = row["productsSha256"]
        for item in row["entries"]:
            pins["source/"+item["file"]] = item["sha256"]
    for item in json.loads((root/"metadati-flt.json").read_bytes())["files"]:
        pins["source/"+item["file"]] = item["sha256"]
    pins.update({f"UVIS{chip}wfc3_map.fits": pin for chip,pin in plan["pam"].items()})
    pins["catalogo.json"] = plan["catalogSha256"]
    pins["protocollo.json"] = receipt["protocolSha256"]
    pins["acquisisci.py"] = receipt["programSha256"]
    for name in ("README.md","misura.py","archivia.py","acquisizione.json","riscontro.json","replay.json","riconcilia.py","riscontro-precedente.json","riscontro-visite.json","riconciliazione.json","metadati-flt.py","metadati-flt.json"):
        pins[name] = digest(root/name)
    for name, expected in pins.items():
        if digest(root/name) != expected:
            raise ValueError(f"Source changed: {name}")
    archive = root/(root.name+".zip")
    with ZipFile(archive,"x",ZIP_DEFLATED,compresslevel=3) as output:
        for name in sorted(pins):
            output.write(root/name, name)
    mirror.mkdir()
    copy = mirror/archive.name
    with archive.open("rb") as src, copy.open("xb") as dst:
        copyfileobj(src,dst,1024**2)
    fingerprint = digest(archive)
    for path in (archive,copy):
        if digest(path) != fingerprint:
            raise ValueError("Copies differ")
        with ZipFile(path) as check:
            if check.namelist() != sorted(pins):
                raise ValueError("Unexpected member set")
            for name, expected in pins.items():
                with check.open(name) as member:
                    if file_digest(member,"sha256").hexdigest() != expected:
                        raise ValueError(f"Archive differs: {name}")
    result = dict(archive=archive.name, sha256=fingerprint, copies=2, members=pins)
    with (root/"custodia.json").open("x",encoding="utf-8",newline="\n") as output:
        json.dump(result,output,sort_keys=True,indent=2)
        output.write("\n")
    print(fingerprint,len(pins),flush=True)


if __name__ == "__main__":
    main()




