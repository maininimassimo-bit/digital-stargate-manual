"""Identify the LSF code paths compiled into the published Debian sky recipe."""
from hashlib import sha256
import json
import lzma
from pathlib import Path
import sys
import tarfile

root=Path(sys.argv[1])
control=None
with lzma.open(root/"Packages.xz","rt",encoding="utf-8") as index:
    lines=[]
    for line in index:
        if line.strip():
            lines.append(line)
            continue
        if lines[0].strip()=="Package: cpl-plugin-muse":
            control=dict(tuple(text.strip().split(": ",1)) for text in lines if text[0].isalpha() and ": " in text)
            break
        lines.clear()
if control is None or control["Version"]!="2.8.7+dfsg-3" or control["Architecture"]!="amd64":
    raise ValueError("Unexpected package metadata")
package=root/Path(control["Filename"]).name
raw=package.read_bytes()
if len(raw)!=int(control["Size"]) or sha256(raw).hexdigest()!=control["SHA256"]:
    raise ValueError("Package hash differs from Debian Packages index")
with tarfile.open(root/"data.tar.xz","r:xz") as archive:
    plugin,lib=[archive.extractfile(path).read() for path in (
        "./usr/lib/x86_64-linux-gnu/cpl/plugins/muse-2.8.7/muse_create_sky.so",
        "./usr/lib/x86_64-linux-gnu/muse-2.8.7/libmuse.so.43.2.2",
    )]
if not (plugin.startswith(b"\x7fELF\x02\x01") and lib.startswith(b"\x7fELF\x02\x01")):
    raise ValueError("Expected 64-bit little-endian ELF")
symbols=("muse_lsf_cube_load_all","muse_processing_lsf_params_load","muse_sky_subtract_lines_old",
         "muse_sky_lines_fit_old","muse_sky_lines_fit")
present={symbol:(symbol.encode()+b"\x00") in plugin for symbol in symbols}
if not present["muse_lsf_cube_load_all"] or not present["muse_sky_lines_fit"]:
    raise ValueError("Unexpected recipe symbol strings")
report=dict(
    bookwormPackage=control["Filename"],packageSha256=control["SHA256"],
    metadataIndexSha256=sha256((root/"Packages.xz").read_bytes()).hexdigest(),
    skyRecipeSha256=sha256(plugin).hexdigest(),libMuseSha256=sha256(lib).hexdigest(),
    skyRecipeSymbolStrings=present,
    legacyLsfFallbackPresent=all(present[symbol] for symbol in symbols[1:4]),
    legacyLsfArtifactIdentityProved=False, skyRecipeExecuted=False,
)
with (root/"lsf-runtime.json").open("x",encoding="utf-8") as file:
    json.dump(report,file,indent=2,sort_keys=True)
print(json.dumps(report,sort_keys=True))
