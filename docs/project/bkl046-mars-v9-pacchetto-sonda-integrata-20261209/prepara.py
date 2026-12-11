"""Build the frozen MARS candidate from the reviewed base and SHA-256 correction."""

from hashlib import sha256
import json
from pathlib import Path
import runpy


ROOT = Path(__file__).resolve().parent.parent
BASE = ROOT / 'BKL046-MARS-V9-Ingresso-R4-Correzione-20261209' / 'collaudo.py'
CORRECTION = ROOT / 'BKL046-MARS-V9-Sonda-SHA256-20261209'
PINS = {
    'assembla.py': '6c8fc0c543b69b7ff80fb2f5a9186a89c47e7cec2571b0694f5d48c8ac2233e7',
    'ammissione.js': 'fba474d2d8ca46ac28713f0401ab1b9c61edab1f30c29350685ab35f8c74688f',
    'sonda-orientamento.js': 'c2af9a8c0e8c87fd306510e9f34f48b568b5931e1b62412a397d94c511e9e223',
    'ponte_ricevuta.js': '1bdb855b7dfa30f20c3e96ae91b75b08bedeeded4258611bd14273ed1631cbce',
}


def sha(raw):
    return sha256(raw).hexdigest()


def build(stage):
    assert sha(BASE.read_bytes()) == '3347f6950612e37afe573c6402ecd0f20624a64b53a014e6f128c952435c9979'
    builder = runpy.run_path(str(BASE))['build_stage']
    assert builder(stage) == '15af25d51703f750b28e68f3f3ab44fb8f1c4bbb5422da6d1db5f9707306c510'
    manifest_path = stage / 'manifest-scm.json'
    manifest = json.loads(manifest_path.read_bytes())
    entries = {row['file']: row for row in manifest['files']}
    for name, pin in PINS.items():
        leaf = f'probe/{name}'
        data = (CORRECTION / name).read_bytes()
        assert sha(data) == pin
        (stage / leaf).write_bytes(data)
        entries[leaf].update(sha256=pin, bytes=len(data))
    raw = json.dumps(manifest, sort_keys=True, separators=(',', ':')).encode()
    manifest_path.write_bytes(raw)
    return sha(raw)
