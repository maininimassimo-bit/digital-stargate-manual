import hashlib
import json
import re
import sys
import zipfile
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit


CAPSULE_SHA = "8f70099108fc3a0ca90341f681eb5d9d763096af7528d4ec6043779a34f1ec60"
ORDINALS = (466, 499, 500, 672, 674, 675, 681, 704)
PATHLIKE = re.compile(r"(?i)(?:\b[A-Z]:[\\/]|\\\\[^\\])")
OTHER_MARKERS = re.compile(
    r"(?i)https?://|[\w.+-]+@[\w-]+\.[\w.-]+|password|passphrase|api.?key|private.?key|"
    r"authorization:|bearer\s|\b(?:g[h][porsu]_|github_pat_|sk-)[A-Za-z0-9_]{20,}\b"
)
EMBEDDED = re.compile(
    r"(?im)license|copyright|(?:(?:^|\n)\s*(?:function|class|import|#include)\s+\w+)|data:image/|"
    r"BEGIN [A-Z ]+KEY|(?:^|[\s=:])[A-Za-z0-9+/]{120,}={0,2}(?:$|[\s,])"
)

def text_values(item):
    if isinstance(item, dict):
        for name, value in item.items():
            yield name
            yield from text_values(value)
    elif isinstance(item, list):
        for value in item:
            yield from text_values(value)
    elif isinstance(item, str):
        yield item


ARCHIVE = re.compile(
    r"F:[\\/]Codex[\\/]Produzione[\\/]2026-10-13[\\/]Digital-StarGate-PixInsight"
    r"[\\/](?:work|study|mirror|knowledge)(?:[\\/][A-Za-z0-9._ -]+)+", re.I
)


URLS = re.compile(r"""https?://[^\s<>"']+""", re.I)
INSTALL_ROOT = re.compile(r"C:[\\/]Program Files[\\/]PixInsight(?:[\\/][A-Za-z0-9._ -]+)+", re.I)
SOURCES = {
    "pixinsight.com": ("/doc/docs/",),
    "api.github.com": ("/repos/gaia-dpci/GaiaXPy/git/",),
    "gitlab.com": ("/api/v4/projects/pixinsight%2FPCL/repository/",),
    "classic.sdss.org": ("/dr3/products/",),
    "arxiv.org": ("/html/2206.06215", "/html/2206.06205"),
    "gea.esac.esa.int": ("/archive/documentation/", "/tap-server/tap/", "/data-server/data"),
    "archive.stsci.edu": ("/prepds/stisngsl", "/pub/hlsp/"),
    "raw.githubusercontent.com": ("/gaia-dpci/GaiaXPy/", "/astropy/astroquery/"),
    "www.cosmos.esa.int": ("/web/gaia-users", "/web/gaia", "/web/esdc"),
}
QUERY_KEYS = {
    "gitlab.com": {"path", "per_page", "ref"},
    "gea.esac.esa.int": {"FORMAT", "LANG", "QUERY", "REQUEST", "ID", "RELEASE", "DATA_STRUCTURE",
                        "VALID_DATA", "USE_ZIP_ALWAYS", "RETRIEVAL_TYPE"},
}

def public_reference(raw):
    url = urlsplit(raw.rstrip(".,;)]"))
    if url.scheme != "https" or url.netloc != url.hostname:
        return False
    if not any(url.path.startswith(prefix) for prefix in SOURCES.get(url.hostname, ())):
        return False
    query_fields = parse_qs(url.query, keep_blank_values=True, max_num_fields=16)
    return (set(query_fields) <= QUERY_KEYS.get(url.hostname, set())
            and all(len(items) == 1 for items in query_fields.values())
            and not re.search(r"(?i)(?:token|secret|signature|authorization|password)\s*=", unquote(raw)))

def reviewed_strings(value, ordinal):
    links = 0
    for text in text_values(value):
        matches = URLS.findall(text)
        if not all(public_reference(url) for url in matches):
            return False
        links += len(matches)
        rest = URLS.sub("", text)
        if OTHER_MARKERS.search(rest) or (EMBEDDED.search(rest) and rest not in ("LICENSE", "Source-GaiaXPy-real-LICENSE", "Source-GaiaXPy-LICENSE-v1.txt")):
            return False
        if PATHLIKE.search(rest):
            if not (ARCHIVE.fullmatch(rest) or INSTALL_ROOT.fullmatch(rest)):
                return False
            if any(part in (".", "..") for part in re.split(r"[/\\]", rest)):
                return False
    return links > 0 or ordinal in (466, 499, 500, 674, 704)

def extract(capsule, inventory, dest):
    rows = {row["ordinal"]: row for row in json.loads(inventory.read_bytes())["reports"]}
    with capsule.open("rb") as source:
        if hashlib.file_digest(source, "sha256").hexdigest() != CAPSULE_SHA:
            raise ValueError("Unexpected archive checksum")
        source.seek(0)
        with zipfile.ZipFile(source) as archive:
            members = archive.namelist()
            if len(set(members)) != len(members):
                raise ValueError("Repeated archive member")
            manifest = {
                row["ordinal"]: row for row in json.loads(archive.read("manifest.json"))["reports"]
            }
            for n in ORDINALS:
                row, metadata = rows[n], manifest[n]
                digest = metadata["sha256"]
                raw = archive.read(f"objects/{digest}.json")
                name = metadata["filename"]
                value = json.loads(raw)
                if (hashlib.sha256(raw).hexdigest() != digest or digest != row["sha256"]
                        or len(raw) != row["bytes"] or row["file"] != name
                        or not set(row["reviewHints"]) <= {"absoluteDriveStrings", "referencesToExternalUrls", "embeddedFitsOrNumpyFilenames"} or not isinstance(value, dict)
                        or not reviewed_strings(value, n)
                        or not re.fullmatch(r"[A-Za-z0-9.-]+\.json", name)):
                    raise ValueError(f"Original is not eligible: ordinal {n}")
                leaf = f"{n:04d}-{name}"
                with (dest / leaf).open("xb") as writer:
                    writer.write(raw)
                blob = hashlib.sha1(f"blob {len(raw)}\0".encode("ascii") + raw).hexdigest()
                print(json.dumps(dict(ordinal=n, name=leaf, bytes=len(raw), sha256=digest, gitBlob=blob)))


if __name__ == "__main__":
    extract(*(Path(arg) for arg in sys.argv[1:]))