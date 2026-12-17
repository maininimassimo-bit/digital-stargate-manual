"""Check the historical WiFeS observing window and limits of the published sources."""
from hashlib import sha256
from io import BytesIO
import json
import logging
from pathlib import Path
import re
import sys
import unicodedata

from pypdf import PdfReader

root, work, output = map(Path, sys.argv[1:])
logging.getLogger("pypdf").setLevel(logging.ERROR)

sources = {
    "thesis": (root / "BKL046-NGC1850-WiFeS-ingressi-20261204/dalgleish-2020.pdf",
               "eeeb70b7e7997b2171affb584cadac2ebbdbf787eee2f85c3078c896bf04172d"),
    "paper": (work / "saracino-2023.pdf",
              "b096d92924dfb0f8ee8ba872bc3ea2bc356515310564fa42ccaafa76d1c9e7c8"),
    "poster": (work / "coulson-2026.pdf",
               "3b7bbc1e4c7120564a19b20c8f91fe2a1d8021da0fe0c5392b8bf6717a791421"),
}

def load(key):
    path, digest = sources[key]
    data = path.read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError(f"Different source bytes: {key}")
    return PdfReader(BytesIO(data))

def normalized(pdf, page):
    return " ".join(unicodedata.normalize("NFKC", pdf.pages[page - 1].extract_text()).split())

thesis = normalized(load("thesis"), 100)
paper = load("paper")
archive = normalized(load("poster"), 1)
if "10th–13th September 2018" not in thesis or "WAGGS, 1, 2, and 3" not in thesis:
    raise ValueError("Observing window or pointings not established")
if "automated operations began in 2022" not in archive:
    raise ValueError("Archive date boundary not established")
if "PI: G. Da Costa" not in normalized(paper, 3):
    raise ValueError("Campaign attribution not established")
table = paper.pages[21].extract_text()
ids = {int(source_id) for source_id in re.findall(r"(?m)^(\d+)\.0\s+77\s*\.", table)}
if len(ids) != 27 or 47 not in ids or 260 not in ids or 617 in ids:
    raise ValueError("Unexpected Table A1 source list")
result = dict(
    sourcesSha256={key: entry[1] for key, entry in sources.items()},
    thesisPdfPage=100,
    observingNightsAsPublished=["2018-09-10", "2018-09-13"],
    fieldPriority=1,
    paperCampaignPdfPage=3,
    campaignPi="G. Da Costa",
    dataCentralAnu23mSinceYear=2022,
    tableA1PdfPage=22,
    tableA1ConstrainedSources=len(ids),
    target617InConstrainedSample=False,
    target617InFullWifesExtraction=None,
    calibratedOriginalCubesAcquired=0
)
with output.open("xb") as file:
    file.write((json.dumps(result, indent=2, sort_keys=True) + "\n").encode())