"""Replay the eight current BKL-046 evidence increments from pinned GitHub blobs."""
from base64 import b64decode
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha1, sha256
import json
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from urllib.parse import quote

REPO = "maininimassimo-bit/digital-stargate-manual"
FILES = ("fonti.json", "consolida.py", "finali/conoscenza-v{v}.json", "finali/rendiconto-v{v}.json")
HISTORY = {
  "304": [
    "628ac5cdc8f9b114841aa9502dc1909ec5f802c1",
    "d9061452e394e71039b9380bd8fe8c59b85d2b6b5d009da575445de968f8ffc8",
    "dc427571b868b760fa752595bb2ab0a028484128c595f4b633d415818a522563",
    "ee45c1befade80a9c13cddb45e774b4e31c9e4541b25bf7b44117989b60f39fd",
    "81bdb571db4c84cec6193043d0f39fb8be2d10af17c8cd1169eb59eb21e8dda5"
  ],
  "305": [
    "e22c4aec98baa66ade06a1550baeb0680d9142e6",
    "e7a243072227e1adcdf009228419c7b15f51b7e129a6b0801979d27dea10f669",
    "dc4d2f11e111f8b2d39d342ca1798082ec9cdef33b02c057395f50cd75032b0c",
    "0fd6601bc7226959894c8fa6724896f343ec9e8aadb9ee7374fba3292550ef01",
    "64b1862acb92cf375d78d75e28e9a832f2ba24180590ff8f9cd4040da5dc9cd5"
  ],
  "306": [
    "662fe202a080e74a638c068dea7f140215fd3ee1",
    "8599f27b2fc1bc8ebfe653cf391878787d281020fd723dc57c12ab9a293a7906",
    "a663671a480e89681d255533885ce113e6e4cfac71bc361983ab5c60789d9d9c",
    "48ea6cb2e9d96f45baef20b656be69737cd74f7cbb1939dd0e8d85761d2e4958",
    "bfaca4290fcb8753dfe7ef90e8e883692fd2b2412bb47d54f7aa52f4507b3706"
  ],
  "307": [
    "ac6f9b890fa5905faad634bf72031916d50b1d24",
    "724363a047d1414da1adc87cf82d42c4dbe4f8998397c162f4a629d63bb28236",
    "68637fa2909202e397bfd9120f350984227f5916eb225a5f5b57d7a6b755bec0",
    "d55a1137448014f3a1f637951179668a9fb696274e65ab07a6fccfe508ebefa6",
    "8f42ff41c37f71355b6ee8fdaaee40d8811789153b84a5b2c7ae5fffd614d516"
  ],
  "308": [
    "d62f8c26d1e2312a87303943c5fd8cefaab6a163",
    "2d2cd3a35476e18184a6f43d98f90c8651e6f642b4a154b8e417b960ad8a2f0c",
    "b9eae8db894b3f4a82175148168b44c95192c307902ed44741ea067b6a5c833f",
    "8d7070b6a131318abdceada23dd1c4490e4f12a2e9fc72679283b9b606a15a31",
    "b94c7c4b9f8f313a65c4f691991c42ba03b224c3170776800957a8c193c6905e"
  ],
  "309": [
    "fdce920e0660109b5ace7eb78d0e67c8749e98e6",
    "cfbdab7d35012d1df35393a4a81667d99d6c92cb882d14313f15a6da98a623ec",
    "72f75fc68a3f0b9bbf03b23ea65c338766134d1c2c3113099efb2452bec224f6",
    "f5c00fa416268514db61b53c438a575dce626bff2c5411f8155b7b5107e79de3",
    "3276969d7e962bcf8b0b46312fe42aeb62eea44626fc4f21dff17c0ab7477e2f"
  ],
  "310": [
    "483f1153e91afab59fe561a75c8be66884e86907",
    "aeb469e5521e975dfa016f41682abf2fb844e8f21bd54bbd9519d0ac15af2db3",
    "cff02f21f5039a35e91242db967a7c508448c0c9a7bd0fb120e624639d081358",
    "1616a2a05913d5765f38d90a9adbca992560f8137d0f3b9f67a557a6a442162a",
    "e974d0a460ee5c0dd29d91db77930db3be18c3209ccd63f2c8c20c79d948eeb2"
  ],
  "311": [
    "91dd052abe868e49b4d3addef0092b7aa69c9e38",
    "1da0f4288e690b48b42c3d17515e7d7e25985dc201483a7f0500755020cac03a",
    "0567b157461cfe073fd18a2a9fee1f5b932938b33665c72c15db3d6188ee2d92",
    "478be39ab1f672480d684f21b7d997aaf0ba804fac4661bcd770fb777d770a1a",
    "bcedc0a2c9d548059ffb33c5dcfe27a8139e22ea28025de5eb6e0b22b595a13b"
  ]
}


