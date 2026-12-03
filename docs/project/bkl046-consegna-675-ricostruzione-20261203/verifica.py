"""Independent readback of all historical reports from fresh Git plus the residual archive."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import subprocess as sp
import sys
import zipfile

archive, store, output = map(Path, sys.argv[1:])
revision = "d9547032ff735a0407a0aa2f16652d1b56682d36"
repo = "https://github.com/maininimassimo-bit/digital-stargate-manual.git"
inventory_pin = "d92763dd5da346d67c0bda1f4a4bba0a855d7632b0ec92eab400998cdb3f8bb5"
manifest_pin = "1302b484e16309447a0c08aa11573de037069ee4d576f6ba15f5de5eab73db19"
archive_pin = "0af2b1c862113f854e314f7e909880e34eb36b43ddbc0bd73c6a4d562828606b"

def pinned(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"Different pinned source: {path.name}")
    return raw

helper = archive / "BKL046-conoscenza-ricostruzione-ibrida-20261203" / "verifica.py"
pinned(helper, "b204b70c1c235b82c5fbfeea98f961937ce1b6e9e17198abeda26bbcde3ee63e")
api = runpy.run_path(str(helper))
require = api["require"]
require(sp.check_output(["git","-C",str(store),"rev-parse","--verify","FETCH_HEAD"]).decode().strip()
        == revision,"WRONG_FETCH_HEAD")
env = dict(os.environ, GIT_NO_LAZY_FETCH="1")
api["git_paths"].__globals__["REVISION"] = revision
paths = api["git_paths"](store)
by_object = defaultdict(list)
for path, oid in paths.items():
    by_object[oid].append(path)

source = archive / "BKL046-conoscenza-copertura-20261203-47dfca85" / "copertura.json"
rows = json.loads(pinned(source, inventory_pin))["reports"]
require(sorted(r["ordinal"] for r in rows) == list(range(708)) and
        len({r["gitBlob"] for r in rows}) == len({r["sha256"] for r in rows}) == 708,
        "INVENTORY_SCOPE")
residual = archive / "BKL046-consegna-residui-33-20261203"
manifest_raw = pinned(residual / "inventario-residui-33.json", manifest_pin)
manifest = json.loads(manifest_raw)
require(manifest["schema"] == "BKL046_HISTORICAL_RESIDUALS_33_V1", "RESIDUAL_MANIFEST_SCHEMA")
zip_path = residual / "BKL046-originali-residui-33.zip"
require(zip_path.stat().st_size == 19089181 and api["file_hash"](zip_path) == archive_pin,
        "RESIDUAL_ARCHIVE_DIGEST")
entries = {r["ordinal"]:r for r in manifest["originals"]}
require(len(entries) == len(manifest["originals"]) == 33, "RESIDUAL_ORDINAL_SCOPE")

remote, local = [], []
proved_delta = set()
for row in rows:
    ordinal = row["ordinal"]
    matches = sorted(by_object[row["gitBlob"]])
    if ordinal in entries:
        require(not matches, f"LOCAL_PRESENT_IN_PUBLIC_TREE:{ordinal}")
        local.append(row)
        continue
    require(matches, f"REMOTE_ORIGINAL_MISSING:{ordinal}")
    if not row["exactPaths"]:
        proved_delta.add(ordinal)
    else:
        require(any(path in matches for path in row["exactPaths"]), f"ORIGINAL_PATH_LOST:{ordinal}")
    remote.append(dict(row, exactPaths=matches))
require(len(remote) == 675 and len(local) == 33 and proved_delta == {460,510,647}, "REMOTE_ORDINAL_SCOPE")

def present_originals(wanted):
    request = "".join(row["gitBlob"]+"\n" for row in wanted).encode("ascii")
    response = sp.check_output(["git","-C",str(store),"cat-file","--batch-check=%(objectname) %(objecttype)"],
                               input=request, env=env)
    return sum(line.endswith(b" blob") for line in response.splitlines())

require(present_originals(remote) == 0, "FRESH_STORE_ALREADY_CONTAINS_ORIGINALS")
sp.run(["git","-C",str(store),"-c","gc.auto=0","fetch","--quiet","--no-tags","--filter=blob:none",
        "--stdin",repo], input="".join(row["gitBlob"]+"\n" for row in remote).encode("ascii"),
       check=True, env=env)
require(present_originals(remote) == len(remote), "REMOTE_TRANSFER_INCOMPLETE")
require(present_originals(local) == 0, "LOCAL_ORIGINAL_FOUND_IN_FETCHED_PACK")

ledger = {}
api["add_remote"](store, paths, remote, ledger)
with zipfile.ZipFile(zip_path) as package:
    leaf = "inventario-residui-33.json"
    members = [r["member"] for r in entries.values()] + [leaf]
    require(sorted(package.namelist()) == sorted(members) and len(set(members)) == len(members)
            and package.read(leaf) == manifest_raw,"RESIDUAL_MEMBERS")
    for row in local:
        entry = entries[row["ordinal"]]
        for key in ("bytes","sha256","gitBlob"):
            require(entry[key] == row[key], f"RESIDUAL_ENTRY:{row['ordinal']}")
        with package.open(entry["member"]) as item:
            api["read_segment"](item,package.getinfo(entry["member"]).file_size,row)
            require(item.read(1) == b"", "RESIDUAL_FRAME")
        ledger[row["ordinal"]] = (row["sha256"],"local")
require(len(ledger) == 708,"INCOMPLETE_ORIGINALS")
index = "".join(f"{i:04d} {digest} {source}\n" for i,(digest,source) in sorted(ledger.items()))
with (output / "riscontro.json").open("x", encoding="utf-8", newline="\n") as out:
    json.dump(dict(schema="BKL046_HISTORICAL_ORIGINALS_HYBRID_READBACK_V2", head=revision,
                   verifiedOriginalObjects=Counter(source for _,source in ledger.values()),
                   newlyVerifiedFromFreshStore=sorted(proved_delta),
                   githubVerifiedBytes=sum(row["bytes"] for row in remote),
                   localOnlyVerifiedBytes=sum(row["bytes"] for row in local),
                   orderedReadbackLedgerSha256=sha256(index.encode("ascii")).hexdigest(),
                   inventorySha256=inventory_pin,localArchiveSha256=archive_pin,
                   completeFromGitHubAlone=False,redistributedLocalOriginals=False,
                   consolidatedKnowledgeBaseIncluded=False,scientificClosures=0),
              out, indent=2, sort_keys=True, allow_nan=False)
    out.write("\n")