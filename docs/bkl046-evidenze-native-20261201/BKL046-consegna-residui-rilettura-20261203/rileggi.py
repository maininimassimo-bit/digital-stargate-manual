import argparse
from hashlib import file_digest, sha256
import json
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory


ROOT = "BKL046-consegna-residui-34-20261203"
PINS = {
    "verifica.py": "9ad4db99c0a3213853fa26dc95e17abd01dddfbd0ece07922633074dc815417b",
    "riscontro.json": "e1adb02046aab8d4069c4e91d5f8cf46650245f00fc9b29ee77ab382bd9b89c9",
    "inventario-residui.json": "3c7341bc63de070c7ea285b24c8ea708eb858b47370259723934424a4e4297bb",
}


def load(root):
    files = {name: (root / name).read_bytes() for name in PINS}
    for name, raw in files.items():
        if sha256(raw).hexdigest() != PINS[name]:
            raise ValueError(f"Frozen readback source differs: {name}")
    scope = {"__name__": "frozen_residual_package"}
    exec(compile(files["verifica.py"], str(root / "verifica.py"), "exec"), scope)
    index = json.loads(files["inventario-residui.json"])
    receipt = json.loads(files["riscontro.json"])
    if receipt["inventorySha256"] != PINS["inventario-residui.json"] or len(index["originals"]) != 34:
        raise ValueError("Invalid expected residual set")
    return scope["check_package"], files["inventario-residui.json"], index, receipt


def validate(path, bundle):
    unpack, raw, index, receipt = bundle
    if path.stat().st_size != receipt["archiveBytes"]:
        raise ValueError("Archive length differs")
    with path.open("rb") as stream:
        digest = file_digest(stream, "sha256").hexdigest()
    if digest != receipt["archiveSha256"]:
        raise ValueError("Archive SHA-256 differs")
    unpack(path, raw, index)
    return {"archiveBytes": receipt["archiveBytes"], "archiveSha256": digest,
            "inventorySha256": receipt["inventorySha256"], "verifiedOriginals": len(index["originals"])}


def api_json(endpoint):
    call = subprocess.run(["gh", "api", endpoint], capture_output=True, check=True, timeout=30)
    return json.loads(call.stdout)


def download_asset(endpoint, destination):
    with destination.open("xb") as stream:
        subprocess.run(["gh", "api", endpoint, "-H", "Accept: application/octet-stream"],
                       stdout=stream, stderr=subprocess.PIPE, check=True, timeout=150)


def remote(repo, repository_id, release_id, asset_id, staging, bundle, api=api_json, download=download_asset):
    if not re.fullmatch(r"[a-zA-Z0-9._-]+/[a-zA-Z0-9._-]+", repo) or min(repository_id, release_id, asset_id) <= 0:
        raise ValueError("Invalid approved repository, release or asset identity")
    root = f"repos/{repo}"
    receipt = bundle[3]
    endpoint = f"{root}/releases/assets/{asset_id}"

    def snapshot():
        project = api(root)
        if (project["id"] != repository_id or project["full_name"].casefold() != repo.casefold()
                or not project["private"] or project["visibility"] != "private"):
            raise ValueError("Repository identity or private visibility differs")
        release = api(f"{root}/releases/{release_id}")
        if release["id"] != release_id:
            raise ValueError("Release identity differs")
        matching = [item for item in release["assets"] if item["name"] == receipt["archiveName"]]
        if len(matching) != 1 or matching[0]["id"] != asset_id:
            raise ValueError("Expected asset is not uniquely bound to the release")
        asset = api(endpoint)
        for item in (matching[0], asset):
            if (item["id"] != asset_id or item["name"] != receipt["archiveName"] or item["state"] != "uploaded"
                    or item["size"] != receipt["archiveBytes"] or item.get("digest") != "sha256:"+receipt["archiveSha256"]):
                raise ValueError("Remote asset metadata differs")
        return {
            "repositoryId": project["id"], "releaseId": release["id"], "assetId": asset["id"],
            "tag": release["tag_name"], "releaseDraft": release["draft"], "assetUpdatedAt": asset["updated_at"],
        }

    before = snapshot()
    with TemporaryDirectory(prefix="bkl046-remote-readback-", dir=staging) as work:
        result_path = Path(work) / receipt["archiveName"]
        download(endpoint, result_path)
        verified = validate(result_path, bundle)
    if before != snapshot():
        raise ValueError("Release identity or asset changed during readback")
    return {"mode": "githubPrivateRelease", **before, **verified, "remoteContentRead": True}


def write(path, data):
    with path.open("x", encoding="utf-8", newline="\n") as out:
        json.dump({"schema": "BKL046_RESIDUAL_ARCHIVE_READBACK_V1", **data}, out, indent=2, allow_nan=False)
        out.write("\n")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--sources", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    mode = parser.add_subparsers(dest="mode", required=True)
    local = mode.add_parser("local")
    local.add_argument("archive", type=Path)
    github = mode.add_parser("github")
    github.add_argument("repo")
    github.add_argument("repository_id", type=int)
    github.add_argument("release_id", type=int)
    github.add_argument("asset_id", type=int)
    github.add_argument("staging", type=Path)
    args = parser.parse_args()
    bundle = load(args.sources / ROOT)
    if args.mode == "local":
        result = {"mode": "local", **validate(args.archive, bundle), "remoteContentRead": False}
    else:
        result = remote(args.repo, args.repository_id, args.release_id, args.asset_id, args.staging, bundle)
    write(args.output, result)


if __name__ == "__main__":
    main()