def digest(raw):
    return sha256(raw).hexdigest()


def api(endpoint):
    return json.loads(subprocess.check_output(["gh", "api", "--method", "GET", endpoint],
                                              stderr=subprocess.PIPE, timeout=30))


def blob(commit, path, expected):
    address = PurePosixPath(path)
    if (re.fullmatch("[0-9a-f]{40}", commit) is None or re.fullmatch("[0-9a-f]{64}", expected) is None
            or address.is_absolute() or ".." in address.parts or not path.startswith("docs/project/")):
        raise ValueError("Invalid source pin")
    entry = api(f"repos/{REPO}/contents/{quote(path, safe='/')}?ref={commit}")
    if entry["type"] != "file" or entry["path"] != path:
        raise ValueError(f"GitHub path differs: {path}")
    if entry.get("encoding") == "base64":
        content = entry
    else:
        content = api(f"repos/{REPO}/git/blobs/{entry['sha']}")
    if content.get("encoding") != "base64":
        raise ValueError(f"GitHub content unavailable: {path}")
    raw = b64decode("".join(content["content"].split()), validate=True)
    identity = sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()
    if digest(raw) != expected or identity != entry["sha"] or len(raw) != entry["size"]:
        raise ValueError(f"GitHub object differs: {path}")
    return raw


def replay(root):
    outputs = {}
    counts = []
    for version, (commit, *expected) in HISTORY.items():
        directory = f"docs/project/bkl046-rendiconto-v{version}"
        file_names = [name.format(v=version) for name in FILES]
        with ThreadPoolExecutor(max_workers=4) as pool:
            pinned = list(pool.map(lambda x: blob(commit, f"{directory}/{x[0]}", x[1]),
                                   zip(file_names, expected, strict=True)))
        sources = json.loads(pinned[0])
        if set(("knowledge", "ledger")) - sources.keys():
            raise ValueError("Missing version ancestry")
        now = root / version
        now.mkdir()
        (now / "fonti").mkdir()
        (now / file_names[0]).write_bytes(pinned[0])
        (now / file_names[1]).write_bytes(pinned[1])
        with ThreadPoolExecutor(max_workers=4) as pool:
            data = list(pool.map(lambda x: blob(x[1][0], "docs/project/"+x[1][1], x[1][2]),
                                  sources.items()))
        for (alias, (_, _, expected_hash)), raw in zip(sources.items(), data, strict=True):
            if re.fullmatch("[A-Za-z0-9]+", alias) is None:
                raise ValueError("Invalid source alias")
            if outputs and alias in ("knowledge", "ledger"):
                ancestor = outputs[alias]
                if raw != ancestor or digest(ancestor) != expected_hash:
                    raise ValueError("Previous locally reproduced bytes differ from GitHub source")
                raw = ancestor
            (now / "fonti" / (alias+".json")).write_bytes(raw)
        destination = now/"replay"
        subprocess.run([sys.executable, "-I", "-S", "-B", str(now/file_names[1]), str(now), str(destination)],
                       check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30)
        names = ("knowledge", "ledger")
        for key, file_name, original in zip(names, file_names[2:], pinned[2:], strict=True):
            value = (destination / PurePosixPath(file_name).name).read_bytes()
            if value != original:
                raise ValueError("Remote-only replay differs")
            outputs[key] = value
        ledger = json.loads(outputs["ledger"])
        require_coverage = dict(criteria=14521, ownerCriteriaOpen=19, requirements=4920,
                                scientificAxesOpen=25, scientificClosures=0, scientificFamiliesOpen=7)
        if ledger["coverage"] != require_coverage or ledger["completeGithubTransferVerified"]:
            raise ValueError("Unexpected ledger status")
        counts.append(dict(version=int(version), commit=commit, sourceObjects=len(sources),
                           knowledgeSha256=digest(outputs["knowledge"]), ledgerSha256=digest(outputs["ledger"])))
    return dict(schema="BKL046_GITHUB_ONLY_INCREMENT_RECONSTRUCTION_V1", versions=counts,
                identicalPublishedDeliverables=len(counts)*2,
                matchedGitObjects=sum(x["sourceObjects"]+4 for x in counts),
                historicalV571ArchiveReconstructedByThisCheck=False, nativeExecutions=0, scientificClosures=0)


if __name__ == "__main__":
    with TemporaryDirectory(prefix="github-replay-", dir=Path(sys.argv[1])) as folder:
        result = replay(Path(folder))
    print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False))
